"""Measure ranking and the "Not in your notes" decision on labeled questions.

Run from the repository root: python evaluation/evaluate.py
"""

from __future__ import annotations

import json
import shutil
import tempfile
from contextlib import closing
from pathlib import Path

from citenotes.index import build_index, open_index
from citenotes.search import MIN_COVERAGE, search

HERE = Path(__file__).parent
CUTOFFS = [step / 20 for step in range(21)]


def load_questions() -> list[dict]:
    lines = (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def rank_all(questions: list[dict]) -> None:
    """Add the full ranking, with no minimum coverage, to each question."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "notes"
        shutil.copytree(HERE / "notes", folder)
        build_index(folder)
        with closing(open_index(folder)) as db:
            for question in questions:
                question["results"] = search(
                    db, question["question"], limit=1000, min_coverage=0
                )


def is_right(question: dict, result) -> bool:
    return (result.path, result.heading) == (question["file"], question["heading"])


def rank_of_answer(question: dict) -> int | None:
    for rank, result in enumerate(question["results"], 1):
        if is_right(question, result):
            return rank
    return None


def decisions(questions: list[dict], cutoff: float) -> dict[str, float]:
    """Score what a user sees when passages below `cutoff` are left out."""
    kept = [[r for r in q["results"] if r.coverage >= cutoff] for q in questions]
    covered = [(q, r) for q, r in zip(questions, kept) if q["file"]]
    missing = [r for q, r in zip(questions, kept) if not q["file"]]
    answered = sum(bool(r) for _, r in covered) / len(covered)
    declined = sum(not r for r in missing) / len(missing)
    return {
        "answered": answered,
        "right_first": sum(bool(r) and is_right(q, r[0]) for q, r in covered) / len(covered),
        "declined": declined,
        "balanced": (answered + declined) / 2,
    }


def tune(questions: list[dict]) -> float:
    """Return the cutoff with the best balanced accuracy, the middle one on a tie."""
    scores = {cutoff: decisions(questions, cutoff)["balanced"] for cutoff in CUTOFFS}
    best = [cutoff for cutoff in CUTOFFS if scores[cutoff] == max(scores.values())]
    return best[len(best) // 2]


def main() -> None:
    questions = load_questions()
    rank_all(questions)
    split = {name: [q for q in questions if q["split"] == name] for name in ("tune", "test")}

    ranks = [rank_of_answer(q) for q in split["test"] if q["file"]]
    print(f"Ranking on {len(ranks)} test questions that the notes answer")
    for k in (1, 3, 5):
        print(f"  recall@{k}  {sum(r is not None and r <= k for r in ranks) / len(ranks):.2f}")
    print(f"  MRR       {sum(1 / r for r in ranks if r) / len(ranks):.2f}")

    tuned = tune(split["tune"])
    print(f"\nMinimum coverage tuned on the tune questions: {tuned:.2f}")
    print("\ncutoff  split  answered  right first  declined  balanced accuracy")
    for cutoff in sorted({0.0, MIN_COVERAGE, tuned}):
        for name, group in split.items():
            s = decisions(group, cutoff)
            print(
                f"{cutoff:.2f}    {name}   {s['answered']:.2f}      {s['right_first']:.2f}"
                f"         {s['declined']:.2f}      {s['balanced']:.2f}"
            )

    print(f"\nTest questions that go wrong at {tuned:.2f}")
    for question in split["test"]:
        kept = [r for r in question["results"] if r.coverage >= tuned]
        if question["file"] and not kept:
            print(f"  not found:    {question['question']}")
        elif question["file"] and not is_right(question, kept[0]):
            print(f"  wrong first:  {question['question']} -> {kept[0].heading}")
        elif not question["file"] and kept:
            print(f"  not declined: {question['question']} -> {kept[0].heading}")


if __name__ == "__main__":
    main()
