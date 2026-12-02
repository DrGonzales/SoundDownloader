#!/usr/bin/env python3
"""Podcasts in der ARD Audiothek suchen, merken und herunterladen.

Es werden Sendungen (ProgramSets) gesucht, in einer Abo-Liste gespeichert und
alle Folgen der abonnierten Sendungen heruntergeladen.

Beispiel:
    soundsdownloader "Tatort"
    soundsdownloader "Kein Mucks" --limit 5
    soundsdownloader "Krimi" --json
    soundsdownloader "Tatort" --add
    soundsdownloader "Tatort" --add meine_abos.json
    soundsdownloader --list
    soundsdownloader --remove 3
    soundsdownloader --download
    soundsdownloader --download meine_abos.json

Mit ``--add`` werden die Treffer zusaetzlich in eine Abo-Liste geschrieben
(Standard: ``abo.json``). Der Suchbegriff muss dabei vor ``--add`` stehen.
Mit ``--download`` werden die Episoden aller Podcasts aus der Abo-Liste
heruntergeladen, je Podcast in einen Unterordner von ``downloads/`` im
aktuellen Arbeitsverzeichnis. Die Downloads laufen parallel: CPU-Threads / 2,
maximal 4 (mit ``--jobs`` anpassbar, ebenfalls gedeckelt auf 4).

Die API sucht unscharf und liefert daher auch Sendungen, deren Titel nicht
zum Suchbegriff passt. Standardmaessig werden nur Treffer angezeigt, deren
Titel alle Suchwoerter enthaelt. ``--fuzzy`` schaltet diese Pruefung ab.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

API_URL = "https://api.ardaudiothek.de/graphql"
__version__ = "0.0.0-dev"
USER_AGENT = f"soundsdownloader/{__version__}"
DEFAULT_LIMIT = 10
DEFAULT_TIMEOUT = 20
DEFAULT_SUBSCRIPTIONS_FILE = "abo.json"
DEFAULT_DOWNLOAD_DIR = "downloads"
MAX_CANDIDATES = 100
EPISODE_PAGE_SIZE = 100
DOWNLOAD_TIMEOUT = 60
DOWNLOAD_ATTEMPTS = 3
API_ATTEMPTS = 3
MAX_DOWNLOAD_WORKERS = 4


# Fuellwoerter, die bei der Titelpruefung ignoriert werden. Dadurch passen
# "Kalk & Welk" und "Kalk und Welk" auf denselben Titel.
STOPWORDS = {"und", "and", "the", "der", "die", "das"}

# Sucht ausschliesslich Sendungen (ProgramSets). Wichtig: bei
# type: ProgramSets liefert nur das Feld "programSets" Daten, nicht "shows".
SEARCH_QUERY = """
query SearchPodcasts($term: String!, $limit: Int!, $offset: Int!) {
  search(query: $term, type: ProgramSets, limit: $limit, offset: $offset) {
    programSets {
      totalCount
      nodes {
        id
        title
        numberOfElements
        path
        publicationService {
          title
        }
      }
    }
  }
}
"""

# Episoden einer Sendung inklusive Audio-URLs. Wird fuer --download genutzt.
EPISODES_QUERY = """
query ProgramSetEpisodes($id: ID!, $offset: Int!, $count: Int!) {
  programSet(id: $id) {
    id
    title
    items(
      offset: $offset
      first: $count
      orderBy: PUBLISH_DATE_DESC
      filter: { isPublished: { equalTo: true } }
    ) {
      pageInfo { hasNextPage }
      nodes {
        id
        title
        publishDate
        duration
        audios { url downloadUrl allowDownload mimeType }
      }
    }
  }
}
"""


@dataclass(frozen=True)
class Podcast:
    """Ein Suchtreffer aus der ARD Audiothek."""

    id: str
    title: str
    episode_count: int | None
    path: str | None
    publisher: str | None

    @classmethod
    def from_node(cls, node: dict) -> "Podcast":
        service = node.get("publicationService") or {}
        return cls(
            id=str(node.get("id", "")),
            title=node.get("title") or "(ohne Titel)",
            episode_count=node.get("numberOfElements"),
            path=node.get("path"),
            publisher=service.get("title"),
        )

    @classmethod
    def from_dict(cls, entry: dict) -> "Podcast":
        """Baut einen Podcast aus einem Eintrag der Abo-Liste."""
        return cls(
            id=str(entry.get("id") or ""),
            title=entry.get("title") or "(ohne Titel)",
            episode_count=entry.get("episode_count"),
            path=entry.get("path"),
            publisher=entry.get("publisher"),
        )

    def to_dict(self) -> dict:
        """Serialisierbare Form fuer JSON-Dateien und ``--json``."""
        return {
            "id": self.id,
            "title": self.title,
            "episode_count": self.episode_count,
            "path": self.path,
            "publisher": self.publisher,
        }


class ApiError(RuntimeError):
    """Fehler bei der Kommunikation mit der ARD-Audiothek-API."""


class SubscriptionError(RuntimeError):
    """Fehler beim Lesen oder Schreiben der Abo-Liste."""


class DownloadError(RuntimeError):
    """Fehler beim Herunterladen einer Episode."""


MIME_EXTENSIONS = {
    "audio/mpeg": ".mp3",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/aac": ".aac",
    "audio/ogg": ".ogg",
}
DEFAULT_EXTENSION = ".mp3"


def extension_for_mime(mime_type: str | None) -> str:
    """Dateiendung zum MIME-Typ; unbekannt oder fehlend ergibt ``.mp3``."""
    base = (mime_type or "").split(";")[0].strip().casefold()
    return MIME_EXTENSIONS.get(base, DEFAULT_EXTENSION)


@dataclass(frozen=True)
class Episode:
    """Eine Episode mit optionaler Audio-URL."""

    id: str
    title: str
    publish_date: str | None
    audio_url: str | None
    mime_type: str | None = None

    @classmethod
    def from_node(cls, node: dict) -> "Episode":
        audios = [audio for audio in node.get("audios") or [] if audio]
        allowed = [audio for audio in audios if audio.get("allowDownload") is not False]
        chosen = next((audio for audio in allowed if audio.get("downloadUrl")), None)
        if chosen is None:
            chosen = next((audio for audio in allowed if audio.get("url")), None)

        return cls(
            id=str(node.get("id", "")),
            title=node.get("title") or "(ohne Titel)",
            publish_date=node.get("publishDate"),
            audio_url=(chosen.get("downloadUrl") or chosen.get("url")) if chosen else None,
            mime_type=chosen.get("mimeType") if chosen else None,
        )


@dataclass
class DownloadStats:
    """Zaehlt die Ergebnisse eines Download-Laufs."""

    downloaded: int = 0
    skipped_existing: int = 0
    skipped_unavailable: int = 0
    failed: int = 0

    @property
    def skipped(self) -> int:
        return self.skipped_existing + self.skipped_unavailable

    def merge(self, other: "DownloadStats") -> None:
        self.downloaded += other.downloaded
        self.skipped_existing += other.skipped_existing
        self.skipped_unavailable += other.skipped_unavailable
        self.failed += other.failed

    def summary(self) -> str:
        return (
            f"{self.downloaded} geladen, {self.skipped} übersprungen "
            f"({self.skipped_existing} vorhanden, "
            f"{self.skipped_unavailable} ohne Download), {self.failed} Fehler"
        )


RETRYABLE_HTTP_CODES = {408, 425, 429, 500, 502, 503, 504}

# Wird bei Strg+C gesetzt, damit laufende Downloads sofort abbrechen.
CANCEL_EVENT = threading.Event()


class DownloadCancelled(Exception):
    """Der Benutzer hat den Lauf abgebrochen."""


def copy_stream(source, target, chunk_size: int = 1024 * 256) -> None:
    """Kopiert ``source`` nach ``target`` und bricht bei Abbruchwunsch ab."""
    while chunk := source.read(chunk_size):
        if CANCEL_EVENT.is_set():
            raise DownloadCancelled()
        target.write(chunk)
    if CANCEL_EVENT.is_set():
        raise DownloadCancelled()


def graphql(query: str, variables: dict, *, timeout: int = DEFAULT_TIMEOUT) -> dict:
    """Fuehrt eine GraphQL-Query per POST aus und gibt ``data`` zurueck.

    Bei temporaeren Fehlern (Timeouts, 429, 5xx) wird bis zu
    ``API_ATTEMPTS``-mal erneut versucht.
    """
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    last_error: Exception | None = None

    for attempt in range(1, API_ATTEMPTS + 1):
        request = urllib.request.Request(
            API_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRYABLE_HTTP_CODES:
                raise ApiError(f"HTTP-Fehler {exc.code}: {exc.reason}") from exc
            last_error = exc
        except urllib.error.URLError as exc:
            last_error = exc
        except TimeoutError as exc:
            last_error = exc

        if attempt < API_ATTEMPTS:
            time.sleep(2 ** (attempt - 1))
    else:
        raise ApiError(f"API nicht erreichbar: {last_error}") from last_error

    try:
        body = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ApiError(f"Antwort ist kein gültiges JSON: {exc}") from exc

    if errors := body.get("errors"):
        messages = "; ".join(err.get("message", "unbekannt") for err in errors)
        raise ApiError(f"GraphQL-Fehler: {messages}")

    return body.get("data") or {}


def search_podcasts(term: str, *, limit: int = DEFAULT_LIMIT, offset: int = 0) -> list[Podcast]:
    """Sucht Podcasts (Sendungen) zu ``term`` und gibt die Treffer zurueck."""
    data = graphql(SEARCH_QUERY, {"term": term, "limit": limit, "offset": offset})
    connection = (data.get("search") or {}).get("programSets") or {}
    nodes = connection.get("nodes") or []
    return [Podcast.from_node(node) for node in nodes if node]


def normalize_text(text: str) -> str:
    """Kleinschreibung und deutsche Umlaute/eszett vereinheitlichen."""
    text = text.casefold()
    for source, replacement in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(source, replacement)
    return text


def search_tokens(term: str) -> list[str]:
    """Zerlegt den Suchbegriff in Woerter und entfernt Fuellwoerter."""
    tokens = re.findall(r"\w+", normalize_text(term))
    meaningful = [token for token in tokens if token not in STOPWORDS]
    return meaningful or tokens


def title_matches(podcast: Podcast, tokens: list[str]) -> bool:
    """True, wenn alle Suchwoerter im Podcast-Titel vorkommen."""
    if not tokens:
        return True
    haystack = normalize_text(podcast.title)
    return all(token in haystack for token in tokens)


def load_subscriptions(path: Path) -> list[dict]:
    """Liest die Abo-Liste; eine fehlende Datei ergibt eine leere Liste."""
    if not path.exists():
        return []

    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SubscriptionError(f"{path} kann nicht gelesen werden: {exc}") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SubscriptionError(f"{path} enthält kein gültiges JSON: {exc}") from exc

    if not isinstance(data, list):
        raise SubscriptionError(f"{path} muss eine JSON-Liste enthalten.")
    if not all(isinstance(entry, dict) for entry in data):
        raise SubscriptionError(f"{path} muss eine Liste von JSON-Objekten enthalten.")
    return data


def save_subscriptions(path: Path, subscriptions: list[dict]) -> None:
    """Schreibt die Abo-Liste atomar (Temp-Datei + os.replace)."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_name(f"{path.name}.tmp")
        temp_path.write_text(
            json.dumps(subscriptions, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temp_path, path)
    except OSError as exc:
        raise SubscriptionError(f"{path} kann nicht geschrieben werden: {exc}") from exc


def add_subscriptions(
    podcasts: list[Podcast], path: Path
) -> tuple[list[Podcast], list[Podcast]]:
    """Fuegt neue Podcasts zur Abo-Liste hinzu.

    Bereits vorhandene IDs werden uebersprungen, damit mehrfaches ``--add``
    keine Duplikate erzeugt. Gibt ``(neu, bereits_vorhanden)`` zurueck.
    """
    existing = load_subscriptions(path)
    known_ids = {str(entry.get("id")) for entry in existing if entry.get("id") is not None}

    added: list[Podcast] = []
    duplicates: list[Podcast] = []
    for podcast in podcasts:
        if podcast.id in known_ids:
            duplicates.append(podcast)
            continue
        known_ids.add(podcast.id)
        added.append(podcast)

    if added:
        save_subscriptions(path, existing + [podcast.to_dict() for podcast in added])

    return added, duplicates


def list_subscriptions(path: Path) -> int:
    """Zeigt die Abo-Liste durchnummeriert an."""
    try:
        subscriptions = load_subscriptions(path)
    except SubscriptionError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    if not subscriptions:
        print(f"Die Abo-Liste {path} ist leer.")
        return 0

    print(f"Abo-Liste {path}: {len(subscriptions)} Einträge")
    for index, entry in enumerate(subscriptions, start=1):
        podcast = Podcast.from_dict(entry)
        print(format_podcast(podcast, index))
    print("\nEintrag entfernen: soundsdownloader --remove NUMMER")
    return 0


def remove_subscription(path: Path, number: int) -> int:
    """Entfernt einen Eintrag nach Rueckfrage aus der Abo-Liste."""
    try:
        subscriptions = load_subscriptions(path)
    except SubscriptionError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    if not subscriptions:
        print(f"Die Abo-Liste {path} ist leer - nichts zu entfernen.")
        return 0

    if number < 1 or number > len(subscriptions):
        print(
            f"Fehler: Nummer {number} ist ungültig. "
            f"Gültig sind 1 bis {len(subscriptions)}.",
            file=sys.stderr,
        )
        return 2

    entry = subscriptions[number - 1]
    title = entry.get("title") or entry.get("id") or "(ohne Titel)"
    print(f"Eintrag {number}: {title}")
    try:
        answer = input("Wirklich entfernen? [j/N] ")
    except EOFError:
        print("\nAbgebrochen - nichts entfernt.")
        return 0

    if answer.strip().casefold() not in {"j", "ja", "y", "yes"}:
        print("Abgebrochen - nichts entfernt.")
        return 0

    del subscriptions[number - 1]
    try:
        save_subscriptions(path, subscriptions)
    except SubscriptionError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    print(f"Eintrag {number} ({title!r}) entfernt. Verbleibend: {len(subscriptions)}.")
    return 0


def safe_filename(name: str, *, max_length: int = 120) -> str:
    """Macht aus einem Titel einen dateisystemtauglichen Namen."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rstrip(" .")
    return cleaned or "podcast"


def episode_filename(episode: Episode) -> str:
    """Baut den Dateinamen einer Episode, z. B. '2026-11-09 - Titel.mp3'."""
    title = safe_filename(episode.title)
    extension = extension_for_mime(episode.mime_type)
    date = (episode.publish_date or "")[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return f"{date} - {title}{extension}"
    return f"{title}{extension}"


def unique_destination(destination: Path, episode: Episode, used: set[Path]) -> Path:
    """Liefert einen noch nicht vergebenen Zielpfad.

    Haben zwei Folgen denselben Dateinamen, erhaelt die spaetere die
    Folgen-ID als Suffix, damit parallele Downloads nicht kollidieren.
    """
    candidate = destination
    if candidate in used:
        suffix = safe_filename(episode.id) or "dup"
        candidate = destination.with_name(f"{destination.stem} [{suffix}]{destination.suffix}")
    used.add(candidate)
    return candidate


def fetch_program_episodes(program_id: str) -> tuple[str | None, list[Episode]]:
    """Laedt alle Episoden einer Sendung (mit Pagination)."""
    episodes: list[Episode] = []
    program_title: str | None = None
    offset = 0

    while True:
        data = graphql(
            EPISODES_QUERY,
            {"id": program_id, "offset": offset, "count": EPISODE_PAGE_SIZE},
        )
        program = data.get("programSet")
        if not program:
            raise ApiError(f"Sendung {program_id} nicht gefunden.")

        program_title = program_title or program.get("title")
        items = program.get("items") or {}
        nodes = [node for node in items.get("nodes") or [] if node]
        episodes.extend(Episode.from_node(node) for node in nodes)

        if not nodes or not (items.get("pageInfo") or {}).get("hasNextPage"):
            break
        offset += EPISODE_PAGE_SIZE

    return program_title, episodes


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


def format_podcast(podcast: Podcast, index: int) -> str:
    """Formatiert einen Treffer fuer die Konsolenausgabe."""
    details: list[str] = []
    if podcast.publisher:
        details.append(podcast.publisher)
    if podcast.episode_count is not None:
        label = "Folge" if podcast.episode_count == 1 else "Folgen"
        details.append(f"{podcast.episode_count} {label}")
    if podcast.id:
        details.append(f"id {podcast.id}")

    suffix = f"  ({', '.join(details)})" if details else ""
    return f"{index:>2}. {podcast.title}{suffix}"


class SoundsdownloaderHelpFormatter(argparse.RawDescriptionHelpFormatter):
    """Formatiert die Hilfe mit erhaltenen Absätzen und mehr Platz."""

    def __init__(self, prog: str) -> None:
        super().__init__(prog, max_help_position=30)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="soundsdownloader",
        add_help=False,
        formatter_class=SoundsdownloaderHelpFormatter,
        usage=(
            "soundsdownloader [SUCHBEGRIFF] [OPTIONEN]\n"
            "       soundsdownloader --download [DATEI] [OPTIONEN]\n"
            "       soundsdownloader --list [DATEI]\n"
            "       soundsdownloader --remove NUMMER [--abo DATEI]"
        ),
        description=(
            "Podcasts aus der ARD Audiothek suchen, merken und herunterladen.\n"
            "\n"
            "soundsdownloader durchsucht die ARD Audiothek, verwaltet eine Abo-Liste\n"
            "(Standard: abo.json) und lädt alle Folgen der abonnierten\n"
            "Sendungen nach downloads/ im aktuellen Verzeichnis."
        ),
        epilog=(
            "Beispiele:\n"
            "  soundsdownloader \"Tatort\"         Podcasts suchen\n"
            "  soundsdownloader \"Tatort\" --add   Treffer zur Abo-Liste hinzufügen\n"
            "  soundsdownloader --list           Abo-Liste nummeriert anzeigen\n"
            "  soundsdownloader --remove 3       Eintrag 3 nach Rückfrage entfernen\n"
            "  soundsdownloader --download       alle Abos herunterladen\n"
            "  soundsdownloader --download -j 4  mit maximal 4 parallelen Downloads\n"
            "\n"
            "Hinweis:\n"
            "  Der Suchbegriff muss bei --add vor der Option stehen.\n"
            "  Ohne Parameter wird diese Hilfe angezeigt."
        ),
    )

    search = parser.add_argument_group("Suchen")
    search.add_argument(
        "term",
        nargs="?",
        metavar="SUCHBEGRIFF",
        help=(
            "Suchbegriff, z. B. \"Tatort\" oder \"Kein Mucks\". "
            "Entfällt bei --download, --list und --remove."
        ),
    )
    search.add_argument(
        "-n", "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        metavar="ANZAHL",
        help=f"maximale Trefferzahl (Standard: {DEFAULT_LIMIT}).",
    )
    search.add_argument(
        "--fuzzy",
        action="store_true",
        help="auch unscharfe Treffer der API anzeigen.",
    )
    search.add_argument(
        "--json",
        action="store_true",
        help="Treffer als JSON ausgeben.",
    )

    subscriptions = parser.add_argument_group("Abo-Liste")
    subscriptions.add_argument(
        "--add",
        nargs="?",
        const=DEFAULT_SUBSCRIPTIONS_FILE,
        default=None,
        metavar="DATEI",
        help=(
            "Suchtreffer zur Abo-Liste hinzufügen. Der Suchbegriff muss "
            f"davor stehen (Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )
    subscriptions.add_argument(
        "-l", "--list",
        nargs="?",
        const=DEFAULT_SUBSCRIPTIONS_FILE,
        default=None,
        metavar="DATEI",
        help=(
            "Abo-Liste durchnummeriert anzeigen "
            f"(Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )
    subscriptions.add_argument(
        "-r", "--remove",
        type=int,
        default=None,
        metavar="NUMMER",
        help="Eintrag mit NUMMER nach Rückfrage entfernen.",
    )
    subscriptions.add_argument(
        "--abo",
        default=None,
        metavar="DATEI",
        help=(
            "Abo-Datei für --list und --remove "
            f"(Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )

    download = parser.add_argument_group("Download")
    download.add_argument(
        "--download",
        nargs="?",
        const=DEFAULT_SUBSCRIPTIONS_FILE,
        default=None,
        metavar="DATEI",
        help=(
            "alle Folgen der Abo-Liste nach downloads/ herunterladen "
            f"(Standard: {DEFAULT_SUBSCRIPTIONS_FILE})."
        ),
    )
    download.add_argument(
        "-j", "--jobs",
        type=int,
        default=0,
        metavar="N",
        help=(
            "parallele Downloads; Standard: CPU-Threads/2, maximal "
            f"{MAX_DOWNLOAD_WORKERS}."
        ),
    )

    general = parser.add_argument_group("Allgemein")
    general.add_argument(
        "--version",
        action="version",
        version=f"soundsdownloader {__version__}",
        help="Version anzeigen und beenden.",
    )
    general.add_argument(
        "-h", "--help",
        action="help",
        help="diese Hilfe anzeigen und beenden.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        return _main(argv)
    except KeyboardInterrupt:
        print("\nAbgebrochen.", file=sys.stderr)
        return 130


def _check_remove(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.term:
        parser.error("--remove kann nicht mit einem Suchbegriff kombiniert werden.")
    if args.list is not None:
        parser.error("--remove und --list können nicht kombiniert werden.")
    if args.add is not None or args.download is not None:
        parser.error("--remove kann nicht mit --add oder --download kombiniert werden.")
    if args.json or args.fuzzy:
        parser.error("--remove kann nicht mit --json oder --fuzzy kombiniert werden.")
    if args.jobs:
        parser.error("--jobs ist nur mit --download erlaubt.")


def _check_list(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.term:
        parser.error("--list kann nicht mit einem Suchbegriff kombiniert werden.")
    if args.add is not None or args.download is not None:
        parser.error("--list kann nicht mit --add oder --download kombiniert werden.")
    if args.json or args.fuzzy:
        parser.error("--list kann nicht mit --json oder --fuzzy kombiniert werden.")
    if args.jobs:
        parser.error("--jobs ist nur mit --download erlaubt.")


def _check_download(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.term:
        parser.error("--download kann nicht mit einem Suchbegriff kombiniert werden.")
    if args.add is not None:
        parser.error("--download und --add können nicht kombiniert werden.")
    if args.json:
        parser.error("--download kann nicht mit --json kombiniert werden.")
    if args.jobs < 0:
        parser.error("--jobs darf nicht negativ sein.")


def run_search(args: argparse.Namespace) -> int:
    """Sucht Podcasts und fuegt sie auf Wunsch zur Abo-Liste hinzu."""
    if args.limit < 1:
        print("Fehler: --limit muss mindestens 1 sein.", file=sys.stderr)
        return 2

    # Mehr Kandidaten holen, da die API unscharf sucht und einige Treffer
    # durch die Titelpruefung herausfallen.
    candidate_limit = min(max(args.limit * 3, 20), MAX_CANDIDATES)
    try:
        candidates = search_podcasts(args.term, limit=candidate_limit)
    except ApiError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1

    tokens = search_tokens(args.term)
    matching = [podcast for podcast in candidates if title_matches(podcast, tokens)]
    hidden_count = len(candidates) - len(matching)

    if args.fuzzy:
        podcasts = candidates[: args.limit]
    else:
        podcasts = matching[: args.limit]

    if not podcasts:
        print(f"Keine Podcasts zu {args.term!r} gefunden.")
        if candidates and not args.fuzzy:
            print(
                f"Hinweis: Die API liefert {len(candidates)} unscharfe Treffer, "
                "aber keinen mit passendem Titel. Mit --fuzzy werden sie angezeigt.",
                file=sys.stderr,
            )
        return 0

    hidden_message: str | None = None
    if hidden_count and not args.fuzzy:
        hidden_message = (
            f"{hidden_count} unscharfer Treffer ausgeblendet (mit --fuzzy anzeigen)."
        )

    added_message: str | None = None
    duplicate_message: str | None = None
    all_existing = False
    if args.add is not None:
        subscriptions_path = Path(args.add)
        try:
            added, already = add_subscriptions(podcasts, subscriptions_path)
        except SubscriptionError as exc:
            print(f"Fehler: {exc}", file=sys.stderr)
            return 1

        all_existing = not added and bool(already)
        if already:
            lines = [
                f"Hinweis: {len(already)} Podcast(s) bereits in "
                f"{subscriptions_path} vorhanden:"
            ]
            lines.extend(f"  - {podcast.title}" for podcast in already)
            duplicate_message = "\n".join(lines)
        if added:
            added_message = f"{len(added)} Podcast(s) zu {subscriptions_path} hinzugefügt."

    if args.json:
        json.dump([p.to_dict() for p in podcasts], sys.stdout, ensure_ascii=False, indent=2)
        print()
        if hidden_message:
            print(hidden_message, file=sys.stderr)
        if duplicate_message:
            print(duplicate_message, file=sys.stderr)
        if added_message:
            print(added_message, file=sys.stderr)
        return 0

    if all_existing and duplicate_message:
        print(duplicate_message)
        return 0

    print(f"Gefundene Podcasts zu {args.term!r}: {len(podcasts)}")
    for index, podcast in enumerate(podcasts, start=1):
        print(format_podcast(podcast, index))
    if hidden_message:
        print(hidden_message)
    if added_message:
        print(added_message)
    if duplicate_message:
        print(duplicate_message)
    return 0


def _main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    if argv is None:
        argv = sys.argv[1:]
    if not argv:
        parser.print_help()
        return 0
    args = parser.parse_args(argv)

    if args.remove is not None:
        _check_remove(parser, args)
        return remove_subscription(Path(args.abo or DEFAULT_SUBSCRIPTIONS_FILE), args.remove)

    if args.list is not None:
        _check_list(parser, args)
        return list_subscriptions(Path(args.abo or args.list))

    if args.download is not None:
        _check_download(parser, args)
        return run_downloads(Path(args.download), workers=args.jobs or None)

    if not args.term:
        parser.error("Suchbegriff fehlt (oder --download/--list/--remove verwenden).")
    return run_search(args)


if __name__ == "__main__":
    raise SystemExit(main())
