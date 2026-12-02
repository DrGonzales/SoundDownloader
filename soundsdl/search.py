"""Titelfilter fuer unscharfe Suchtreffer."""

from __future__ import annotations

import re

from .models import Podcast


# Fuellwoerter, die bei der Titelpruefung ignoriert werden. Dadurch passen
# "Kalk & Welk" und "Kalk und Welk" auf denselben Titel.
STOPWORDS = {"und", "and", "the", "der", "die", "das"}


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
