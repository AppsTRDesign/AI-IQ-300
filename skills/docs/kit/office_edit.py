"""Changes an existing Word or Excel file in place, keeping its content, styles and formulas: look inside, replace text, add text.
Usage: info <file.docx|xlsx>  |  replace <file.docx> "old" "new" [--all]  |  append <file.docx> <text.md> [--after "anchor text"]  |  rows <file.xlsx> <rows.csv> [--sheet Name]  |  cell <file.xlsx> <Sheet!B4> <value or =formula>

info: Word - each paragraph with its number, style and text, tables with their size; Excel - sheets, used range, headers, formulas.
replace: finds text that Word split over several runs too, keeps the first run's look; says how many were changed.
append: Markdown (# heading, ## heading, - bullet, 1. number, **bold**, blank line = new paragraph, | table |) in the document's own
styles, at the end or right after the paragraph holding --after. rows: CSV rows under the last row of the sheet, numbers as numbers,
the column formats and formulas of the row above copied down. A copy of the file is kept as <name>.bak.<ext> before each change.
"""
from __future__ import annotations

import csv
import re
import shutil
import sys
from pathlib import Path


def backup(p: Path) -> None:
    shutil.copy(p, p.with_name(f"{p.stem}.bak{p.suffix}"))


def docx_info(p: Path) -> None:
    import docx
    d = docx.Document(str(p))
    sec = d.sections[0]
    print(f"{p.name}: {len(d.paragraphs)} paragraphs, {len(d.tables)} tables, page {sec.page_width.cm:.1f} x {sec.page_height.cm:.1f} cm")
    for i, para in enumerate(d.paragraphs):
        if para.text.strip():
            print(f"[{i}] ({para.style.name}) {para.text[:140]}")
    for i, t in enumerate(d.tables):
        head = " | ".join(c.text.strip()[:20] for c in t.rows[0].cells) if t.rows else ""
        print(f"table {i}: {len(t.rows)} x {len(t.columns)} - {head}")


def _replace_in(par, old: str, new: str, every: bool) -> int:
    n = 0
    while old in par.text:
        runs = par.runs
        text = "".join(r.text for r in runs)
        at = text.find(old)
        if at < 0:
            break
        pos, first = 0, None
        for r in runs:  # the runs the match covers: the first gets the new text, the others lose their part
            a, b = pos, pos + len(r.text)
            pos = b
            if b <= at or a >= at + len(old):
                continue
            s, e = max(at, a) - a, min(at + len(old), b) - a
            if first is None:
                r.text = r.text[:s] + new + r.text[e:]
                first = r
            else:
                r.text = r.text[:s] + r.text[e:]
        n += 1
        if not every or first is None:
            break
    return n


def docx_replace(p: Path, old: str, new: str, every: bool) -> None:
    import docx
    d = docx.Document(str(p))
    pars = list(d.paragraphs) + [q for t in d.tables for row in t.rows for c in row.cells for q in c.paragraphs]
    for s in d.sections:
        pars += list(s.header.paragraphs) + list(s.footer.paragraphs)
    n = 0
    for par in pars:
        if old in par.text:
            n += _replace_in(par, old, new, every)
            if n and not every:
                break
    if not n:
        raise SystemExit(f"'{old}' is not in {p.name} (info shows its text)")
    backup(p)
    d.save(str(p))
    print(f"replaced {n} time(s) in {p.name}")


INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")


def _runs(par, text: str) -> None:
    for part in INLINE.split(text):
        if part.startswith("**") and part.endswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            par.add_run(part[1:-1]).italic = True
        elif part:
            par.add_run(part)


