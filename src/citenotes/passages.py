"""Split a note into passages that remember their line numbers."""

from __future__ import annotations

import re
from dataclasses import dataclass

MAX_WORDS = 120

_HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")


@dataclass(frozen=True)
class Passage:
    heading: str
    start_line: int
    end_line: int
    text: str


def split_passages(text: str, markdown: bool = True, max_words: int = MAX_WORDS) -> list[Passage]:
    """Group paragraphs under one heading into passages of about `max_words`.

    A paragraph is never cut, so one long paragraph can exceed the limit.
    Line numbers start at 1 and include both ends.
    """
    lines = text.splitlines()
    passages: list[Passage] = []
    heading = ""
    paragraph: list[int] = []
    group: list[int] = []
    fence = ""

    def words(indexes: list[int]) -> int:
        return sum(len(lines[i].split()) for i in indexes)

    def end_group() -> None:
        if group:
            first, last = group[0], group[-1]
            body = "\n".join(lines[first : last + 1])
            passages.append(Passage(heading, first + 1, last + 1, body))
            group.clear()

    def end_paragraph() -> None:
        if group and words(group) + words(paragraph) > max_words:
            end_group()
        group.extend(paragraph)
        paragraph.clear()

    for index, line in enumerate(lines):
        if markdown:
            marker = _FENCE.match(line)
            if marker and (not fence or marker.group(1) == fence):
                fence = "" if fence else marker.group(1)
            elif not fence and (match := _HEADING.match(line)):
                end_paragraph()
                end_group()
                heading = match.group(1)
                # Index the heading line itself, so a heading without a body is findable.
                paragraph.append(index)
                continue
        if line.strip() or fence:
            paragraph.append(index)
        else:
            end_paragraph()
    end_paragraph()
    end_group()
    return passages
