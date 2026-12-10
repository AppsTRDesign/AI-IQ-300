import csv
import json
import sys
from collections import defaultdict
from pathlib import Path


def analyse(path):
    seen = set()
    total = 0.0
    orders = 0
    region = defaultdict(float)
    month = defaultdict(float)
    product = defaultdict(float)
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["order_id"] in seen:
                continue
            q = row["qty"].strip()
            if not q.isdigit() or int(q) <= 0:
                continue
            seen.add(row["order_id"])
            rev = int(q) * float(row["unit_price"])
            total += rev
            orders += 1
            region[row["region"]] += rev
            month[row["date"][:7]] += rev
            product[row["product"]] += rev
    top = sorted(product.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return {"orders": orders, "total_revenue": round(total, 2),
            "by_region": {k: round(v, 2) for k, v in sorted(region.items())},
            "best_month": max(sorted(month), key=lambda m: month[m]),
            "top_products": [[p, round(v, 2)] for p, v in top]}


def main(src="data/sales.csv", out="out"):
    res = analyse(src)
    o = Path(out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Sales summary", "", f"Orders: {res['orders']}", f"Total revenue: {res['total_revenue']:.2f}",
             f"Best month: {res['best_month']}", "", "| Region | Revenue |", "|---|---|"]
    lines += [f"| {k} | {v:.2f} |" for k, v in res["by_region"].items()]
    lines += ["", "Top products: " + ", ".join(f"{p} ({v:.2f})" for p, v in res["top_products"])]
    (o / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    months = defaultdict(float)
    seen = set()
    with open(src, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            q = row["qty"].strip()
            if row["order_id"] in seen or not q.isdigit() or int(q) <= 0:
                continue
            seen.add(row["order_id"])
            months[row["date"][:7]] += int(q) * float(row["unit_price"])
    ks = sorted(months)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(ks, [months[k] for k in ks])
    ax.set_title("Revenue by month")
    fig.autofmt_xdate()
    fig.savefig(o / "revenue_by_month.png", dpi=100)


if __name__ == "__main__":
    main(*sys.argv[1:3])
