import pytest

from textkit import slugify, word_count, wrap


def test_slug_turkish():
    assert slugify("Işık ve Gölge") == "isik-ve-golge"
    assert slugify("İstanbul Çarşı") == "istanbul-carsi"


def test_slug_edges():
    assert slugify("  --Hello, World!--  ") == "hello-world"
    assert slugify("!!!") == ""


def test_slug_lower():
    assert slugify("ABC Def") == "abc-def"


def test_wrap_exact_width():
    assert wrap("aa bb cc", 5) == ["aa bb", "cc"]


def test_wrap_long_word():
    assert wrap("abcdefgh x", 4) == ["abcd", "efgh", "x"]


def test_wrap_bad_width():
    with pytest.raises(ValueError):
        wrap("a", 0)


def test_count_case():
    assert word_count("Go go GO") == {"go": 3}


def test_count_apostrophe():
    assert word_count("don't stop, don't") == {"don't": 2, "stop": 1}
