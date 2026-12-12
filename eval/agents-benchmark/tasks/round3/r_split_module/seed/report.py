"""Monthly sales report. Usage: python report.py [csv]  (default data/sales.csv)"""
import csv
import sys
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

path = sys.argv[1] if len(sys.argv) > 1 else "data/sales.csv"
rows = []
with open(path, encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        qty = int(r["qty"])
        if qty <= 0:
            continue
        rows.append({"date": r["date"], "region": r["region"].strip(), "product": r["product"].strip(),
                     "qty": qty, "unit_price": Decimal(r["unit_price"])})

by_region = defaultdict(Decimal)
by_product = defaultdict(int)
days = set()
for r in rows:
    revenue = r["unit_price"] * r["qty"]
    by_region[r["region"]] += revenue
    by_product[r["product"]] += r["qty"]
    days.add(r["date"])
total = sum(by_region.values(), Decimal(0))
best_region = sorted(by_region.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if by_region else "-"
avg_per_day = (total / len(days)).quantize(Decimal("0.01"), ROUND_HALF_UP) if days else Decimal("0.00")

lines = ["SALES REPORT", "=" * 32, f"Rows used     : {len(rows)}", f"Days          : {len(days)}",
         f"Total revenue : {total.quantize(Decimal('0.01'))}", f"Average / day : {avg_per_day}",
         f"Best region   : {best_region}", "", "Revenue by region", "-" * 32]
for region in sorted(by_region):
    lines.append(f"{region:<12}{by_region[region].quantize(Decimal('0.01')):>20}")
lines += ["", "Units by product", "-" * 32]
for product, qty in sorted(by_product.items(), key=lambda kv: (-kv[1], kv[0])):
    lines.append(f"{product:<12}{qty:>20}")
print("\n".join(lines))
