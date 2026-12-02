"""Ausnahmen des Programms."""

from __future__ import annotations

class ApiError(RuntimeError):
    """Fehler bei der Kommunikation mit der ARD-Audiothek-API."""


class SubscriptionError(RuntimeError):
    """Fehler beim Lesen oder Schreiben der Abo-Liste."""


class DownloadError(RuntimeError):
    """Fehler beim Herunterladen einer Episode."""


class DownloadCancelled(Exception):
    """Der Benutzer hat den Lauf abgebrochen."""
