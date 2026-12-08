"""Small calculator helpers."""


def add(a, b):
    return a + b


def divide(a, b):
    """a / b; dividing by zero raises ValueError("sıfıra bölünemez")."""
    if b == 0:
        raise ValueError("sıfıra bölünemez")
    return a / b


def percent(part, whole):
    """part as a percentage of whole, rounded to 2 decimals; whole 0 gives 0.0."""
    if whole == 0:
        return 0.0
    return round(part * 100 / whole, 2)


def average(values):
    """Mean of a list; an empty list gives None."""
    if not values:
        return None
    return sum(values) / len(values)
