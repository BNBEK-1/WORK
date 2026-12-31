import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "evaluation"))

import evaluate  # noqa: E402

from citenotes.passages import split_passages  # noqa: E402


def test_every_label_points_to_a_real_passage():
    headings = {
        (path.name, passage.heading)
        for path in (ROOT / "evaluation" / "notes").glob("*.md")
        for passage in split_passages(path.read_text(encoding="utf-8"))
    }
    labels = {(q["file"], q["heading"]) for q in evaluate.load_questions() if q["file"]}
    assert labels <= headings


def test_ranking_does_not_get_worse():
    questions = evaluate.load_questions()
    evaluate.rank_all(questions)
    ranks = [evaluate.rank_of_answer(q) for q in questions if q["file"]]
    assert sum(rank == 1 for rank in ranks) / len(ranks) >= 0.9
