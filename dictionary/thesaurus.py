"""Thesaurus lookup adapter."""

from __future__ import annotations

import logging
from urllib.parse import quote

from .lookup import normalise_query
from .th import dict_th

log = logging.getLogger(__name__)

THESAURUS_URL = "https://www.merriam-webster.com/thesaurus/"


def build_thesaurus_url(word: str) -> str:
    """Build the public Merriam-Webster thesaurus URL for a word."""
    return THESAURUS_URL + quote(word.lower(), safe="")


def parse_thesaurus_response(data: dict) -> dict:
    """Normalize the dict returned by ``dictionary.th.dict_th``."""
    word = str(data.get("word") or "").strip()
    entries = data.get("entries")
    if not isinstance(entries, list):
        entries = []

    normalised_entries = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        senses = entry.get("senses")
        if not isinstance(senses, list):
            senses = []

        normalised_senses = []
        for sense in senses:
            if not isinstance(sense, dict):
                continue
            synonyms = sense.get("synonyms")
            if not isinstance(synonyms, list):
                synonyms = []
            normalised_senses.append(
                {
                    "definition": str(sense.get("definition") or ""),
                    "example": str(sense.get("example") or "") or None,
                    "synonyms": [
                        str(synonym).strip()
                        for synonym in synonyms
                        if str(synonym).strip()
                    ],
                }
            )

        if normalised_senses:
            normalised_entries.append(
                {
                    "part_of_speech": str(entry.get("part_of_speech") or "unknown"),
                    "senses": normalised_senses,
                }
            )

    return {
        "word": word,
        "url": build_thesaurus_url(word) if word else "",
        "entries": normalised_entries,
        "related_words": [
            str(word).strip()
            for word in (data.get("related_words") or [])
            if str(word).strip()
        ],
    }


def parse_thesaurus_page(html: str) -> list[dict]:
    """Compatibility parser for thesaurus HTML."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html or "", "html.parser")
    entries = []
    for block in soup.select("div[id^='thesaurus-entry-']"):
        pos_tag = block.select_one(".important-blue-link")
        part_of_speech = pos_tag.get_text(" ", strip=True) if pos_tag else "unknown"
        senses = []

        for sense_block in block.select(".vg-sseq-entry-item"):
            synonyms = []
            for list_container in sense_block.select(".thes-list"):
                label_tag = list_container.select_one(".thes-list-header")
                label = label_tag.get_text(" ", strip=True).lower() if label_tag else ""
                if "synonym" not in label or "antonym" in label:
                    continue
                synonyms.extend(
                    link.get_text(" ", strip=True)
                    for link in list_container.select(".thes-list-content a")
                    if link.get_text(" ", strip=True)
                )

            synonyms = list(dict.fromkeys(synonyms))
            if synonyms:
                senses.append({"synonyms": synonyms})

        if senses:
            entries.append({"part_of_speech": part_of_speech, "senses": senses})
    return entries


def lookup_thesaurus(raw_query: str | None) -> dict:
    """Look up thesaurus entries supplied by ``dictionary.th.dict_th``."""
    query = normalise_query(raw_query)
    if not query:
        return {"status": "error", "query": "", "message": "Type a word to look up."}

    try:
        data = dict_th(query)
        result = parse_thesaurus_response(data)
    except Exception:
        log.exception("Thesaurus lookup failed for %r", query)
        return {
            "status": "error",
            "query": query,
            "message": "We couldn't load the thesaurus. Try again.",
        }

    if result["entries"]:
        return {"status": "found", "query": query, **result}
    return {"status": "not_found", "query": query, "suggestions": []}
