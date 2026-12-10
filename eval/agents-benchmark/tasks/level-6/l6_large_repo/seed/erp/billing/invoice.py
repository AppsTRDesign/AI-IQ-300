from decimal import Decimal

from ..config import DEFAULT_CURRENCY, INVOICE_PREFIX
from ..finance.tax_rules import tax_for
from ..sales.discounts import apply_discount


def build_invoice(number, lines, region, discount=Decimal("0")):
    """lines: list of (description, Decimal amount). Discount applies to every line."""
    net = sum((apply_discount(a, discount) for _, a in lines), Decimal("0.00"))
    tax = sum((tax_for(apply_discount(a, discount), region) for _, a in lines), Decimal("0.00"))
    return {"number": f"{INVOICE_PREFIX}-{number:05d}", "currency": DEFAULT_CURRENCY, "net": net, "tax": tax,
            "total": net + tax}
