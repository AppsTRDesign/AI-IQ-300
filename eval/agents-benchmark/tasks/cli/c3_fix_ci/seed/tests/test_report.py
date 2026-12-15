from inventory.models import Item
from inventory.report import total_cents, total_with_vat
from inventory.stock import Stock


def _stock(*rows):
    s = Stock()
    for sku, cents, qty in rows:
        s.add(Item(sku, sku, cents), qty)
    return s


def test_total_cents():
    assert total_cents(_stock(("A1", 4590, 2), ("B2", 1250, 1))) == 10430


def test_vat_rounds_half_up():
    assert total_with_vat(_stock(("A1", 225, 1))) == "2.66"  # 2.655 -> 2.66
    assert total_with_vat(_stock(("A1", 125, 1))) == "1.48"  # 1.475 -> 1.48
