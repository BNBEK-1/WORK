"""A search page for the browser, served only on this computer."""

from __future__ import annotations

from contextlib import closing
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from citenotes.index import NotesIndexError, open_index
from citenotes.search import Result, search
from citenotes.text import clean, tokenize

HOST = "127.0.0.1"
MAX_QUERY = 500

_STYLE = """
:root { color-scheme: light dark; --bg: #f6f8f7; --card: #fff; --ink: #17211d; --soft: #55645d;
  --line: #d5ddd9; --mark: #ffe27a; --accent: #146c4c; }
@media (prefers-color-scheme: dark) { :root { --bg: #111714; --card: #19211d; --ink: #e6eeea;
  --soft: #9fb0a8; --line: #2e3a34; --mark: #6b5710; --accent: #6fd0a6; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.55 system-ui, sans-serif; }
main { max-width: 46rem; margin: 0 auto; padding: 2.5rem 1rem 4rem; }
h1 { margin: 0 0 1rem; font-size: 1.4rem; }
h1 a { color: inherit; text-decoration: none; }
form { display: flex; gap: .5rem; }
input, button { font: inherit; padding: .65rem .9rem; border-radius: .5rem; }
input { flex: 1; min-width: 0; border: 1px solid var(--soft); background: var(--card); color: inherit; }
button { border: 0; background: var(--accent); color: var(--bg); font-weight: 600; cursor: pointer; }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
.hint, .meta { color: var(--soft); font-size: .9rem; }
.empty { margin-top: 2rem; }
.empty h2 { margin: 0; font-size: 1.25rem; }
article { margin-top: 1.25rem; background: var(--card); border: 1px solid var(--line);
  border-radius: .6rem; overflow: hidden; }
article h2 { margin: 0; padding: .8rem 1rem 0; font-size: 1.05rem; overflow-wrap: anywhere; }
.meta { margin: 0; padding: 0 1rem .7rem; overflow-wrap: anywhere; }
table { width: 100%; border-collapse: collapse; border-top: 1px solid var(--line);
  font: .9rem/1.6 ui-monospace, monospace; }
th { width: 3.5rem; padding: 0 .7rem; text-align: right; vertical-align: top; font-weight: 400;
  color: var(--soft); border-right: 1px solid var(--line); user-select: none; }
td { padding: 0 .9rem; white-space: pre-wrap; overflow-wrap: anywhere; }
tr:first-child > * { padding-top: .5rem; }
tr:last-child > * { padding-bottom: .5rem; }
mark { background: var(--mark); color: inherit; border-radius: .2rem; }
"""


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


def _render_result(result: Result, terms: set[str]) -> str:
    rows = "".join(
        f'<tr><th scope="row">{number}</th><td>{highlight(line, terms)}</td></tr>'
        for number, line in enumerate(result.text.splitlines(), result.start_line)
    )
    source = f"{result.path}, lines {result.start_line}\u2013{result.end_line}"
    title = result.heading or result.path
    return (
        f"<article><h2>{escape(title)}</h2>"
        f'<p class="meta">{escape(source)} · covers {result.coverage:.0%} of your question</p>'
        f"<table>{rows}</table></article>"
    )


def render_page(query: str, results: list[Result]) -> str:
    if not query:
        body = '<p class="hint">Put words in "double quotes" to find them in that order.</p>'
    elif results:
        terms = {token.term for token in tokenize(clean(query))}
        body = "".join(_render_result(result, terms) for result in results)
    else:
        body = (
            '<div class="empty"><h2>Not in your notes</h2>'
            "<p>No passage covers enough of this question. Try the words your notes use.</p></div>"
        )
    title = f"{query} - citenotes" if query else "citenotes"
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(title)}</title><style>{_STYLE}</style></head><body><main>"
        '<h1><a href="/">citenotes</a></h1><form role="search">'
        '<input type="search" name="q" aria-label="Search your notes" '
        f'placeholder="Search your notes" maxlength="{MAX_QUERY}" value="{escape(query)}"'
        f'{"" if query else " autofocus"}>'
        f"<button>Search</button></form>{body}</main></body></html>"
    )


def make_server(folder: Path, port: int) -> ThreadingHTTPServer:
    """Create a server for an indexed folder. Port 0 picks a free port."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            # Without this check, a website could point its own domain at
            # 127.0.0.1 and read the notes through the visitor's browser.
            own_port = self.server.server_address[1]
            if self.headers.get("Host") not in {f"{HOST}:{own_port}", f"localhost:{own_port}"}:
                self._send(403, "Forbidden", "text/plain")
                return
            url = urlsplit(self.path)
            if url.path != "/":
                self._send(404, "Not found", "text/plain")
                return
            query = parse_qs(url.query).get("q", [""])[0].strip()[:MAX_QUERY]
            try:
                with closing(open_index(folder)) as db:
                    results = search(db, query)
            except NotesIndexError as error:
                self._send(500, str(error), "text/plain")
                return
            self._send(200, render_page(query, results), "text/html")

        def _send(self, status: int, text: str, kind: str) -> None:
            data = text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; "
                "frame-ancestors 'none'; base-uri 'none'",
            )
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args) -> None:
            """Keep searches out of the terminal."""

    return ThreadingHTTPServer((HOST, port), Handler)
