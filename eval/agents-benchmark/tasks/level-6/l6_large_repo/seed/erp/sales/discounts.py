from decimal import ROUND_HALF_UP, Decimal


def apply_discount(amount: Decimal, percent: Decimal) -> Decimal:
    """Amount after a percent discount, rounded half-up to cents."""
    if not 0 <= percent <= 100:
        raise ValueError("percent out of range")
    return (amount * (Decimal(100) - percent) / Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
