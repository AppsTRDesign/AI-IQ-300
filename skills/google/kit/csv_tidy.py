"""A messy table made ready for Sheets or a program: one date form, real numbers, no double rows, clean heads; and the exact body for the Sheets API.
Usage: <in.csv|in.xlsx> <out.csv> [--dates dmy|mdy] [--keep-doubles] [--sheet-body body.json] [--range Sheet1!A1]

Reads any separator and the usual encodings (UTF-8, Windows Turkish, Latin). Phone numbers, postcodes and ids with a leading 0 stay text. Says per column what it
was taken for and how many cells did not fit; changes the copy, never the source.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402


def rows_of(f: Path) -> list[list[str]]:
    if f.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        return [["" if c is None else c.strftime("%Y-%m-%d") if isinstance(c, datetime) else str(c) for c in r] for r in load_workbook(f, read_only=True, data_only=True).active.iter_rows(values_only=True)]
    raw = f.read_bytes()
    for enc in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else enc)
            break
        except UnicodeDecodeError:
            continue
    head = "\n".join(text.splitlines()[:5])
    return list(csv.reader(io.StringIO(text), delimiter=max(";,\t|", key=head.count)))


def day(s: str, order: str) -> str | None:
    if m := re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T](\d\d:\d\d)(:\d\d)?.*)?", s):
        y, mo, d = m[1], m[2], m[3]
    elif m := re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d\d)(?:[ T](\d\d:\d\d)(:\d\d)?.*)?", s):
        d, mo, y = (m[1], m[2], m[3]) if order == "dmy" else (m[2], m[1], m[3])
        y = y if len(y) == 4 else "20" + y
    else:
        return None
    try:
        return datetime(int(y), int(mo), int(d)).strftime("%Y-%m-%d") + (f" {m[4]}" if m[4] and m[4] != "00:00" else "")
    except ValueError:
        return None


def num(s: str) -> str | None:
    t = re.sub(r"^[₺$€£]\s*|\s*(₺|TL|TRY|USD|EUR|€|\$|£)$", "", s.strip())
    t = t.replace("\u00a0", "").replace(" ", "")
    pc, t = t.endswith("%") or t.startswith("%"), t.strip("%")
    if re.fullmatch(r"[+-]?0\d+", t) or not re.fullmatch(r"[+-]?\d[\d.,]*", t) or len(re.sub(r"\D", "", t)) > 15:
        return None
    if "," in t and "." in t:
        t = t.replace("." if t.rfind(",") > t.rfind(".") else ",", "")
    elif re.fullmatch(r"[+-]?[1-9]\d{0,2}([.,]\d{3})+", t):
        t = re.sub(r"[.,]", "", t)
    t = t.replace(",", ".")
    if t.count(".") > 1:
        return None
    return f"{float(t) / 100:.6g}" if pc else t.lstrip("+")


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    src, out = Path(plain[0]), Path(plain[1])
    if src.resolve() == out.resolve():
        raise SystemExit("write a copy, not over the source")
    rows = [[" ".join(c.split()) for c in r] for r in rows_of(src)]
    rows = [r for r in rows if any(r)]
    wide = Counter(len(r) for r in rows).most_common(1)[0][0]
    while rows and sum(map(bool, rows[0])) < max(2, wide // 2) and wide > 1:
        print("left out above the table: " + " ".join(rows.pop(0))[:80])
    if len(rows) < 2:
        raise SystemExit("no table found")
    n = max(map(len, rows))
    rows = [r + [""] * (n - len(r)) for r in rows]
    keep = [i for i in range(n) if any(r[i] for r in rows)]
    heads: list[str] = []
    for i in keep:
        h = rows[0][i] or f"column {i + 1}"
        heads.append(h if h not in heads else f"{h} ({sum(x.startswith(h) for x in heads) + 1})")
    body = [[r[i] for i in keep] for r in rows[1:]]
    say = []
    for c, h in enumerate(heads):
        cells = [r[c] for r in body if r[c]]
        first = [int(m[1]) for x in cells if (m := re.match(r"(\d{1,2})[-/.]\d{1,2}[-/.]\d", x))]
        second = [int(m[1]) for x in cells if (m := re.match(r"\d{1,2}[-/.](\d{1,2})[-/.]\d", x))]
        order = o.get("dates") or ("mdy" if max(second, default=0) > 12 >= max(first, default=0) else "dmy")
        for kind, f in (("date", lambda x: day(x, order)), ("number", num)):
            ok = sum(f(x) is not None for x in cells)
            if cells and ok >= 0.8 * len(cells):
                odd = [x for x in cells if f(x) is None]
                for r in body:
                    r[c] = f(r[c]) or r[c] if r[c] else ""
                unsure = kind == "date" and not o.get("dates") and first and max(first) <= 12 and max(second) <= 12
                say.append(f"{h}: {kind}" + (f", {len(odd)} did not fit: {', '.join(odd[:3])}" if odd else "") + (" (day first assumed; --dates mdy for the other)" if unsure else ""))
                break
        else:
            say.append(f"{h}: text" + (f", {len(body) - len(cells)} empty" if len(cells) < len(body) else ""))
    before = len(body)
    if "keep-doubles" not in o:
        body = [list(r) for r in dict.fromkeys(map(tuple, body))]
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([heads, *body])
    print(f"written: {out}: {len(body)} rows, {len(heads)} columns" + (f"; {before - len(body)} double rows left out" if before > len(body) else "") + "\n- " + "\n- ".join(say))
    if o.get("sheet-body"):
        conv = lambda x: (float(x) if "." in x else int(x)) if re.fullmatch(r"-?(0|[1-9]\d*)(\.\d+)?", x) else ("'" + x if re.match(r"[=+@]|0\d", x) else x)  # noqa: E731
        Path(o["sheet-body"]).write_text(json.dumps({"range": o.get("range", "Sheet1!A1"), "majorDimension": "ROWS", "values": [heads, *([conv(x) for x in r] for r in body)]}, ensure_ascii=False), encoding="utf-8")
        print(f"{o['sheet-body']}: body for PUT .../values/{o.get('range', 'Sheet1!A1')}?valueInputOption=USER_ENTERED")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
