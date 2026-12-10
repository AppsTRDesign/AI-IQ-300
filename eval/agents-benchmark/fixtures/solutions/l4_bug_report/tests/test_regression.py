from decimal import Decimal

from billing.cart import Cart
from billing.invoice import make_invoice


def test_tax_after_discount():
    c = Cart()
    c.add("A", "100.00")
    assert make_invoice(c, "TR", 10)["total"] == Decimal("108.00")


def test_empty_cart_does_not_crash():
    assert make_invoice(Cart(), "TR", 10)["total"] == Decimal("0.00")
