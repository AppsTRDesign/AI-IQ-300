import csv
import datetime
from decimal import Decimal, InvalidOperation


def export_csv(expenses, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "date", "amount", "category", "note"])
        for e in expenses:
            w.writerow([e.id, e.date.isoformat(), str(e.amount), e.category, e.note])


def import_csv(store, path):
    n = 0
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                date = datetime.date.fromisoformat(row["date"])
                amount = Decimal(row["amount"])
            except (ValueError, InvalidOperation, KeyError, TypeError):
                continue
            if not amount.is_finite() or amount <= 0:
                continue
            store.add(date, amount, row.get("category") or "other", row.get("note") or "")
            n += 1
    return n
