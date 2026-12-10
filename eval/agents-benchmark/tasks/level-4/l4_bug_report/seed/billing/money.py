from decimal import ROUND_HALF_UP, Decimal


def to_money(x):
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
