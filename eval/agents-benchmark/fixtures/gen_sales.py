"""Deterministic sales CSV for l5_data_analysis (a few dirty rows on purpose).
    python gen_sales.py <out> <seed> <rows>"""
import csv
import io
import random
import sys


def make(seed: int, n: int) -> str:
    rnd = random.Random(seed)
    regions = ["Marmara", "Ege", "İç Anadolu", "Akdeniz", "Karadeniz"]
    products = {"Çay": 85.0, "Kahve": 140.0, "Bardak": 40.0, "Demlik": 450.0, "Lokum": 120.0, "Fincan": 65.0}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["order_id", "date", "region", "product", "qty", "unit_price"])
    rows = []
    for i in range(1, n + 1):
        month = rnd.randint(1, 12)
        day = rnd.randint(1, 28)
        p = rnd.choice(list(products))
        qty: str = str(rnd.randint(1, 12))
        r = rnd.random()
        if r < 0.02:
            qty = ""
        elif r < 0.035:
            qty = str(-rnd.randint(1, 3))
        elif r < 0.045:
            qty = "abc"
        price = products[p] * rnd.choice([1, 1, 1, 0.9])
        rows.append([f"S{i:05d}", f"2025-{month:02d}-{day:02d}", rnd.choice(regions), p, qty, f"{price:.2f}"])
        if rnd.random() < 0.02:
            rows.append(list(rows[-1]))  # duplicate order line
    for row in rows:
        w.writerow(row)
    return buf.getvalue()


if __name__ == "__main__":
    out, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(make(seed, n))
