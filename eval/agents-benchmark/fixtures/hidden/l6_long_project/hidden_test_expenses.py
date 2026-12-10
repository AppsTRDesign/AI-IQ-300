import datetime
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from expenses import budgets, csvio, models, reports, storage  # noqa: E402

D = datetime.date


@pytest.fixture
def store(tmp_path):
    return storage.Store(tmp_path / "e.json")


def fill(s):
    s.add(D(2025, 1, 5), Decimal("120.50"), "Food")
    s.add(D(2025, 1, 2), Decimal("40"), "transport", "metro")
    s.add(D(2025, 2, 1), Decimal("300"), "rent")
    s.add(D(2025, 2, 3), Decimal("80"), "food")
    return s


def test_model_validation():
    with pytest.raises(ValueError):
        models.Expense(1, D(2025, 1, 1), Decimal("0"), "x")
    e = models.Expense(1, D(2025, 1, 1), Decimal("5"), "FOOD")
    assert e.category == "food" and e.note == ""


def test_store_ids_sort_and_persist(tmp_path):
    s = fill(storage.Store(tmp_path / "e.json"))
    ids = [e.id for e in s.all()]
    assert ids == [2, 1, 3, 4]
    again = storage.Store(tmp_path / "e.json")
    assert [e.amount for e in again.all()] == [Decimal("40"), Decimal("120.50"), Decimal("300"), Decimal("80")]
    assert again.get(3).category == "rent" and again.get(99) is None


def test_store_delete(store):
    fill(store)
    assert store.delete(1) is True and store.delete(1) is False
    assert store.add(D(2025, 3, 1), Decimal("1"), "x").id == 5


def test_missing_file_is_empty(tmp_path):
    assert storage.Store(tmp_path / "none.json").all() == []


def test_reports(store):
    ex = fill(store).all()
    assert reports.total(ex) == Decimal("540.50")
    assert reports.by_category(ex) == {"food": Decimal("200.50"), "rent": Decimal("300"), "transport": Decimal("40")}
    assert list(reports.by_category(ex)) == ["food", "rent", "transport"]
    assert reports.by_month(ex) == {"2025-01": Decimal("160.50"), "2025-02": Decimal("380")}
    assert reports.top_categories(ex, 2) == [("rent", Decimal("300")), ("food", Decimal("200.50"))]


def test_budgets(tmp_path, store):
    b = budgets.Budgets(tmp_path / "b.json")
    b.set("food", Decimal("100"))
    b.set("rent", Decimal("500"))
    assert budgets.Budgets(tmp_path / "b.json").limit("food") == Decimal("100")
    assert b.limit("fun") is None
    ex = fill(store).all()
    assert b.over_budget(ex, "2025-01") == {"food": Decimal("20.50")}
    assert b.over_budget(ex, "2025-02") == {}


def test_csv_roundtrip_and_bad_rows(tmp_path, store):
    fill(store)
    p = tmp_path / "out.csv"
    csvio.export_csv(store.all(), p)
    assert p.read_text(encoding="utf-8").splitlines()[0] == "id,date,amount,category,note"
    other = storage.Store(tmp_path / "o.json")
    assert csvio.import_csv(other, p) == 4
    bad = tmp_path / "bad.csv"
    bad.write_text("id,date,amount,category,note\n1,2025-13-01,5,x,\n2,2025-01-01,-3,x,\n3,2025-01-01,abc,x,\n"
                   "4,2025-01-09,7.25,Gift,ok\n", encoding="utf-8")
    assert csvio.import_csv(other, bad) == 1
    assert [e.category for e in other.all() if e.date == D(2025, 1, 9)] == ["gift"]


def cli(tmp, *args):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(HERE)}
    return subprocess.run([sys.executable, "-m", "expenses.cli", "--db", "e.json", "--budgets", "b.json", *args],
                          cwd=tmp, capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)


def test_cli_add_list(tmp_path):
    assert cli(tmp_path, "add", "2025-01-05", "12.5", "Food", "--note", "lunch").stdout.strip() == "added #1"
    cli(tmp_path, "add", "2025-02-01", "3", "bus")
    out = cli(tmp_path, "list").stdout.splitlines()
    assert out[0].split()[:4] == ["#1", "2025-01-05", "food", "12.50"] and "lunch" in out[0]
    assert len(cli(tmp_path, "list", "--month", "2025-02").stdout.strip().splitlines()) == 1


def test_cli_delete_missing(tmp_path):
    r = cli(tmp_path, "delete", "7")
    assert r.returncode == 1 and r.stderr.strip()


def test_cli_report_budget_check(tmp_path):
    cli(tmp_path, "add", "2025-01-05", "150", "food")
    cli(tmp_path, "add", "2025-01-06", "20", "bus")
    rep = cli(tmp_path, "report").stdout.splitlines()
    assert rep[0] == "Total: 170.00" and "food: 150.00" in rep
    cli(tmp_path, "budget", "food", "100")
    assert "OVER food by 50.00" in cli(tmp_path, "check", "2025-01").stdout
    assert "All within budget" in cli(tmp_path, "check", "2025-02").stdout


def test_cli_import_export(tmp_path):
    cli(tmp_path, "add", "2025-01-05", "150", "food")
    assert cli(tmp_path, "export", "x.csv").returncode == 0
    (tmp_path / "e.json").unlink()
    assert cli(tmp_path, "import", "x.csv").stdout.strip() == "imported 1"
