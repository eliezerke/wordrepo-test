"""Turns a vocabulary.com dictionary page into a plain-dict word entry.

Port of the original TypeScript ``vocabulary-parser.ts``. The entry shape is:

    {
      "word": str,
      "short_description": str,
      "long_description": str,
      "word_forms": str | None,
      "pronunciations": [{"region": str, "ipa": str}],
      "definitions": [
        {"part_of_speech": str, "definition": str,
         "example": str | None, "synonyms": [str]}
      ],
    }
"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup, Tag

_WS = re.compile(r"\s+")
_QUOTES = re.compile(r'^[“"]+|[”"]+$')


def _clean(value: str | None) -> str:
    return _WS.sub(" ", value or "").strip()


def _text(el: Tag | None) -> str:
    return _clean(el.get_text()) if el is not None else ""


def _direct_children(el: Tag, class_name: str) -> list[Tag]:
    return el.find_all(class_=class_name, recursive=False)


def _parse_pronunciations(root: BeautifulSoup) -> list[dict]:
    section = root.select_one(".ipa-section")
    if section is None:
        return []
    out = []
    for block in section.select(".ipa-with-audio"):
        ipa = _text(block.select_one(".span-replace-h3"))
        if not ipa:
            continue
        if block.select_one(".us-flag-icon"):
            region = "US"
        elif block.select_one(".uk-flag-icon"):
            region = "UK"
        else:
            region = ""
        out.append({"region": region, "ipa": ipa})
    return out


def _parse_definitions(root: BeautifulSoup) -> list[dict]:
    lst = root.select_one(".word-definitions ol")
    if lst is None:
        return []
    out = []
    for li in lst.select("li.sense"):
        def_els = _direct_children(li, "definition")
        if not def_els:
            continue
        def_el = def_els[0]

        pos_el = def_el.select_one(".pos-icon")
        part_of_speech = _text(pos_el)
        if pos_el is not None:
            pos_el.decompose()
        definition = _text(def_el)

        example = None
        synonyms: list[str] = []
        contents = _direct_children(li, "defContent")
        if contents:
            content = contents[0]
            example_els = _direct_children(content, "example")
            if example_els:
                example = _QUOTES.sub("", _text(example_els[0])).strip() or None
            for group in _direct_children(content, "instances"):
                if _text(group.select_one(".detail")).lower() == "synonyms:":
                    synonyms = [s for s in (_text(a) for a in group.select("a.word")) if s]

        out.append(
            {
                "part_of_speech": part_of_speech,
                "definition": definition,
                "example": example,
                "synonyms": synonyms,
            }
        )
    return out


def parse_vocabulary_page(html: str, fallback_word: str) -> dict | None:
    """Return a word entry, or ``None`` when the page has no entry."""
    root = BeautifulSoup(html, "lxml")
    if root.select_one(".wordnotfound-wrapper"):
        return None

    definitions = _parse_definitions(root)
    short_description = _text(root.select_one("p.short"))
    if not definitions and not short_description:
        return None

    word_forms = _text(root.select_one("p.word-forms"))
    return {
        "word": _text(root.select_one("#hdr-word-area")) or fallback_word,
        "short_description": short_description,
        "long_description": _text(root.select_one("p.long")),
        "word_forms": word_forms or None,
        "pronunciations": _parse_pronunciations(root),
        "definitions": definitions,
    }


def parse_suggestions(html: str) -> list[str]:
    """Pull the "Did you mean" suggestions from a not-found page."""
    root = BeautifulSoup(html, "lxml")
    links = [_text(a) for a in root.select(".suggestions-wrapper a")]
    seen: dict[str, None] = {}
    for link in links:
        if link:
            seen.setdefault(link)
    return list(seen)[:12]
