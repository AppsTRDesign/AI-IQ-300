from decimal import Decimal

from billing.cart import Cart
from billing.invoice import make_invoice


def cart(*lines):
    c = Cart()
    for price, qty in lines:
        c.add("X", price, qty)
    return c


def test_issue_example():
    inv = make_invoice(cart(("100.00", 1)), "TR", 10)
    assert inv["discount"] == Decimal("10.00")
    assert inv["tax"] == Decimal("18.00")
    assert inv["total"] == Decimal("108.00")


def test_discount_and_tax_de():
    inv = make_invoice(cart(("19.99", 3)), "DE", 15)
    sub = Decimal("59.97")
    disc = Decimal("9.00")  # 8.9955 -> 9.00
    tax = (sub - disc) * 19 / 100
    assert inv["discount"] == disc
    assert inv["tax"] == tax.quantize(Decimal("0.01"))
    assert inv["total"] == (sub - disc + tax.quantize(Decimal("0.01")))


def test_empty_cart_all_zero():
    inv = make_invoice(Cart(), "TR", 10)
    assert all(inv[k] == Decimal("0.00") for k in ("subtotal", "discount", "tax", "total", "per_item"))


def test_per_item_still_right():
    inv = make_invoice(cart(("10.00", 1), ("20.00", 1)), "US", 0)
    assert inv["per_item"] == Decimal("15.00")


def test_no_discount_unchanged():
    inv = make_invoice(cart(("10.00", 2)), "TR", 0)
    assert inv["total"] == Decimal("24.00")
