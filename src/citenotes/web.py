"""A search page for the browser, served only on this computer."""

from __future__ import annotations

from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from citenotes.index import NotesIndexError, open_index
from citenotes.notes import list_notes, read_note
from citenotes.page import MAX_QUERY, render_home, render_note, render_results
from citenotes.search import search

HOST = "127.0.0.1"
MAX_RESULTS = 20
CLOSEST = 2
CLOSEST_COVERAGE = 0.2
_STATIC = {"/style.css": ("style.css", "text/css; charset=utf-8"), "/font.woff2": ("font.woff2", "font/woff2")}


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
            if url.path in _STATIC:
                name, kind = _STATIC[url.path]
                self._send_bytes(200, (files("citenotes") / "static" / name).read_bytes(), kind, "max-age=3600")
                return
            if url.path not in {"/", "/note"}:
                self._send(404, "Not found", "text/plain")
                return
            given = parse_qs(url.query)
            query = given.get("q", [""])[0].strip()[:MAX_QUERY]
            try:
                with closing(open_index(folder)) as db:
                    page = self._note(db, given, query) if url.path == "/note" else self._search(db, given, query)
            except NotesIndexError as error:
                self._send(500, str(error), "text/plain")
                return
            if page is None:
                self._send(404, "This note is not in the index", "text/plain")
                return
            self._send(200, page, "text/html")

        def _search(self, db, given: dict[str, list[str]], query: str) -> str:
            notes = list_notes(db)
            if not query:
                return render_home(notes)
            results = search(db, query, MAX_RESULTS)
            closest = [] if results else search(db, query, CLOSEST, CLOSEST_COVERAGE)
            return render_results(query, results, closest, notes, show_all="all" in given)

        def _note(self, db, given: dict[str, list[str]], query: str) -> str | None:
            path = given.get("path", [""])[0]
            lines = read_note(db, path)
            if lines is None:
                return None
            notes = list_notes(db)
            return render_note(next(note for note in notes if note.path == path), lines, notes, query)

        def _send(self, status: int, text: str, kind: str) -> None:
            self._send_bytes(status, text.encode("utf-8"), f"{kind}; charset=utf-8", "no-store")

        def _send_bytes(self, status: int, data: bytes, kind: str, cache: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache)
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'self'; font-src 'self'; form-action 'self'; "
                "frame-ancestors 'none'; base-uri 'none'",
            )
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args) -> None:
            """Keep searches out of the terminal."""

    return ThreadingHTTPServer((HOST, port), Handler)
