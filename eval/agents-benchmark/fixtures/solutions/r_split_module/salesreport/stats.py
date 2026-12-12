from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal


def summarize(rows):
    by_region = defaultdict(Decimal)
    by_product = defaultdict(int)
    days = set()
    for r in rows:
        by_region[r["region"]] += r["unit_price"] * r["qty"]
        by_product[r["product"]] += r["qty"]
        days.add(r["date"])
    total = sum(by_region.values(), Decimal(0))
    best = sorted(by_region.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if by_region else "-"
    avg = (total / len(days)).quantize(Decimal("0.01"), ROUND_HALF_UP) if days else Decimal("0.00")
    return {"rows": len(rows), "days": len(days), "total": total, "avg_per_day": avg, "best_region": best,
            "by_region": dict(by_region), "by_product": dict(by_product)}
