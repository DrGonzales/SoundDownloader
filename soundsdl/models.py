"""Datenmodelle: Podcast, Episode und Download-Statistik."""

from __future__ import annotations

from dataclasses import dataclass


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
