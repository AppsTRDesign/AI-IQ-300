import sqlite3

con = sqlite3.connect("shop.db")
rows = con.execute("SELECT customer, SUM(amount) FROM orders WHERE status = 'paid' GROUP BY customer").fetchall()
con.close()
rows.sort(key=lambda r: (-round(r[1], 2), r[0]))
lines = [f"{c}: {t:.2f}" for c, t in rows] + [f"TOTAL: {sum(t for _, t in rows):.2f}"]
with open("report.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
