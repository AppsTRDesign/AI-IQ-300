"""Prices of an order."""


def order_total(items: list[tuple[str, int, float]], discount: float = 0.0) -> float:
    """Sum of quantity x unit price, minus a discount in percent, rounded to 2 decimals."""
    gross = sum(qty * price for _, qty, price in items)
    return round(gross * (1 - discount / 100), 2)
