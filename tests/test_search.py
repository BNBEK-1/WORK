import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from citenotes.cli import main
from citenotes.index import DB_NAME, IndexReport, build_index, open_index
from citenotes.search import best_line, search

EXAMPLES = Path(__file__).parent.parent / "examples" / "notes"


@pytest.fixture
def notes(tmp_path):
    folder = tmp_path / "notes"
    shutil.copytree(EXAMPLES, folder, ignore=shutil.ignore_patterns(DB_NAME))
    build_index(folder)
    return folder


def find(folder, query, **options):
    with closing(open_index(folder)) as db:
        return search(db, query, **options)


@pytest.mark.parametrize(
    "query, path, heading",
    [
        ("what is overfitting", "machine-learning.md", "Overfitting"),
        ("why are range queries fast", "dbms.md", "Indexing"),
        ("conditions for deadlock", "operating-systems.txt", ""),
    ],
)
def test_best_passage_comes_first(notes, query, path, heading):
    top = find(notes, query)[0]
    assert (top.path, top.heading) == (path, heading)


def test_cited_line_holds_the_answer(notes):
    query = "transitive dependency"
    number, text = best_line(find(notes, query)[0], query)
    assert (notes / "dbms.md").read_text().splitlines()[number - 1] == text
    assert "transitive" in text


def test_cited_line_is_body_text_when_there_is_some(notes):
    query = "gradient descent"
    number, text = best_line(find(notes, query)[0], query)
    assert (number, text) == (10, "The gradient points toward the steepest increase of the loss.")


@pytest.mark.parametrize("query", ["capital of France", "photosynthesis", "the of and", "", "???"])
def test_returns_nothing_when_notes_do_not_cover_query(notes, query):
    assert find(notes, query) == []


def test_common_word_alone_is_not_enough_evidence(notes):
    query = "transformer attention model"
    assert find(notes, query) == []
    assert find(notes, query, min_coverage=0)


def test_quoted_phrase_needs_words_in_order(notes):
    assert find(notes, '"early stopping"')
    assert find(notes, "stopping early")
    assert not find(notes, '"stopping early"')


def test_index_follows_file_changes(notes):
    (notes / "dbms.md").unlink()
    (notes / "operating-systems.txt").write_text("Semaphores guard shared data.")
    (notes / "new.md").write_text("# Networks\nTCP uses a handshake.")
    assert build_index(notes) == IndexReport(added=1, updated=1, removed=1, unchanged=1)
    assert find(notes, "semaphore") and find(notes, "handshake")
    assert not find(notes, "deadlock") and not find(notes, "normalization")
    with closing(sqlite3.connect(notes / DB_NAME)) as db:
        orphans = db.execute(
            "SELECT COUNT(*) FROM postings WHERE passage_id NOT IN (SELECT id FROM passages)"
        ).fetchone()
    assert orphans == (0,)


def test_old_index_is_rebuilt(notes):
    with closing(sqlite3.connect(notes / DB_NAME)) as db:
        db.execute("PRAGMA user_version = 999")
    assert main(["search", str(notes), "deadlock"]) == 2
    assert build_index(notes).added == 3
    assert find(notes, "deadlock")


def test_hidden_folders_are_skipped(tmp_path):
    (tmp_path / ".trash").mkdir()
    (tmp_path / ".trash" / "old.md").write_text("secret")
    assert build_index(tmp_path).added == 0


def test_cli_exit_codes(notes, tmp_path, capsys):
    assert main(["search", str(notes), "page fault"]) == 0
    assert "operating-systems.txt:" in capsys.readouterr().out
    assert main(["search", str(notes), "photosynthesis"]) == 1
    assert "Not in your notes." in capsys.readouterr().out
    assert main(["search", str(tmp_path), "anything"]) == 2
    assert main(["index", str(tmp_path / "missing")]) == 2
