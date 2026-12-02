"""Dateinamen fuer heruntergeladene Folgen."""

from __future__ import annotations

import re
from pathlib import Path

from .models import Episode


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
