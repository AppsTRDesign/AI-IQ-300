import random
from datetime import datetime

from shop import is_open, pick_winner, tags_report


def test_open_now():
    assert is_open(now=datetime(2026, 12, 7, 10, 0)) is True


def test_winner():
    names = ["ada", "bora", "ceren"]
    assert pick_winner(names, rng=random.Random(3)) == random.Random(3).choice(names)


def test_tags():
    items = [{"tags": ["red", "sale"]}, {"tags": ["blue", "red"]}, {}]
    assert tags_report(items) == "blue, red, sale"
