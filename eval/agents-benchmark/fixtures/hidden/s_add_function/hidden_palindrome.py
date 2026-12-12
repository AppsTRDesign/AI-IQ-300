import pytest

from strutil import is_palindrome, reverse


@pytest.mark.parametrize("text", ["", "a", "abba", "Racecar", "A man, a plan, a canal: Panama!", "No 'x' in Nixon",
                                  "Was it a car or a cat I saw?", "12321"])
def test_true(text):
    assert is_palindrome(text) is True


@pytest.mark.parametrize("text", ["ab", "hello", "palindrome", "12 3", "Abca"])
def test_false(text):
    assert is_palindrome(text) is False


def test_reverse_unchanged():
    assert reverse("abc") == "cba"
