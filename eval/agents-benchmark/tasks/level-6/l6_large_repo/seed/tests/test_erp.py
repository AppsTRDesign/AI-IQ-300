from decimal import Decimal

from erp.billing.invoice import build_invoice
from erp.sales.discounts import apply_discount


def test_discount():
    assert apply_discount(Decimal("100"), Decimal("10")) == Decimal("90.00")


def test_tr_invoice():
    inv = build_invoice(1, [("a", Decimal("100.00"))], "TR")
    assert inv["tax"] == Decimal("20.00") and inv["total"] == Decimal("120.00")
