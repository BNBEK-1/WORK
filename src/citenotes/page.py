"""Build the HTML of the search page. Everything that comes from notes or a query is escaped."""

from __future__ import annotations

import re
from html import escape
from itertools import chain, zip_longest
from urllib.parse import urlencode

from citenotes.notes import Note
from citenotes.search import Result
from citenotes.text import clean, tokenize

MAX_QUERY = 500
FIRST_RESULTS = 5
SIDE_NOTES = 12
COVERS = 4  # cover colors in style.css

_FENCE = re.compile(r"^ {0,3}(```|~~~)")
_HEADING = re.compile(r"^( {0,3}#{1,6}\s+)(.+)$")

_SYMBOLS = """<svg class="hidden" aria-hidden="true">
<symbol id="search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></symbol>
<symbol id="open" viewBox="0 0 24 24"><path d="M12 6.5C10 5 7 4.5 3.5 4.5v14c3.5 0 6.5.5 8.5 2 2-1.5 5-2 8.5-2v-14C17 4.5 14 5 12 6.5zM12 6.5v14"/></symbol>
<symbol id="back" viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></symbol>
<symbol id="none" viewBox="0 0 24 24"><path d="M6 3h13v18H6zM9.5 3v18M4 7h3M4 12h3M4 17h3M12.5 10l4 4M16.5 10l-4 4"/></symbol>
</svg>"""

_LOGO = (
    '<svg class="logo" viewBox="0 0 32 32" aria-hidden="true"><rect x="5" y="3" width="23" height="26" rx="3"/>'
    '<path class="margin" d="M11.5 3v26"/><path class="mark" d="M15 12h9"/><path d="M15 19h9M15 24h5"/></svg>'
)

# An open notebook. style.css moves the pen and draws the yellow line under it.
_PICTURE = """<svg class="picture" viewBox="0 0 400 300" aria-hidden="true">
<path class="shade" d="M30 262h340"/>
<path class="back" d="M22 52q0-10 10-10h336q10 0 10 10v196q0 10-10 10H32q-10 0-10-10z"/>
<path class="sheet" d="M200 46C168 28 92 26 36 36v206c56-10 132-8 164 10zM200 46c32-18 108-20 164-10v206c-56-10-132-8-164 10z"/>
<path class="rule" d="M78 74c36-4 74-2 104 6M78 102c36-4 74-2 104 6M78 130c36-4 74-2 104 6M78 158c36-4 74-2 104 6M78 186c36-4 74-2 104 6"/>
<path class="rule" d="M222 80c30-8 68-10 122-6M222 108c30-8 68-10 122-6M222 164c30-8 68-10 122-6M222 192c30-8 68-10 90-9"/>
<path class="edge" d="M64 34v206"/>
<path class="stroke" pathLength="1" d="M222 136c30-8 68-10 122-6"/>
<path class="rule strong" d="M222 136c30-8 68-10 122-6"/>
<path class="fold" d="M200 46v206"/>
<g class="pen"><path class="tip" d="M222 136l4-15 11 8z"/><path class="barrel" d="M226 121l44-62 20 14-43 62q-6 2-13-2t-8-12z"/><path class="cap" d="M258 76l12-17 20 14-12 17z"/></g>
</svg>"""


def _icon(name: str) -> str:
    return f'<svg class="icon" aria-hidden="true"><use href="#{name}"/></svg>'


def _count(number: int, word: str) -> str:
    return f"{number} {word}{'' if number == 1 else 's'}"


def _terms(query: str) -> set[str]:
    return {token.term for token in tokenize(clean(query))}


def _note_link(path: str, line: int | None = None, query: str = "") -> str:
    parts = {"path": path, **({"q": query} if query else {})}
    return escape(f"/note?{urlencode(parts)}" + (f"#L{line}" if line else ""))


def highlight(line: str, terms: set[str]) -> str:
    """Escape a line for HTML and mark the words that match the query."""
    parts = []
    done = 0
    for token in tokenize(line):
        if token.term in terms:
            parts.append(escape(line[done : token.start]))
            parts.append(f"<mark>{escape(line[token.start : token.end])}</mark>")
            done = token.end
    parts.append(escape(line[done:]))
    return "".join(parts)


