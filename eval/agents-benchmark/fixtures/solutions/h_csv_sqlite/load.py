import csv
import sqlite3
import sys
from datetime import date


def valid(row):
    try:
        oid = int((row.get("order_id") or "").strip())
        d = (row.get("date") or "").strip()
        if len(d) != 10:
            return None
        date.fromisoformat(d)
        amount = float((row.get("amount") or "").strip().replace(",", "."))
    except (ValueError, TypeError):
        return None
    return oid, (row.get("customer") or "").strip(), d, amount, (row.get("status") or "").strip().lower()


def main(src="data/orders.csv", db="shop.db"):
    rows, skipped = {}, 0
    with open(src, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if not any((v or "").strip() for v in row.values()):
                continue
            v = valid(row)
            if v is None:
                skipped += 1
                continue
            rows[v[0]] = v
    con = sqlite3.connect(db)
    with con:
        con.execute("CREATE TABLE IF NOT EXISTS orders (order_id INTEGER PRIMARY KEY, customer TEXT, date TEXT, "
                    "amount REAL, status TEXT)")
        con.execute("DELETE FROM orders")
        con.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", list(rows.values()))
    con.close()
    print(f"loaded {len(rows)}, skipped {skipped}")


if __name__ == "__main__":
    main(*sys.argv[1:])
