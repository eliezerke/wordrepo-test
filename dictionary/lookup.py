"""Looks a word up on vocabulary.com and returns a normalised result.

Port of ``dictionary.functions.ts``. ``lookup_word`` always returns one of:

    {"status": "found", "entry": {...}}
    {"status": "not_found", "query": str, "suggestions": [str]}
    {"status": "error", "query": str, "message": str}
"""

from __future__ import annotations

import logging
import threading
import time
from urllib.parse import quote

import requests

from .parser import parse_suggestions, parse_vocabulary_page

log = logging.getLogger(__name__)

BASE_URL = "https://www.vocabulary.com/dictionary/"
MAX_QUERY_LENGTH = 80
REQUEST_TIMEOUT = 10  # seconds
CACHE_TTL = 60 * 60  # one hour, same as the original client-side staleTime
CACHE_MAX_ENTRIES = 500

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}

_cache: dict[str, tuple[float, dict]] = {}
_cache_lock = threading.Lock()


def normalise_query(raw: str | None) -> str:
    """Trim and cap a user query; returns "" when there is nothing to look up."""
    return (raw or "").strip()[:MAX_QUERY_LENGTH].strip()


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()


def _cache_get(key: str) -> dict | None:
    with _cache_lock:
        hit = _cache.get(key)
        if hit and hit[0] > time.monotonic():
            return hit[1]
        _cache.pop(key, None)
        return None


def _cache_put(key: str, value: dict) -> None:
    with _cache_lock:
        if len(_cache) >= CACHE_MAX_ENTRIES:
            _cache.pop(next(iter(_cache)))  # evict the oldest insertion
        _cache[key] = (time.monotonic() + CACHE_TTL, value)


def lookup_word(raw_query: str | None) -> dict:
    query = normalise_query(raw_query)
    if not query:
        return {"status": "error", "query": "", "message": "Type a word to look up."}

    key = query.lower()
    cached = _cache_get(key)
    if cached is not None:
        return cached

    url = BASE_URL + quote(query, safe="")
    try:
        res = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        log.exception("Dictionary lookup failed for %r", query)
        return {
            "status": "error",
            "query": query,
            "message": "We couldn't reach the dictionary. Try again.",
        }

    if not res.ok and res.status_code != 404:
        log.error("vocabulary.com responded %s for %r", res.status_code, query)
        return {
            "status": "error",
            "query": query,
            "message": "The dictionary is unavailable right now.",
        }

    html = res.text
    entry = parse_vocabulary_page(html, query)
    if entry:
        result = {"status": "found", "entry": entry}
    else:
        result = {
            "status": "not_found",
            "query": query,
            "suggestions": parse_suggestions(html),
        }
    _cache_put(key, result)
    return result