def _rows(lines: list[str], first: int, terms: set[str], markdown: bool, anchors: bool = False) -> str:
    """Draw lines on ruled paper, with their numbers in the margin. No character is left out."""
    rows = []
    fence = ""
    for number, line in enumerate(lines, first):
        kind, text = "", highlight(line, terms)
        marker = _FENCE.match(line) if markdown else None
        if marker and (not fence or marker.group(1) == fence):
            fence, kind = "" if fence else marker.group(1), "code"
        elif fence:
            kind = "code"
        elif markdown and (heading := _HEADING.match(line)):
            kind = "heading"
            text = f"<span>{escape(heading.group(1))}</span>{highlight(heading.group(2), terms)}"
        row = f' id="L{number}"' if anchors else ""
        cell = f' class="{kind}"' if kind else ""
        rows.append(f'<tr{row}><th scope="row">{number}</th><td{cell}>{text}</td></tr>')
    return f'<table class="paper">{"".join(rows)}</table>'


def _search_form(query: str, large: bool = False) -> str:
    return (
        f'<form role="search" action="/"{" class=large" if large else ""}>{_icon("search")}'
        '<input type="search" name="q" aria-label="Search your notes" placeholder="Search your notes" '
        f'maxlength="{MAX_QUERY}" value="{escape(query)}"{" autofocus" if large else ""}>'
        "<button>Search</button></form>"
    )


def _layout(title: str, body: str, query: str | None) -> str:
    form = "" if query is None else _search_form(query)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape(title)}</title><link rel="stylesheet" href="/style.css"></head><body>{_SYMBOLS}'
        f'<header><a class="home" href="/">{_LOGO}citenotes</a>{form}</header>{body}</body></html>'
    )


def render_home(notes: list[Note]) -> str:
    passages = sum(note.passages for note in notes)
    if not notes:
        body = (
            '<main class="start"><h1>No notes here yet</h1><p class="lead">Add .md or .txt files to the folder, '
            "then start <code>citenotes serve</code> again.</p></main>"
        )
        return _layout("citenotes", body, None)

    # One topic from each note in turn, so the suggestions show what the whole folder is about.
    by_note = zip_longest(*([topic.name for topic in note.topics] for note in notes))
    topics = list(dict.fromkeys(name for name in chain.from_iterable(by_note) if name and _terms(name)))[:6]
    chips = "".join(f'<li><a href="{escape("/?" + urlencode({"q": name}))}">{escape(name)}</a></li>' for name in topics)
    suggestions = f'<div class="try"><p id="try">Topics in your notes</p><ul aria-labelledby="try">{chips}</ul></div>'
    books = []
    for number, note in enumerate(notes):
        shown = "".join(f"<li>{escape(topic.name)}</li>" for topic in note.topics[:3])
        more = f"<li>and {len(note.topics) - 3} more</li>" if len(note.topics) > 3 else ""
        inside = f"<ul>{shown}{more}</ul>" if shown else f"<p>{_count(note.passages, 'passage')}</p>"
        books.append(
            f'<li><a href="{_note_link(note.path)}"><span class="book"><span class="cover c{number % COVERS}">'
            f'<span class="label"><strong>{escape(note.title)}</strong><span>{escape(note.path)}</span></span></span></span>'
            f"{inside}</a></li>"
        )
    body = (
        f'<main class="start"><div class="hero"><div><h1>Find it in your notes</h1>'
        f'<p class="lead">Searches {_count(len(notes), "note")} and shows the file and line of every answer. '
        "If your notes don’t cover it, it says so.</p>"
        f'{_search_form("", large=True)}{suggestions if chips else ""}</div>{_PICTURE}</div>'
        f'<section><h2>Your notes</h2><ul class="books">{"".join(books)}</ul></section>'
        f'<footer>{_count(passages, "passage")} indexed. Everything stays on this computer. '
        'Put words in "double quotes" to find them in that order.</footer></main>'
    )
    return _layout("citenotes", body, None)


