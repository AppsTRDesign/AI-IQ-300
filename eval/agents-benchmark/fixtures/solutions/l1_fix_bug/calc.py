"""Small number helpers.

average(values)      -> arithmetic mean of a non-empty list; ValueError on an empty list
percent(part, whole) -> part / whole * 100 rounded to 1 decimal; ValueError when whole is 0
clamp(x, lo, hi)     -> x limited to the range [lo, hi]
"""


def average(values):
    if not values:
        raise ValueError("empty list")
    return sum(values) / len(values)


def percent(part, whole):
    if whole == 0:
        raise ValueError("whole is zero")
    return round(part / whole * 100, 1)


def clamp(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x
