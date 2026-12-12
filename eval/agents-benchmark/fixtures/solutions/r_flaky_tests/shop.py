"""Shop helpers."""
import random
from datetime import datetime


def is_open(now=None):
    """Open Monday-Saturday, 09:00 to 18:59."""
    now = now or datetime.now()
    return now.weekday() < 6 and 9 <= now.hour < 19


def pick_winner(names, rng=None):
    """A random name from a non-empty list (ValueError when empty)."""
    if not names:
        raise ValueError("no names")
    return (rng or random).choice(names)


def tags_report(items):
    """'tag1, tag2, ...': every tag used by the items, once, alphabetical."""
    tags = set()
    for item in items:
        tags.update(item.get("tags", []))
    return ", ".join(sorted(tags))
