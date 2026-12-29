"""Keep an inverted index of a notes folder in one SQLite file."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from citenotes.passages import split_passages
from citenotes.text import clean, tokenize

DB_NAME = ".citenotes.db"
MARKDOWN = {".md", ".markdown"}
SUFFIXES = MARKDOWN | {".txt"}
# Raise this when the schema, tokenizer or passage rules change.
FORMAT_VERSION = 1

_SCHEMA = """
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    digest TEXT NOT NULL
);
CREATE TABLE passages (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    heading TEXT NOT NULL,
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    text TEXT NOT NULL,
    length INTEGER NOT NULL
);
CREATE INDEX passages_by_document ON passages(document_id);
CREATE TABLE postings (
    term TEXT NOT NULL,
    passage_id INTEGER NOT NULL REFERENCES passages(id) ON DELETE CASCADE,
    positions TEXT NOT NULL,
    PRIMARY KEY (term, passage_id)
) WITHOUT ROWID;
CREATE INDEX postings_by_passage ON postings(passage_id);
"""


class NotesIndexError(Exception):
    """The index is missing or was built by another version."""


@dataclass(frozen=True)
class IndexReport:
    added: int
    updated: int
    removed: int
    unchanged: int


def _connect(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def _version(db: sqlite3.Connection) -> int:
    return db.execute("PRAGMA user_version").fetchone()[0]


def open_index(folder: Path) -> sqlite3.Connection:
    """Open an existing index for searching."""
    path = folder / DB_NAME
    if not path.is_file():
        raise NotesIndexError(f"No index in {folder}. Run: citenotes index {folder}")
    db = _connect(path)
    if _version(db) != FORMAT_VERSION:
        db.close()
        raise NotesIndexError(f"The index in {folder} is out of date. Run: citenotes index {folder}")
    return db


def find_notes(folder: Path) -> list[Path]:
    """List note files, leaving out hidden files and folders."""
    return sorted(
        path
        for path in folder.rglob("*")
        if path.suffix.lower() in SUFFIXES
        and path.is_file()
        and not any(part.startswith(".") for part in path.relative_to(folder).parts)
    )


def build_index(folder: Path) -> IndexReport:
    """Bring the index up to date. Unchanged files are not read into it again."""
    with closing(_connect(folder / DB_NAME)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if _version(db) != FORMAT_VERSION:
            for table in ("postings", "passages", "documents"):
                db.execute(f"DROP TABLE IF EXISTS {table}")
            for statement in _SCHEMA.split(";"):
                if statement.strip():
                    db.execute(statement)
            db.execute(f"PRAGMA user_version = {FORMAT_VERSION}")

        known = dict(db.execute("SELECT path, digest FROM documents"))
        added = updated = unchanged = 0
        seen = set()
        for path in find_notes(folder):
            name = path.relative_to(folder).as_posix()
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            seen.add(name)
            if known.get(name) == digest:
                unchanged += 1
                continue
            if name in known:
                db.execute("DELETE FROM documents WHERE path = ?", (name,))
                updated += 1
            else:
                added += 1
            _add(db, name, digest, data.decode("utf-8-sig", errors="replace"))

        removed = known.keys() - seen
        db.executemany("DELETE FROM documents WHERE path = ?", [(name,) for name in removed])
        return IndexReport(added, updated, len(removed), unchanged)


def _add(db: sqlite3.Connection, name: str, digest: str, text: str) -> None:
    document_id = db.execute(
        "INSERT INTO documents (path, digest) VALUES (?, ?)", (name, digest)
    ).lastrowid
    markdown = Path(name).suffix.lower() in MARKDOWN
    for passage in split_passages(clean(text), markdown):
        positions: dict[str, list[int]] = defaultdict(list)
        tokens = tokenize(passage.text)
        for token in tokens:
            positions[token.term].append(token.position)
        passage_id = db.execute(
            "INSERT INTO passages (document_id, heading, start_line, end_line, text, length)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                document_id,
                passage.heading,
                passage.start_line,
                passage.end_line,
                passage.text,
                len(tokens),
            ),
        ).lastrowid
        db.executemany(
            "INSERT INTO postings (term, passage_id, positions) VALUES (?, ?, ?)",
            [(term, passage_id, json.dumps(found)) for term, found in positions.items()],
        )
