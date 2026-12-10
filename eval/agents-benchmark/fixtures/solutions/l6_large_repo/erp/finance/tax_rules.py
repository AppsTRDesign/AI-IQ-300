"""Tax rates per region and the tax of an amount."""
from decimal import ROUND_HALF_UP, Decimal

RATES = {
    "TR": Decimal("0.20"),
    "EU-1": Decimal("0.19"),
    "EU-2": Decimal("0.0775"),
    "US-NY": Decimal("0.08875"),
    "NONE": Decimal("0"),
}


def round_tax(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def tax_for(amount, region):
    """Tax of `amount` (Decimal) in `region`, in cents (Decimal, 2 places)."""
    rate = RATES[region]
    return round_tax(Decimal(amount) * rate)
