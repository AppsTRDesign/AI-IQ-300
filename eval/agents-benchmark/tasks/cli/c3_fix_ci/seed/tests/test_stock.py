from datetime import datetime

from inventory.models import Item
from inventory.stock import Stock


def test_add_counts_levels():
    s = Stock()
    s.add(Item("A1", "Defter", 4590), 3)
    s.add(Item("A1", "Defter", 4590), 2)
    assert s.levels == {"A1": 5}


def test_restock_logs_are_separate():
    first = Stock().restock(Item("A1", "Defter", 4590), 1)
    second = Stock().restock(Item("B2", "Kalem", 1250), 4)
    assert [e["sku"] for e in first] == ["A1"]
    assert [e["sku"] for e in second] == ["B2"]


def test_restock_time_is_utc():
    log = Stock().restock(Item("C3", "Çanta", 38900), 1)
    at = datetime.fromisoformat(log[0]["at"])
    assert at.utcoffset() is not None and at.utcoffset().total_seconds() == 0
