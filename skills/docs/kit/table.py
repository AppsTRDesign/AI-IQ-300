"""An Excel file that works, from CSV tables: number and date forms, a total row with real formulas, filters, frozen head, a chart, a summary by group.
Usage: <out.xlsx> <table.csv> [more.csv ...] [--total "Amount,Count"] [--group City --sum Amount] [--chart bar|line|pie] [--colour "#1f4e79"] [--money TL] [--lang tr]

One sheet per CSV. Formulas stay formulas ("=B2*C2" in a cell is kept, {r} stands for its row). Messy CSV: google/csv_tidy first. Changing a file that is there: docs/office_edit.
"""
from __future__ import annotations

import csv
import io
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parents[2] / "web-design" / "kit"))
import webkit as wk  # noqa: E402
from colours import ratio, rgb  # noqa: E402


def cell(s: str, row: int):
    s = s.strip()
    if s.startswith("="):
        return s.replace("{r}", str(row))
    if re.fullmatch(r"-?(0|[1-9]\d{0,14})(\.\d+)?", s):
        return float(s) if "." in s else int(s)
    if re.fullmatch(r"-?[1-9]\d{0,2}(\.\d{3})*,\d+", s):
        return float(s.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d{4}-\d\d-\d\d", s):
        try:
            return datetime.fromisoformat(s)
        except ValueError:
            pass
    return s


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2 or not plain[0].endswith(".xlsx"):
        print(__doc__)
        raise SystemExit(2)
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, LineChart, PieChart, Reference
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.table import Table, TableStyleInfo
    col = o.get("colour", "#1f4e79").lstrip("#").upper()
    ink = "FFFFFF" if ratio(rgb("#" + col), rgb("#ffffff")) >= 4.5 else "1A1A1A"
    word = {"tr": "Toplam", "de": "Summe", "fr": "Total", "pt": "Total", "ja": "合計", "zh": "合计", "ar": "المجموع"}.get(o.get("lang", ""), "Total")
    cur = {"TL": '#,##0.00 "₺"', "EUR": '#,##0.00 "€"', "USD": '"$"#,##0.00', "GBP": '"£"#,##0.00'}.get(o.get("money", "").upper(), "#,##0.00")
    wb, said = Workbook(), []
    wb.remove(wb.active)
    for k, f in enumerate(plain[1:]):
        text = Path(f).read_text(encoding="utf-8-sig")
        rows = list(csv.reader(io.StringIO(text), delimiter=max(";,\t", key=text.split("\n")[0].count)))
        rows = [r for r in rows if any(x.strip() for x in r)]
        if len(rows) < 2:
            raise SystemExit(f"{f}: no rows")
        n, heads = len(rows[0]), [h.strip() or f"Column {i + 1}" for i, h in enumerate(rows[0])]
        ws = wb.create_sheet(re.sub(r"[\[\]:*?/\\]", " ", Path(f).stem)[:31])
        ws.append(heads)
        for r, row in enumerate(rows[1:], 2):
            ws.append([cell(x, r) for x in (row + [""] * n)[:n]])
        last = len(rows)
        for c in range(1, n + 1):
            vals = [ws.cell(r, c).value for r in range(2, last + 1)]
            nums = [v for v in vals if isinstance(v, (int, float)) or (isinstance(v, str) and v.startswith("="))]
            isnum = len(nums) > len(vals) * .6
            year = isnum and all(isinstance(v, int) and 1900 <= v <= 2100 for v in nums)
            for r in range(2, last + 1):
                x = ws.cell(r, c)
                if isinstance(x.value, datetime):
                    x.number_format = "dd.mm.yyyy" if o.get("lang") in ("tr", "de") else "yyyy-mm-dd"
                elif isnum and not year:
                    x.number_format = cur if o.get("money") and re.search(r"(?i)price|amount|total|cost|sum|tutar|fiyat|toplam|gelir|gider|ücret|preis|betrag|prix|montant|preço|valor", heads[c - 1]) else "#,##0.00" if any(isinstance(v, float) for v in nums) else "#,##0"
                x.alignment = Alignment(vertical="top", wrap_text=isinstance(x.value, str) and len(x.value) > 45)
            h = ws.cell(1, c)
            h.font, h.fill, h.alignment = Font(bold=True, color=ink), PatternFill("solid", fgColor=col), Alignment(horizontal="right" if isnum else "left", vertical="center")
            ws.column_dimensions[L(c)].width = min(48, max(10, len(heads[c - 1]) + 4, *(len(str(v)) + (4 if isnum else 2) for v in vals if v not in (None, "") and not str(v).startswith("="))))
        ws.row_dimensions[1].height = 22
        ws.freeze_panes = "A2"
        if len(set(heads)) == n:
            t = Table(displayName=f"T{k + 1}", ref=f"A1:{L(n)}{last}")
            t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
            ws.add_table(t)
        find = lambda name: next((i + 1 for i, h in enumerate(heads) if h.lower() == name.strip().lower()), 0)  # noqa: E731,B023
        if tot := [c for x in o.get("total", "").split(",") if x.strip() and (c := find(x))]:
            r = last + 2
            ws.cell(r, 1, word).font = Font(bold=True)
            for c in range(1, n + 1):
                ws.cell(r, c).border = Border(top=Side(style="medium", color=col))
            for c in tot:
                x = ws.cell(r, c, f"=SUBTOTAL(109,{L(c)}2:{L(c)}{last})")
                x.font, x.number_format = Font(bold=True), ws.cell(2, c).number_format
            said.append(f"{ws.title}: totals follow the filter")
        g, s = find(o.get("group", "")), find(o.get("sum", ""))
        src = ws
        if g and s:
            src = wb.create_sheet(f"{heads[g - 1]} {word}"[:31])
            src.append([heads[g - 1], heads[s - 1]])
            q = "'" + ws.title.replace("'", "''") + "'!"
            keys = list(dict.fromkeys(str(ws.cell(r, g).value or "") for r in range(2, last + 1)))
            for i, key in enumerate(keys, 2):
                src.cell(i, 1, key)
                src.cell(i, 2, f"=SUMIF({q}${L(g)}$2:${L(g)}${last},A{i},{q}${L(s)}$2:${L(s)}${last})").number_format = ws.cell(2, s).number_format
            for c in (1, 2):
                src.cell(1, c).font, src.cell(1, c).fill = Font(bold=True, color=ink), PatternFill("solid", fgColor=col)
                src.column_dimensions[L(c)].width = 24
            said.append(f"{src.title}: {len(keys)} groups, by formula")
        if o.get("chart") in ("bar", "line", "pie") and (not o.get("group") or src is not ws):
            vc = 2 if src is not ws else next((c for c in range(2, n + 1) if isinstance(ws.cell(2, c).value, (int, float))), 0)
            if vc:
                ch = {"bar": BarChart, "line": LineChart, "pie": PieChart}[o["chart"]]()
                end = src.max_row if src is not ws else last
                ch.add_data(Reference(src, min_col=vc, min_row=1, max_row=end), titles_from_data=True)
                ch.set_categories(Reference(src, min_col=1, min_row=2, max_row=end))
                ch.title, ch.height, ch.width = src.cell(1, vc).value, 9, 17
                if o["chart"] != "pie":
                    ch.legend = None
                    ch.series[0].graphicalProperties.solidFill = ch.series[0].graphicalProperties.line.solidFill = col
                    ch.x_axis.delete = ch.y_axis.delete = False
                src.add_chart(ch, f"{L((2 if src is not ws else n) + 2)}2")
        ws.page_setup.orientation, ws.page_setup.fitToHeight, ws.sheet_properties.pageSetUpPr.fitToPage = "landscape" if n > 6 else "portrait", 0, True
        ws.print_title_rows = "1:1"
        said.append(f"{ws.title}: {last - 1} rows, {n} columns")
    wb.save(plain[0])
    print(f"written: {plain[0]}\n- " + "\n- ".join(said))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
