from .money import to_money


def discount_amount(subtotal, percent):
    """Discount for `percent` (0-100) of the subtotal."""
    if not 0 <= percent <= 100:
        raise ValueError("percent out of range")
    return to_money(subtotal * percent / 100)
