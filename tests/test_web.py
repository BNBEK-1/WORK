import http.client
import threading
from urllib.parse import quote

import pytest

from citenotes.index import build_index
from citenotes.web import HOST, highlight, make_server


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


def test_highlight_matches_plurals():
    assert highlight("Two trees & a tree", {"tree"}) == (
        "Two <mark>trees</mark> &amp; a <mark>tree</mark>"
    )
