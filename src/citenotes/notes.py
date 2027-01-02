"""Read whole notes back from the index, so the page shows exactly the lines that were searched."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import PurePosixPath

_HEADING_LINE = re.compile(r"^ {0,3}(#{1,6})\s")


@dataclass(frozen=True)
class Topic:
    name: str
    line: int


@dataclass(frozen=True)
class Note:
    path: str
    title: str
    topics: tuple[Topic, ...]
    passages: int


def _is_markdown(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() in {".md", ".markdown"}


def _title_from_name(path: str) -> str:
    words = re.sub(r"[-_\s]+", " ", PurePosixPath(path).stem).strip() or path
    return words[0].upper() + words[1:]


def list_notes(db: sqlite3.Connection) -> list[Note]:
    """Describe every indexed note: its title, its topics and where each one starts."""
    headings: dict[str, list[tuple[int, Topic]]] = {}
    counts: dict[str, int] = {}
    rows = db.execute(
        "SELECT path, heading, start_line, text FROM documents"
        " LEFT JOIN passages ON document_id = documents.id ORDER BY path, start_line"
    )
    for path, heading, line, text in rows:
        found = headings.setdefault(path, [])
        counts[path] = counts.get(path, 0) + (text is not None)
        mark = _HEADING_LINE.match(text) if text and heading and _is_markdown(path) else None
        if mark:
            found.append((len(mark.group(1)), Topic(heading, line)))

    notes = []
    for path, found in headings.items():
        # A single top-level heading at the start is the title of the note, not one of its topics.
        titled = found and found[0][0] == 1 and sum(level == 1 for level, _ in found) == 1
        title = found[0][1].name if titled else _title_from_name(path)
        topics = tuple(topic for _, topic in (found[1:] if titled else found))
        notes.append(Note(path, title, topics, counts[path]))
    return notes


def read_note(db: sqlite3.Connection, path: str) -> list[str] | None:
    """Return the lines of an indexed note, or None when the index has no such note.

    The path is only looked up in the index and never opened, so a request can't reach other files.
    """
    if db.execute("SELECT 1 FROM documents WHERE path = ?", (path,)).fetchone() is None:
        return None
    lines: list[str] = []
    for start, text in db.execute(
        "SELECT start_line, text FROM passages JOIN documents ON documents.id = document_id"
        " WHERE path = ? ORDER BY start_line",
        (path,),
    ):
        lines.extend([""] * (start - 1 - len(lines)))  # blank lines between passages
        lines.extend(text.splitlines())
    return lines
