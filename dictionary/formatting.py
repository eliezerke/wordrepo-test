"""Presentation helpers (port of ``dictionary.format.ts`` and ``highlight-word.tsx``)."""

from __future__ import annotations

import re

from markupsafe import Markup, escape

_FORMS_PREFIX = re.compile(r"^other forms?:\s*", re.IGNORECASE)
_KNOWN_POS = {"noun", "verb", "adjective", "adverb"}


def split_word_forms(word_forms: str | None) -> list[str]:
    """"Other forms: happier; happiest" -> ["happier", "happiest"]"""
    if not word_forms:
        return []
    stripped = _FORMS_PREFIX.sub("", word_forms)
    return [p.strip() for p in re.split(r"[;,]", stripped) if p.strip()]


def group_by_part_of_speech(definitions: list[dict]) -> list[dict]:
    """Group definitions by part of speech, in order of first appearance."""
    groups: dict[str, list[dict]] = {}
    for d in definitions:
        groups.setdefault(d.get("part_of_speech") or "other", []).append(d)
    return [{"part_of_speech": pos, "items": items} for pos, items in groups.items()]


def pos_tone(part_of_speech: str) -> str:
    """CSS modifier used to colour a part of speech (``pos-noun`` etc.)."""
    key = (part_of_speech or "").lower()
    return f"pos-{key}" if key in _KNOWN_POS else "pos-other"


def unique_synonyms(definitions: list[dict]) -> list[str]:
    seen: dict[str, None] = {}
    for d in definitions:
        for s in d.get("synonyms", []):
            seen.setdefault(s)
    return list(seen)


def highlight_word(text: str | None, word: str | None) -> Markup:
    """Italicise every occurrence of the headword (and its endings) in a sentence."""
    text = text or ""
    if not word:
        return escape(text)
    parts = re.split(rf"(\b{re.escape(word)}\w*)", text, flags=re.IGNORECASE)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(Markup('<em class="hl">{}</em>').format(part))
        else:
            out.append(escape(part))
    return Markup("").join(out)
