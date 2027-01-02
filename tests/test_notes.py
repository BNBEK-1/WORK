from contextlib import closing
from pathlib import Path

from citenotes.index import build_index, open_index
from citenotes.notes import list_notes, read_note

ROOT = Path(__file__).parent.parent


def indexed(folder):
    build_index(folder)
    return closing(open_index(folder))


def test_titles_and_topics(tmp_path):
    (tmp_path / "os.md").write_text("# Operating systems\n\n## Paging\n\nFrames.\n\n```\n# a comment\n```\n\n## Deadlock\n")
    (tmp_path / "two.md").write_text("# First\n\nText.\n\n# Second\n\nText.\n")
    (tmp_path / "my-old_list.txt").write_text("# not a heading in a text file\n")
    (tmp_path / "empty.md").write_text("")
    with indexed(tmp_path) as db:
        notes = {note.path: note for note in list_notes(db)}
    assert notes["os.md"].title == "Operating systems"
    assert [(topic.name, topic.line) for topic in notes["os.md"].topics] == [("Paging", 3), ("Deadlock", 11)]
    assert notes["two.md"].title == "Two"
    assert [topic.name for topic in notes["two.md"].topics] == ["First", "Second"]
    assert (notes["my-old_list.txt"].title, notes["my-old_list.txt"].topics) == ("My old list", ())
    assert (notes["empty.md"].title, notes["empty.md"].passages) == ("Empty", 0)


def test_a_note_keeps_every_line_in_place(tmp_path):
    files = [*ROOT.glob("evaluation/notes/*.md"), *ROOT.glob("examples/notes/*.*")]
    assert files
    for number, source in enumerate(files):
        (tmp_path / f"{number}{source.suffix}").write_bytes(source.read_bytes())
    (tmp_path / "gaps.md").write_text("\n\nOne.\n\n\n\n## Two\n\n```\na\n\n\nb\n```\n")
    with indexed(tmp_path) as db:
        for path in tmp_path.glob("*.*"):
            if path.suffix in {".md", ".txt"}:
                assert read_note(db, path.name) == path.read_text(encoding="utf-8").rstrip().splitlines()
        assert read_note(db, "../secret.md") is None
