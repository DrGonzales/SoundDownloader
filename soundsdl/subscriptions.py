"""Lesen und Schreiben der Abo-Liste."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .errors import SubscriptionError
from .models import Podcast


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