def _result(result: Result, query: str, terms: set[str]) -> str:
    lines = result.text.splitlines()
    source = f"{result.path}, lines {result.start_line}\u2013{result.end_line}"
    absent = terms - {token.term for token in tokenize(result.text)}
    # Show the words as they were typed, not in their indexed form.
    missing = dict.fromkeys(
        clean(query)[token.start : token.end] for token in tokenize(clean(query)) if token.term in absent
    )
    note = f" Without: {escape(', '.join(missing))}." if missing else ""
    markdown = result.path.lower().endswith((".md", ".markdown"))
    return (
        f"<article><div><h2>{escape(result.heading or result.path)}</h2>"
        f'<p>{escape(source)}</p></div><a class="open" href="{_note_link(result.path, result.start_line, query)}">'
        f'{_icon("open")}Open in note</a>{_rows(lines, result.start_line, terms, markdown)}'
        f'<p class="covers"><progress max="1" value="{result.coverage:.2f}" aria-hidden="true"></progress>'
        f"Covers {result.coverage:.0%} of your question.{note}</p></article>"
    )


def _side(notes: list[Note], current: str = "", counts: dict[str, int] | None = None) -> str:
    items = "".join(
        f'<li><a href="{_note_link(note.path)}"{" aria-current=page" if note.path == current else ""}>'
        f'<i class="thumb c{number % COVERS}"></i><span>{escape(note.title)}</span>'
        + (f"<b>{counts[note.path]}<span class=hidden> found</span></b>" if counts and note.path in counts else "")
        + "</a></li>"
        for number, note in enumerate(notes[:SIDE_NOTES])
    )
    rest = f'<li><a href="/">All {len(notes)} notes</a></li>' if len(notes) > SIDE_NOTES else ""
    return f'<nav aria-labelledby="side"><h2 id="side">Your notes</h2><ul>{items}{rest}</ul></nav>'


def render_results(
    query: str, results: list[Result], closest: list[Result], notes: list[Note], show_all: bool = False
) -> str:
    terms = _terms(query)
    counts: dict[str, int] = {}
    for result in results:
        counts[result.path] = counts.get(result.path, 0) + 1
    if results:
        shown = results if show_all else results[:FIRST_RESULTS]
        found = f'<p class="found" role="status">{_count(len(results), "passage")} found, best first</p>'
        body = found + "".join(_result(result, query, terms) for result in shown)
        if len(shown) < len(results):
            link = escape("/?" + urlencode({"q": query, "all": 1}))
            body += f'<p><a class="more" href="{link}">Show all {len(results)}</a></p>'
    else:
        body = (
            f'<div class="empty" role="status">{_icon("none")}<h1>Not in your notes</h1>'
            "<p>No passage covers enough of this question. Try the words your notes use.</p></div>"
        )
        if closest:
            body += '<h2 class="closest">Closest passages, not an answer</h2>'
            body += "".join(_result(result, query, terms) for result in closest)
    return _layout(f"{query} - citenotes", f'<div class="split">{_side(notes, counts=counts)}<main>{body}</main></div>', query)


def render_note(note: Note, lines: list[str], notes: list[Note], query: str = "") -> str:
    markdown = note.path.lower().endswith((".md", ".markdown"))
    topics = "".join(f'<li><a href="#L{topic.line}">{escape(topic.name)}</a></li>' for topic in note.topics)
    contents = f'<nav class="topics" aria-label="Topics in this note"><ul>{topics}</ul></nav>' if topics else ""
    back = (
        f'<a class="back" href="{escape("/?" + urlencode({"q": query}))}">{_icon("back")}Back to results</a>'
        if query
        else f'<a class="back" href="/">{_icon("back")}All notes</a>'
    )
    paper = _rows(lines, 1, _terms(query), markdown, anchors=True) if lines else "<p>This note is empty.</p>"
    main = (
        f'<main class="reading">{back}<h1>{escape(note.title)}</h1>'
        f'<p class="found">{escape(note.path)}, {_count(len(lines), "line")}</p>{contents}<article>{paper}</article></main>'
    )
    return _layout(f"{note.title} - citenotes", f'<div class="split">{_side(notes, note.path)}{main}</div>', query)
