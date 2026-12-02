"""Herunterladen der Folgen (parallel, atomar, abbrechbar)."""

from __future__ import annotations

import http.client
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .api import fetch_program_episodes
from .config import (
    DEFAULT_DOWNLOAD_DIR,
    DOWNLOAD_ATTEMPTS,
    DOWNLOAD_TIMEOUT,
    MAX_DOWNLOAD_WORKERS,
    RETRYABLE_HTTP_CODES,
    USER_AGENT,
)
from .errors import ApiError, DownloadCancelled, DownloadError, SubscriptionError
from .filenames import episode_filename, safe_filename, unique_destination
from .models import DownloadStats, Episode
from .subscriptions import load_subscriptions


# Wird bei Strg+C gesetzt, damit laufende Downloads sofort abbrechen.
CANCEL_EVENT = threading.Event()


def copy_stream(source, target, chunk_size: int = 1024 * 256) -> None:
    """Kopiert ``source`` nach ``target`` und bricht bei Abbruchwunsch ab."""
    while chunk := source.read(chunk_size):
        if CANCEL_EVENT.is_set():
            raise DownloadCancelled()
        target.write(chunk)
    if CANCEL_EVENT.is_set():
        raise DownloadCancelled()


def download_worker_count() -> int:
    """Zahl paralleler Downloads: CPU-Threads / 2, mindestens 1, maximal 4."""
    cpu_threads = os.cpu_count() or 1
    return max(1, min(cpu_threads // 2, MAX_DOWNLOAD_WORKERS))


def download_file(url: str, destination: Path) -> None:
    """Laedt eine Datei atomar herunter (Temp-Datei + os.replace).

    Temporaere Fehler (Netzwerk, Timeout, abgebrochene Uebertragung, 408/429/5xx)
    werden wiederholt, andere HTTP-Fehler (z. B. 404) nicht.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = destination.with_name(f"{destination.name}.part")
    last_error: Exception | None = None

    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        if CANCEL_EVENT.is_set():
            raise DownloadCancelled()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT) as response:
                with temp_path.open("wb") as handle:
                    copy_stream(response, handle)
            os.replace(temp_path, destination)
            return
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in RETRYABLE_HTTP_CODES:
                break
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            last_error = exc
        finally:
            temp_path.unlink(missing_ok=True)

        if attempt < DOWNLOAD_ATTEMPTS:
            time.sleep(2 ** (attempt - 1))

    raise DownloadError(f"{url}: {last_error}") from last_error


def _download_episode(episode: Episode, destination: Path) -> bool:
    """Laedt eine Episode; gibt True bei Erfolg zurueck (thread-sicher)."""
    if not episode.audio_url:
        return False
    print(f"  lade {destination.name}")
    try:
        download_file(episode.audio_url, destination)
        return True
    except DownloadCancelled:
        return False
    except Exception as exc:
        print(f"  Fehler bei {episode.title!r}: {exc}", file=sys.stderr)
        return False


def download_podcast(
    program_id: str,
    title_hint: str | None,
    base_dir: Path,
    workers: int | None = None,
) -> DownloadStats:
    """Laedt alle Episoden einer Sendung in einen Ordner mit ihrem Titel."""
    program_title, episodes = fetch_program_episodes(program_id)
    display_title = program_title or title_hint or program_id
    folder = base_dir / safe_filename(display_title)

    print(f"\n{display_title}: {len(episodes)} Folgen -> {folder}")
    stats = DownloadStats()

    pending: list[tuple[Episode, Path]] = []
    used_destinations: set[Path] = set()
    for episode in episodes:
        if not episode.audio_url:
            stats.skipped_unavailable += 1
            continue

        destination = unique_destination(
            folder / episode_filename(episode), episode, used_destinations
        )
        if destination.exists():
            stats.skipped_existing += 1
            continue

        pending.append((episode, destination))

    worker_count = max(1, min(workers or download_worker_count(), MAX_DOWNLOAD_WORKERS))
    if pending:
        print(f"  {len(pending)} Folgen mit {worker_count} parallelen Downloads")

    if worker_count == 1:
        for episode, destination in pending:
            if CANCEL_EVENT.is_set():
                break
            if _download_episode(episode, destination):
                stats.downloaded += 1
            else:
                stats.failed += 1
    else:
        executor = ThreadPoolExecutor(max_workers=worker_count)
        try:
            futures = [
                executor.submit(_download_episode, episode, destination)
                for episode, destination in pending
            ]
            for future in as_completed(futures):
                if future.result():
                    stats.downloaded += 1
                else:
                    stats.failed += 1
        except KeyboardInterrupt:
            CANCEL_EVENT.set()
            executor.shutdown(wait=True, cancel_futures=True)
            raise
        else:
            executor.shutdown()

    print(f"  {stats.summary()}")
    return stats


def run_downloads(
    subscriptions_path: Path,
    base_dir: Path | None = None,
    workers: int | None = None,
) -> int:
    """Laedt alle Podcasts aus der Abo-Liste nach ``downloads/`` herunter."""
    base_dir = base_dir or Path(DEFAULT_DOWNLOAD_DIR)
    workers = workers or download_worker_count()

    if not subscriptions_path.exists():
        print(
            f"Fehler: {subscriptions_path} nicht gefunden. "
            "Mit --add zuerst Podcasts hinzufügen.",
            file=sys.stderr,
        )
        return 1

    try:
        subscriptions = load_subscriptions(subscriptions_path)
    except SubscriptionError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    if not subscriptions:
        print(f"Keine Podcasts in {subscriptions_path}.")
        return 0

    total = DownloadStats()
    seen_ids: set[str] = set()
    podcast_count = 0

    for entry in subscriptions:
        program_id = str(entry.get("id") or "").strip()
        if not program_id or program_id in seen_ids:
            continue
        seen_ids.add(program_id)
        podcast_count += 1

        try:
            stats = download_podcast(program_id, entry.get("title"), base_dir, workers)
        except (ApiError, OSError) as exc:
            label = entry.get("title") or program_id
            print(f"Fehler bei {label!r}: {exc}", file=sys.stderr)
            total.failed += 1
            continue
        total.merge(stats)

    print(f"\nFertig: {total.summary()} ({podcast_count} Podcasts).")
    return 1 if total.failed else 0
