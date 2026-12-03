from .formatting import (
    group_by_part_of_speech,
    highlight_word,
    pos_tone,
    split_word_forms,
    unique_synonyms,
)
from .lookup import lookup_word, normalise_query
from .parser import parse_suggestions, parse_vocabulary_page
from .thesaurus import (
    build_thesaurus_url,
    lookup_thesaurus,
    parse_thesaurus_page,
    parse_thesaurus_response,
)
from .th import word_suggestions

__all__ = [
    "build_thesaurus_url",
    "group_by_part_of_speech",
    "highlight_word",
    "lookup_word",
    "lookup_thesaurus",
    "normalise_query",
    "parse_suggestions",
    "parse_thesaurus_page",
    "parse_thesaurus_response",
    "parse_vocabulary_page",
    "pos_tone",
    "split_word_forms",
    "unique_synonyms",
    "word_suggestions",
]
