from .formatting import (
    group_by_part_of_speech,
    highlight_word,
    pos_tone,
    split_word_forms,
    unique_synonyms,
)
from .lookup import lookup_word, normalise_query
from .parser import parse_suggestions, parse_vocabulary_page

__all__ = [
    "group_by_part_of_speech",
    "highlight_word",
    "lookup_word",
    "normalise_query",
    "parse_suggestions",
    "parse_vocabulary_page",
    "pos_tone",
    "split_word_forms",
    "unique_synonyms",
]
