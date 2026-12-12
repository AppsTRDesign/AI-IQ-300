import csv
from collections import defaultdict

import docx
import openpyxl

with open("data/expenses.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
dep, cat = defaultdict(float), defaultdict(float)
for r in rows:
    dep[r["department"]] += float(r["amount"])
    cat[r["category"]] += float(r["amount"])
deps = sorted(dep)
total = sum(dep.values())
best = max(cat.items(), key=lambda kv: kv[1])

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Data"
ws.append(["date", "department", "category", "amount"])
for r in rows:
    ws.append([r["date"], r["department"], r["category"], float(r["amount"])])
bd = wb.create_sheet("By department")
for d in deps:
    bd.append([d, round(dep[d], 2)])
bd.append(["Total", round(total, 2)])
wb.save("summary.xlsx")

doc = docx.Document()
doc.add_heading("Expense Report", level=1)
doc.add_paragraph(f"Grand total: {total:.2f}")
t = doc.add_table(rows=1, cols=2)
t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Department", "Total"
for d in deps:
    c = t.add_row().cells
    c[0].text, c[1].text = d, f"{dep[d]:.2f}"
doc.add_heading("Largest category", level=2)
doc.add_paragraph(f"{best[0]}: {best[1]:.2f}")
doc.save("report.docx")
