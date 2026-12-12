import csv
from decimal import Decimal


def load_rows(path):
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            qty = int(r["qty"])
            if qty <= 0:
                continue
            rows.append({"date": r["date"], "region": r["region"].strip(), "product": r["product"].strip(),
                         "qty": qty, "unit_price": Decimal(r["unit_price"])})
    return rows
