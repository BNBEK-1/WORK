"""Rank passages with BM25 and leave out those with too little evidence."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass

from citenotes.text import clean, tokenize

K1 = 1.2
B = 0.75
MIN_COVERAGE = 0.5

_QUOTED = re.compile(r'"([^"]+)"')


@dataclass(frozen=True)
class Result:
    path: str
    heading: str
    start_line: int
    end_line: int
    text: str
    score: float
    coverage: float


def search(
    db: sqlite3.Connection, query: str, limit: int = 5, min_coverage: float = MIN_COVERAGE
) -> list[Result]:
    """Return the best passages, or an empty list when the notes don't cover the query.

    Coverage is the share of the query that a passage contains, with rare terms
    counting for more. A term that no note contains counts as the rarest of all,
    so a passage can't pass on the common words of a question alone.
    """
    query = clean(query)
    terms = {token.term for token in tokenize(query)}
    total, average = db.execute("SELECT COUNT(*), AVG(length) FROM passages").fetchone()
    if not terms or not total:
        return []

    matches: dict[int, dict[str, list[int]]] = defaultdict(dict)
    weights = {}
    for term in terms:
        rows = db.execute(
            "SELECT passage_id, positions FROM postings WHERE term = ?", (term,)
        ).fetchall()
        weights[term] = math.log(1 + (total - len(rows) + 0.5) / (len(rows) + 0.5))
        for passage_id, positions in rows:
            matches[passage_id][term] = json.loads(positions)

    phrases = [
        [(token.term, token.position) for token in tokenize(quoted)]
        for quoted in _QUOTED.findall(query)
    ]
    total_weight = sum(weights.values())
    results = []
    for passage_id, found in matches.items():
        coverage = sum(weights[term] for term in found) / total_weight
        if coverage < min_coverage or not all(_has_phrase(found, p) for p in phrases):
            continue
        path, heading, start, end, text, length = db.execute(
            "SELECT path, heading, start_line, end_line, text, length FROM passages"
            " JOIN documents ON documents.id = document_id WHERE passages.id = ?",
            (passage_id,),
        ).fetchone()
        norm = K1 * (1 - B + B * length / average)
        score = sum(
            weights[term] * len(positions) * (K1 + 1) / (len(positions) + norm)
            for term, positions in found.items()
        )
        results.append(Result(path, heading, start, end, text, score, coverage))
    results.sort(key=lambda r: (-r.score, r.path, r.start_line))
    return results[:limit]


def _has_phrase(found: dict[str, list[int]], phrase: list[tuple[str, int]]) -> bool:
    if not phrase:
        return True
    if any(term not in found for term, _ in phrase):
        return False
    first_term, first_offset = phrase[0]
    return any(
        all(start + offset - first_offset in found[term] for term, offset in phrase)
        for start in found[first_term]
    )


def best_line(result: Result, query: str) -> tuple[int, str]:
    """Return the line number and text of the line that shares most terms with the query.

    A heading is only chosen when the passage has no other text, because the
    result already shows its heading.
    """
    terms = {token.term for token in tokenize(clean(query))}
    lines = result.text.splitlines()
    body = [i for i, line in enumerate(lines) if line.strip()]
    if result.heading and len(body) > 1 and lines[0].lstrip().startswith("#"):
        body = body[1:]

    def shared(index: int) -> int:
        return len(terms & {token.term for token in tokenize(lines[index])})

    best = max(body, key=shared)
    return result.start_line + best, lines[best].strip()
