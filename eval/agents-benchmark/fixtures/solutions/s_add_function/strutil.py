"""Small string helpers."""


def reverse(text: str) -> str:
    """Returns the text backwards."""
    return text[::-1]


def is_palindrome(text: str) -> bool:
    """True when the text reads the same backwards, ignoring case, spaces and punctuation."""
    s = [c.lower() for c in text if c.isalnum()]
    return s == s[::-1]
