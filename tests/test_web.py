import http.client
import threading
from contextlib import closing
from urllib.parse import quote

import pytest

from citenotes.index import build_index, open_index
from citenotes.notes import list_notes
from citenotes.page import highlight, render_home, render_results
from citenotes.search import search
from citenotes.web import HOST, make_server


@pytest.fixture
def get(tmp_path):
    (tmp_path / "web.md").write_text("# Tags\n\nThe <script>alert(1)</script> tag runs code.\n")
    build_index(tmp_path)
    server = make_server(tmp_path, 0)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def request(path, host=f"{HOST}:{port}"):
        connection = http.client.HTTPConnection(HOST, port, timeout=5)
        connection.request("GET", path, headers={"Host": host})
        response = connection.getresponse()
        body = response.read().decode()
        connection.close()
        return response.status, body

    yield request
    server.shutdown()
    server.server_close()


def test_result_shows_source_and_marks_words(get):
    status, body = get("/?q=script+tag")
    assert status == 200
    assert "web.md, lines 1\u20133" in body
    assert "<mark>tag</mark> runs code." in body


def test_notes_and_query_are_escaped(get):
    assert "<script" not in get("/?q=script")[1]
    body = get("/?q=" + quote('"><img src=x>'))[1]
    assert "<img" not in body and "&quot;&gt;&lt;img" in body


def test_missing_answer_and_empty_query(get):
    assert "Not in your notes" in get("/?q=photosynthesis")[1]
    assert "Not in your notes" not in get("/")[1]


def test_other_host_names_and_paths_are_refused(get):
    status, body = get("/?q=script", host="attacker.example")
    assert (status, body) == (403, "Forbidden")
    assert get("/web.md")[0] == 404


def test_start_page_lists_notes_and_topics(tmp_path):
    (tmp_path / "os.md").write_text("# Operating <b>systems</b>\n\n## Paging & frames\n\nText.\n")
    build_index(tmp_path)
    with closing(open_index(tmp_path)) as db:
        page = render_home(list_notes(db))
    assert "Operating &lt;b&gt;systems&lt;/b&gt;" in page and "<b>systems" not in page
    assert 'href="/?q=Paging+%26+frames"' in page and 'href="/note?path=os.md"' in page
    assert "No notes here yet" in render_home([])


def test_note_page_shows_the_whole_note(get):
    status, body = get("/note?path=web.md&q=tag")
    assert status == 200
    assert '<tr id="L3">' in body and "<mark>tag</mark> runs code." in body
    assert "&lt;script&gt;" in body and "<script" not in body


def test_only_indexed_notes_can_be_opened(get, tmp_path):
    (tmp_path / "new.md").write_text("Not indexed yet.")
    for path in ("new.md", ".citenotes.db", "../web.md", "/etc/passwd", ""):
        assert get("/note?path=" + quote(path))[0] == 404
    assert get("/note?path=web.md", host="attacker.example")[0] == 403


def test_weak_matches_are_not_presented_as_answers(get):
    body = get("/?q=" + quote("script tag runs code on kubernetes"))[1]
    assert "Not in your notes" in body
    assert body.index("Not in your notes") < body.index("Closest passages, not an answer")
    assert "Without: kubernetes." in body


def test_long_result_lists_start_short(tmp_path):
    (tmp_path / "many.md").write_text("\n\n".join(f"## Tree {n}\n\nA tree." for n in range(8)))
    build_index(tmp_path)
    with closing(open_index(tmp_path)) as db:
        notes, results = list_notes(db), search(db, "tree", 20)
    assert render_results("tree", results, [], notes).count("<article>") == 5
    assert "Show all 8" in render_results("tree", results, [], notes)
    assert render_results("tree", results, [], notes, show_all=True).count("<article>") == 8


def test_page_needs_no_scripts_or_inline_styles(get):
    for path in ("/", "/?q=script", "/?q=nothing", "/note?path=web.md"):
        body = get(path)[1]
        assert "<script" not in body and "style=" not in body and "<style" not in body
    status, style = get("/style.css")
    assert status == 200 and "http" not in style


def test_highlight_matches_plurals():
    assert highlight("Two trees & a tree", {"tree"}) == (
        "Two <mark>trees</mark> &amp; a <mark>tree</mark>"
    )
