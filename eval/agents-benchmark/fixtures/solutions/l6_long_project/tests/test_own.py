import datetime
from decimal import Decimal

import pytest

from expenses import budgets, models, reports, storage

D = datetime.date


@pytest.fixture
def s(tmp_path):
    st = storage.Store(tmp_path / "e.json")
    st.add(D(2025, 1, 1), Decimal("10"), "a")
    st.add(D(2025, 1, 2), Decimal("5"), "b")
    return st


def test_bad_amount():
    with pytest.raises(ValueError):
        models.Expense(1, D(2025, 1, 1), Decimal("-1"), "a")


def test_lower():
    assert models.Expense(1, D(2025, 1, 1), Decimal("1"), "A").category == "a"


def test_ids(s):
    assert [e.id for e in s.all()] == [1, 2]


def test_get(s):
    assert s.get(2).category == "b"


def test_delete(s):
    assert s.delete(1) and not s.delete(1)


def test_total(s):
    assert reports.total(s.all()) == Decimal("15")


def test_by_category(s):
    assert reports.by_category(s.all()) == {"a": Decimal("10"), "b": Decimal("5")}


def test_by_month(s):
    assert reports.by_month(s.all()) == {"2025-01": Decimal("15")}


def test_top(s):
    assert reports.top_categories(s.all(), 1) == [("a", Decimal("10"))]


def test_budget(tmp_path, s):
    b = budgets.Budgets(tmp_path / "b.json")
    b.set("a", 5)
    assert b.over_budget(s.all(), "2025-01") == {"a": Decimal("5")}
