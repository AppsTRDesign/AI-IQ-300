import random
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from inventory.models import Item
from inventory.report import total_cents, total_with_vat
from inventory.stock import Stock


def test_item_hash_follows_sku():
    a, b = Item("X", "one", 1), Item("X", "two", 2)
    assert a == b and hash(a) == hash(b)
    assert Item("X", "a", 1) != Item("Y", "a", 1)


def test_given_log_is_used():
    log = [{"sku": "old"}]
    out = Stock().restock(Item("A", "A", 1), 1, log)
    assert out is log and len(log) == 2


def test_three_stocks_three_logs():
    logs = [Stock().restock(Item(str(i), "x", 1), 1) for i in range(3)]
    assert [len(x) for x in logs] == [1, 1, 1]


def test_times_are_aware_utc():
    at = datetime.fromisoformat(Stock().restock(Item("T", "t", 1), 1)[0]["at"])
    assert at.tzinfo is not None and at.utcoffset().total_seconds() == 0


def test_vat_exact_on_many_totals():
    rnd = random.Random(5)
    for _ in range(400):
        s = Stock()
        for j in range(rnd.randint(1, 4)):
            s.add(Item(f"S{j}", "s", rnd.randint(1, 99999)), rnd.randint(1, 20))
        for rate in (1, 8, 18, 20):
            want = (Decimal(total_cents(s)) * (100 + rate) / Decimal(10000)).quantize(Decimal("0.01"), ROUND_HALF_UP)
            assert total_with_vat(s, rate) == f"{want}"


def test_zero_stock():
    assert total_with_vat(Stock()) == "0.00"
