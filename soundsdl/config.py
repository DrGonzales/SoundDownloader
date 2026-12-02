"""Gemeinsame Konstanten und Einstellungen."""

from __future__ import annotations

from .version import __version__

API_URL = "https://api.ardaudiothek.de/graphql"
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
RETRYABLE_HTTP_CODES = {408, 425, 429, 500, 502, 503, 504}
