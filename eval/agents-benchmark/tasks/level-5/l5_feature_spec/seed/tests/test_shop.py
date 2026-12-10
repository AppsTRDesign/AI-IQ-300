from decimal import Decimal

from shop.cart import Cart
from shop.cli import main
from shop.pricing import quote


def test_quote_with_shipping():
    c = Cart()
    c.add("TEA", 2)
    q = quote(c)
    assert (q["subtotal"], q["shipping"], q["total"]) == (Decimal("170.00"), Decimal("39.90"), Decimal("209.90"))


def test_free_shipping():
    c = Cart()
    c.add("POT")
    c.add("CUP", 2)
    assert quote(c)["shipping"] == Decimal("0.00")


def test_cli(capsys):
    main(["TEA:1"])
    assert "total: 124.90" in capsys.readouterr().out
