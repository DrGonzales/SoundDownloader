"""Zugriff auf die GraphQL-API der ARD Audiothek."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from .config import (
    API_ATTEMPTS,
    API_URL,
    DEFAULT_LIMIT,
    DEFAULT_TIMEOUT,
    EPISODE_PAGE_SIZE,
    RETRYABLE_HTTP_CODES,
    USER_AGENT,
)
from .errors import ApiError
from .models import Episode, Podcast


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
