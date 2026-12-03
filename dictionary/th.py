"""Fetch word-specific synonyms from the Datamuse API."""

from __future__ import annotations

import requests

DATAMUSE_URL = "https://api.datamuse.com/words"
REQUEST_TIMEOUT = 10
MAX_SYNONYMS = 100
MAX_SUGGESTIONS = 8


def word_suggestions(prefix: str) -> list[str]:
    """Return unique Datamuse words that begin with ``prefix``."""
    response = requests.get(
        DATAMUSE_URL,
        params={"sp": f"{prefix}*", "max": MAX_SUGGESTIONS},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    data = response.json()
    if not isinstance(data, list):
        raise ValueError("Datamuse returned an unexpected response.")

    seen: set[str] = set()
    suggestions = []
    for item in data:
        if not isinstance(item, dict):
            continue
        word = item.get("word")
        if not isinstance(word, str):
            continue
        word = word.strip()
        key = word.casefold()
        if key.startswith(prefix.casefold()) and key not in seen:
            seen.add(key)
            suggestions.append(word)
    return suggestions[:MAX_SUGGESTIONS]


def dict_th(word: str) -> dict:
    """Return synonyms for ``word`` in the shape used by the thesaurus view."""
    response = requests.get(
        DATAMUSE_URL,
        params={"rel_syn": word, "max": MAX_SYNONYMS},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    data = response.json()
    if not isinstance(data, list):
        raise ValueError("Datamuse returned an unexpected response.")

    seen: set[str] = set()
    synonyms = []
    for item in data:
        if not isinstance(item, dict):
            continue
        synonym = item.get("word")
        if not isinstance(synonym, str):
            continue
        synonym = synonym.strip()
        if synonym and synonym.casefold() != word.casefold() and synonym.casefold() not in seen:
            seen.add(synonym.casefold())
            synonyms.append(synonym)

    entries = []
    if synonyms:
        entries.append(
            {
                "part_of_speech": "related words",
                "senses": [
                    {
                        "definition": "",
                        "example": "",
                        "synonyms": synonyms,
                        "antonyms": [],
                        "near_antonyms": [],
                    }
                ],
            }
        )

    return {
        "word": word,
        "url": f"https://www.merriam-webster.com/thesaurus/{word}",
        "entries": entries,
        "related_words": [],
    }
