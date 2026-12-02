"""Befehle der Kommandozeile: Suche, Abo-Liste anzeigen und bearbeiten."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .api import search_podcasts
from .config import MAX_CANDIDATES
from .errors import ApiError, SubscriptionError
from .models import Podcast
from .search import search_tokens, title_matches
from .subscriptions import add_subscriptions, load_subscriptions, save_subscriptions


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
