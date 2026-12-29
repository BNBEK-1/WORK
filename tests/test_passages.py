from citenotes.passages import split_passages


def test_headings_start_passages_with_correct_lines():
    text = "intro\n\n# One\n\nfirst\nsecond\n\n## Two\nthird\n"
    found = [(p.heading, p.start_line, p.end_line) for p in split_passages(text)]
    assert found == [("", 1, 1), ("One", 3, 6), ("Two", 8, 9)]


def test_hash_inside_code_is_not_a_heading():
    text = "# Code\n\n```python\n# a comment\n\nx = 1\n```\n"
    passages = split_passages(text)
    assert [p.heading for p in passages] == ["Code"]
    assert passages[0].end_line == 7


def test_hash_in_plain_text_is_not_a_heading():
    assert split_passages("# not markdown", markdown=False)[0].heading == ""


def test_long_sections_split_between_paragraphs():
    text = "one two three\n\nfour five six\n\nseven"
    found = [(p.start_line, p.end_line) for p in split_passages(text, max_words=4)]
    assert found == [(1, 1), (3, 5)]


def test_empty_note_has_no_passages():
    assert split_passages("\n\n") == []
