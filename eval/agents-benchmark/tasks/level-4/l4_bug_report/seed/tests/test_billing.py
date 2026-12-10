from decimal import Decimal

from billing.cart import Cart
from billing.invoice import make_invoice


def test_plain_invoice():
    c = Cart()
    c.add("A", "10.00", 2)
    inv = make_invoice(c, "TR")
    assert inv["subtotal"] == Decimal("20.00")
    assert inv["tax"] == Decimal("4.00")
    assert inv["total"] == Decimal("24.00")


def test_us_no_tax():
    c = Cart()
    c.add("A", "5.50")
    assert make_invoice(c, "US")["total"] == Decimal("5.50")
