import csv
import json
from collections import defaultdict
from decimal import Decimal

total = Decimal("0")
by: dict[str, Decimal] = defaultdict(Decimal)
with open("data/expenses.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        amount = Decimal(row["amount"])
        total += amount
        by[row["category"]] += amount

print(f"Total: {total:.2f}")
with open("by_category.json", "w", encoding="utf-8") as f:
    json.dump({k: round(float(v), 2) for k, v in by.items()}, f, indent=2)
