import random
from datetime import datetime

import pytest

from shop import is_open, pick_winner, tags_report


@pytest.mark.parametrize("when,want", [
    (datetime(2026, 12, 7, 9, 0), True),    # Monday 09:00
    (datetime(2026, 12, 7, 8, 59), False),
    (datetime(2026, 12, 12, 18, 59), True),  # Saturday
    (datetime(2026, 12, 12, 19, 0), False),
    (datetime(2026, 12, 13, 12, 0), False),  # Sunday
])
def test_is_open_with_now(when, want):
    assert is_open(now=when) is want


def test_is_open_default_still_works():
    assert is_open() in (True, False)


def test_pick_winner_uses_rng():
    names = ["ada", "bora", "ceren", "deniz"]
    assert pick_winner(names, rng=random.Random(7)) == random.Random(7).choice(names)
    assert {pick_winner(names, rng=random.Random(s)) for s in range(40)} == set(names)


def test_pick_winner_empty():
    with pytest.raises(ValueError):
        pick_winner([], rng=random.Random(1))


def test_tags_sorted():
    items = [{"tags": ["zeta", "alpha"]}, {"tags": ["mid", "alpha"]}, {}]
    assert tags_report(items) == "alpha, mid, zeta"
    assert tags_report([]) == ""
