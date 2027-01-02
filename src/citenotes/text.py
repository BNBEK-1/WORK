"""Turn text into searchable terms."""

from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

# Python's \w leaves out Devanagari vowel signs, which would split Hindi words
# in the middle, so the Devanagari letters and signs are listed explicitly.
_TOKEN = re.compile(r"[^\W_][\w\u0300-\u036f\u0900-\u0963\u0966-\u097f]*")

STOPWORDS = frozenset(
    ["a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "can", "could", "did", "do", "does", "for", "from", "had", "has", "have", "how", "i", "if", "in", "into", "is", "it", "its", "me", "my", "of", "on", "or", "should", "so", "than", "that", "the", "their", "them", "then", "there", "these", "they", "this", "to", "was", "we", "were", "what", "when", "where", "which", "who", "why", "will", "with", "would", "you", "your"]
)


class Token(NamedTuple):
    term: str
    position: int
    start: int
    end: int


def normalize(word: str) -> str:
    """Lowercase a word and remove common English plural endings."""
    word = word.lower()
    if len(word) <= 3 or not word.isascii():
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("sses", "xes", "ches", "shes")) and len(word) > 4 and word != "caches":
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def tokenize(text: str) -> list[Token]:
    """Return the terms of `text` without stopwords.

    Stopwords still use up a position, so a phrase such as "rate of change"
    only matches text with exactly one word between "rate" and "change".
    """
    tokens = []
    for position, match in enumerate(_TOKEN.finditer(text)):
        if match.group().lower() not in STOPWORDS:
            tokens.append(Token(normalize(match.group()), position, *match.span()))
    return tokens


def clean(text: str) -> str:
    """Use one Unicode form, so equal-looking words compare as equal."""
    return unicodedata.normalize("NFC", text)