def docx_append(p: Path, md: str, after: str | None) -> None:
    import docx
    d = docx.Document(str(p))
    styles = {s.name for s in d.styles}
    anchor = None
    if after:
        anchor = next((q for q in d.paragraphs if after in q.text), None)
        if anchor is None:
            raise SystemExit(f"no paragraph holds '{after}'")
    made = []

    def style(name: str, fallback: str = "Normal") -> str:
        return name if name in styles else fallback
    blocks = re.split(r"\n\s*\n", md.strip())
    for b in blocks:
        lines = [x.rstrip() for x in b.splitlines() if x.strip()]
        if all(x.strip().startswith("|") for x in lines) and len(lines) >= 2:
            rows = [[c.strip() for c in x.strip().strip("|").split("|")] for x in lines if not re.fullmatch(r"\|?[\s:|-]+\|?", x.strip())]
            t = d.add_table(rows=len(rows), cols=max(len(r) for r in rows))
            t.style = style("Table Grid", None) if "Table Grid" in styles else None
            for i, r in enumerate(rows):
                for j, v in enumerate(r):
                    t.cell(i, j).text = v
                    if i == 0:
                        for run in t.cell(i, j).paragraphs[0].runs:
                            run.bold = True
            made.append(t._tbl)
            continue
        for x in lines:
            if m := re.match(r"(#{1,3})\s+(.*)", x):
                par = d.add_paragraph(style=style(f"Heading {len(m[1])}"))
                _runs(par, m[2])
            elif m := re.match(r"\s*[-*•]\s+(.*)", x):
                par = d.add_paragraph(style=style("List Bullet"))
                _runs(par, m[1])
            elif m := re.match(r"\s*\d+[.)]\s+(.*)", x):
                par = d.add_paragraph(style=style("List Number"))
                _runs(par, m[1])
            else:
                par = d.add_paragraph(style=style("Normal"))
                _runs(par, x)
            made.append(par._p)
    if anchor is not None:  # move what was added from the end to right after the anchor, in order
        at = anchor._p
        for el in made:
            at.addnext(el)
            at = el
    else:
        body = d.element.body
        sect = body.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")
        if sect is not None:
            for el in made:
                body.remove(el)
                sect.addprevious(el)
    backup(p)
    d.save(str(p))
    print(f"added {len(made)} block(s) to {p.name}" + (f" after '{after}'" if after else " at the end"))


def xlsx_info(p: Path) -> None:
    import openpyxl
    wb = openpyxl.load_workbook(str(p))
    for ws in wb.worksheets:
        print(f"sheet '{ws.title}': {ws.dimensions}, {ws.max_row} rows x {ws.max_column} columns")
        head = [c.value for c in ws[1]] if ws.max_row else []
        print("  headers:", head)
        f = [(c.coordinate, c.value) for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")]
        if f:
            print(f"  formulas ({len(f)}):", "; ".join(f"{k} {v}" for k, v in f[:12]))


def _num(v: str):
    s = v.strip()
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    t = s.replace(".", "").replace(",", ".") if re.fullmatch(r"-?\d{1,3}(\.\d{3})*(,\d+)?", s) else s.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return v


def xlsx_rows(p: Path, src: Path, sheet: str | None) -> None:
    import copy

    import openpyxl
    from openpyxl.formula.translate import Translator
    wb = openpyxl.load_workbook(str(p))
    ws = wb[sheet] if sheet else wb.active
    text = src.read_text(encoding="utf-8-sig")
    dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=",;\t")
    rows = [r for r in csv.reader(text.splitlines(), dialect) if r]
    if rows and [str(c.value or "").strip() for c in ws[1]][:len(rows[0])] == [x.strip() for x in rows[0]]:
        rows = rows[1:]  # the same headers: not a row
    last = ws.max_row
    tmpl = list(ws[last])
    for k, r in enumerate(rows, 1):
        n = last + k
        for j, cell in enumerate(tmpl, 1):
            new = ws.cell(row=n, column=j)
            if cell.has_style:
                new._style = copy.copy(cell._style)
            if j <= len(r) and r[j - 1] != "":
                new.value = _num(r[j - 1])
            elif isinstance(cell.value, str) and cell.value.startswith("="):
                new.value = Translator(cell.value, origin=cell.coordinate).translate_formula(new.coordinate)
    backup(p)
    wb.save(str(p))
    print(f"added {len(rows)} row(s) to '{ws.title}' of {p.name} (rows {last + 1}-{last + len(rows)})")


def xlsx_cell(p: Path, ref: str, value: str) -> None:
    import openpyxl
    wb = openpyxl.load_workbook(str(p))
    sheet, _, cell = ref.rpartition("!")
    ws = wb[sheet.strip("'")] if sheet else wb.active
    ws[cell] = value if value.startswith("=") else _num(value)
    backup(p)
    wb.save(str(p))
    print(f"{ws.title}!{cell} = {value}")


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    cmd, p = argv[0], Path(argv[1])
    if not p.is_file():
        raise SystemExit(f"no file {p}")
    ext = p.suffix.lower()

    def opt(k):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else None
    if cmd == "info":
        (docx_info if ext == ".docx" else xlsx_info)(p)
    elif cmd == "replace" and ext == ".docx" and len(argv) >= 4:
        docx_replace(p, argv[2], argv[3], "--all" in argv)
    elif cmd == "append" and ext == ".docx" and len(argv) >= 3:
        src = Path(argv[2])
        docx_append(p, src.read_text(encoding="utf-8") if src.is_file() else argv[2], opt("--after"))
    elif cmd == "rows" and ext in (".xlsx", ".xlsm") and len(argv) >= 3:
        xlsx_rows(p, Path(argv[2]), opt("--sheet"))
    elif cmd == "cell" and ext in (".xlsx", ".xlsm") and len(argv) >= 4:
        xlsx_cell(p, argv[2], argv[3])
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
