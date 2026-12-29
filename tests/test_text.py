import pytest

from citenotes.text import tokenize


def terms(text):
    return [token.term for token in tokenize(text)]


@pytest.mark.parametrize(
    "plural, singular",
    [
        ("queries", "query"),
        ("indexes", "index"),
        ("classes", "class"),
        ("searches", "search"),
        ("caches", "cache"),
        ("trees", "tree"),
    ],
)
def test_plural_and_singular_share_a_term(plural, singular):
    assert terms(plural) == terms(singular)


@pytest.mark.parametrize("word", ["analysis", "loss", "status"])
def test_words_that_only_look_plural_are_kept(word):
    assert terms(word) == [word]


def test_hindi_words_stay_whole():
    assert terms("किताब में ज्ञान है।") == ["किताब", "में", "ज्ञान", "है"]


def test_stopwords_use_a_position():
    assert [(t.term, t.position) for t in tokenize("rate of change")] == [
        ("rate", 0),
        ("change", 2),
    ]
