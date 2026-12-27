"""Office files as MCP programs see them (2026-12-20: a Word file was bare paragraphs, slides were lists of words, a table
of sixteen columns was squeezed into the card letter by letter).

Word and PowerPoint: the pages themselves. The app's own viewers (frontend/src/render.jsx, in frontend/dist) draw the file in
a hidden browser that reaches nothing outside, the result is printed to PDF and kept in memory; the cards then show its
pages like those of any PDF. Without a browser the readers in mcp_view.py give the text.
Excel and CSV: a real table as HTML, with row numbers, column widths, colours, merged cells and sheets to switch between.
"""
from __future__ import annotations

import base64
import html
import logging
import re
import threading
from collections import OrderedDict
from datetime import date, datetime, time, timedelta
from pathlib import Path

from .config import FRONTEND_DIST, ui_lang

log = logging.getLogger("aiiq.office")
PAGED = {".docx", ".pptx"}
MAX_BYTES, KEEP, KEEP_BYTES = 25_000_000, 24, 60_000_000
_pages: OrderedDict[tuple, bytes] = OrderedDict()  # (path, time, size) -> its pages as PDF; b"": cannot be drawn
_lock = threading.Lock()
TYPES = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".woff2": "font/woff2", ".svg": "image/svg+xml"}


def _key(p: Path) -> tuple:
    st = p.stat()
    return str(p), st.st_mtime_ns, st.st_size


def ready(p: Path) -> bytes:
    """The pages when they were drawn already."""
    try:
        return _pages.get(_key(p), b"") if p.suffix.lower() in PAGED else b""
    except OSError:
        return b""


def pages(p: Path) -> bytes:
    """A Word or PowerPoint file as PDF, b"" when it cannot be drawn. Blocking: called from worker threads only."""
    if p.suffix.lower() not in PAGED or p.stat().st_size > MAX_BYTES or not (FRONTEND_DIST / "render.html").is_file():
        return b""
    key = _key(p)
    with _lock:  # one at a time; a card and its page ask for the same file together
        if key not in _pages:
            try:
                _pages[key] = _draw(p)
            except Exception as e:  # noqa: BLE001 - no browser, a broken file: the text readers take over
                log.info("%s not drawn: %s", p.suffix, str(e)[:300])
                _pages[key] = b""
            while len(_pages) > 1 and (len(_pages) > KEEP or sum(map(len, _pages.values())) > KEEP_BYTES):
                _pages.popitem(last=False)
        _pages.move_to_end(key)
        return _pages[key]


def _draw(p: Path) -> bytes:
    from playwright.sync_api import sync_playwright
    base = FRONTEND_DIST.resolve()

    def serve(route) -> None:
        f = (base / route.request.url.split("/", 3)[-1].split("?")[0]).resolve()
        if route.request.url.startswith("http://aiiq.render/") and f.is_file() and base in f.parents:
            route.fulfill(body=f.read_bytes(), content_type=TYPES.get(f.suffix, "application/octet-stream"))
        else:
            route.abort()  # a document's links to the outside are never opened
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        try:
            pg = b.new_page(color_scheme="light")
            pg.set_default_timeout(20_000)
            pg.route("**/*", serve)
            pg.goto("http://aiiq.render/render.html")
            pg.wait_for_function("window.renderReady")
            if p.suffix.lower() == ".pptx":
                from .tools import slides_view
                size = pg.evaluate("d=>renderSlides(d)", slides_view.slides(p))
                return pg.pdf(width=size["width"], height=size["height"], print_background=True)
            d = pg.evaluate("d=>renderWord(d)", base64.b64encode(p.read_bytes()).decode())
            x = d["box"] or {}

            def px(v: str, other: int) -> str:
                m = re.match(r"([\d.]+)(px|pt|in|cm|mm)?", v or "")
                return f"{float(m[1]) * {'pt': 4 / 3, 'in': 96, 'cm': 37.8, 'mm': 3.78}.get(m[2], 1):.1f}px" if m else f"{other}px"
            edge = {k: px(x.get(k), 72) for k in ("top", "right", "bottom", "left")}
            edge.update({k: "56px" for k in ("top", "bottom") if float(edge[k][:-2]) < 56})
            line = (f'<div style="width:100%;padding:0 {edge["right"]} 0 {edge["left"]};font:9px sans-serif;color:#777;display:flex;'
                    'justify-content:space-between"><span>{}</span>{}</div>')
            foot = re.sub(r"[\s/|·–-]*\d+(?:\s*/\s*\d+)?\s*$", "", d["footer"])
            return pg.pdf(width=px(x.get("width"), 794), height=px(x.get("height"), 1123), print_background=True, margin=edge,
                          display_header_footer=bool(d["header"] or d["footer"]),
                          header_template=line.format(html.escape(d["header"]), ""),
                          footer_template=line.format(html.escape(foot), '<span class="pageNumber"></span>') if d["footer"] else "<span></span>")
        finally:
            b.close()


# ---------- one page as it is: lines and letters as curves, its words over them to select, copy and click ----------
SHEETS_MAX, LEAF_MAX, CHUNK = 200, 480_000, 61_500  # bytes; a piece (whole base64 groups: divisible by 3) is one answer to the card
_leaves: OrderedDict[tuple, tuple] = OrderedDict()


def open_pages(p: Path):
    """A PDF opened, or the pages of a Word or PowerPoint file; raises when there are none."""
    import pymupdf
    return pymupdf.open(p) if p.suffix.lower() == ".pdf" else pymupdf.open("pdf", pages(p))


def paged(p: Path) -> bool:
    return p.suffix.lower() == ".pdf" or bool(pages(p))


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def layer(pg) -> str:
    """The words of a page, invisible, each line where it is drawn and as wide as it is drawn."""
    import math
    out, w, h = [], pg.rect.width, pg.rect.height
    for b in pg.get_text("dict", flags=1 | 2)["blocks"]:
        for ln in b.get("lines", ()):
            dx, dy = ln["dir"]
            row = []
            for s in ln["spans"]:
                if not (t := s["text"]):
                    continue
                x, y = s["origin"]
                x0, y0, x1, y1 = s["bbox"]
                long = (x1 - x0) if abs(dx) >= abs(dy) else (y1 - y0)
                cell = f'lengthAdjust="spacingAndGlyphs" x="{_n(x)}" y="{_n(y)}" font-size="{_n(s["size"])}" textLength="{_n(max(long, .1))}"'
                if abs(dy) > .01 or dx < 0:
                    turn = f"rotate({_n(math.degrees(math.atan2(dy, dx)))} {_n(x)} {_n(y)})"
                    out.append(f'<text {cell} transform="{turn}">{html.escape(t)}</text>')
                else:
                    row.append(f"<tspan {cell}>{html.escape(t)}</tspan>")
            if row:
                out.append(f'<text>{"".join(row)}</text>')
    for k in pg.get_links():
        if re.match(r"(?:https?|mailto):", k.get("uri") or "", re.I):
            r = k["from"]
            out.append(f'<a href="{html.escape(k["uri"])}" target="_blank" rel="noopener noreferrer"><rect x="{_n(r.x0)}" y="{_n(r.y0)}" '
                       f'width="{_n(r.width)}" height="{_n(r.height)}"/></a>')
    return f'<svg class="tl" viewBox="0 0 {_n(w)} {_n(h)}">{"".join(out)}</svg>'


def leaf(p: Path, n: int) -> tuple[str, bytes]:
    """(type, bytes) of one page: an SVG, gzipped; a picture only when its photos make that far too big."""
    import gzip
    key = (*_key(p), n)
    if key in _leaves:
        return _leaves[key]
    with open_pages(p) as d:
        svg = d[n].get_svg_image(text_as_path=True)
    svg = re.sub(r' data-text="[^"]*"| xmlns:inkscape="[^"]*"| inkscape:[\w-]+="[^"]*"', "", svg)
    if "base64," not in svg:  # a photo's letters could look like a number
        svg = re.sub(r"\d*\.\d{4,}", lambda m: f"{float(m[0]):.3f}".rstrip("0").rstrip("."), svg)
    made = "image/svg+xml", gzip.compress(svg.encode(), 9)
    if len(made[1]) > LEAF_MAX:
        from .mcp_view import thumb
        if pic := thumb(p, 2200, LEAF_MAX, n, "WEBP"):
            made = "image/webp", base64.b64decode(pic.split(",", 1)[1])
    _leaves[key] = made
    while len(_leaves) > 24:
        _leaves.popitem(last=False)
    return made


def leaf_view(p: Path, n: int, piece: int) -> dict:
    """What the card gets of a page: the drawing in pieces, the words with the first one."""
    kind, data = leaf(p, n)
    out = {"leaf": base64.b64encode(data[piece * CHUNK:(piece + 1) * CHUNK]).decode()}
    if piece:
        return out
    with open_pages(p) as d:
        words, box, count = layer(d[n]), d[n].rect, min(len(d), SHEETS_MAX)
    return {**out, "kind": kind, "pieces": -(-len(data) // CHUNK), "layer": words if len(words) < 90_000 else "",
            "ratio": round(box.width / box.height, 4), "pages": count}


def leaves(p: Path, alt: str) -> tuple[str, bool]:
    """All pages for the file's own page in the browser; the drawings come as the reader scrolls (?page=)."""
    with open_pages(p) as d:
        n, out, size = len(d), [], 0
        for i in range(min(n, SHEETS_MAX)):
            words = layer(d[i]) if size < 3_000_000 else ""
            size += len(words)
            out.append(f'<div class="leaf" style="--r:{d[i].rect.width / d[i].rect.height:.4f}"><img loading="lazy" src="?page={i}" '
                       f'alt="{html.escape(alt)} {i + 1}">{words}</div>')
    return "".join(out), n > SHEETS_MAX


LEAF_CSS = """
.leaf{position:relative;width:100%;aspect-ratio:var(--r);background:#fff;border-radius:4px;box-shadow:0 2px 16px #0003;overflow:hidden}
.leaf>img{position:absolute;inset:0;width:100%;height:100%;max-width:none;max-height:none;border-radius:0;box-shadow:none;background:#fff;user-select:none;pointer-events:none}
.leaf>.tl{position:absolute;inset:0;width:100%;height:100%;user-select:text}.tl text,.tl tspan{fill:transparent;cursor:text;white-space:pre;font-family:system-ui,"Segoe UI",sans-serif}.tl text::selection,.tl tspan::selection{fill:transparent;background:#3b82f659}.tl rect{fill:transparent;cursor:pointer}.tl a:hover rect{fill:#3b82f61f}
"""


# ---------- tables ----------
MAX_ROWS, MAX_COLS, MAX_SHEETS = 400, 60, 12
THEME = ("FFFFFF", "000000", "E7E6E6", "44546A", "4472C4", "ED7D31", "A5A5A5", "FFC000", "5B9BD5", "70AD47")
URL = re.compile(r"https?://[^\s<>\"']+")
NUMBER = re.compile(r"[-+]?[$€£₺]?\s?\d{1,3}(?:[.,\s]?\d{3})*(?:[.,]\d+)?\s?[%$€£₺]?")


def _letter(i: int) -> str:
    return (_letter(i // 26 - 1) if i >= 26 else "") + chr(65 + i % 26)


def _rgb(c) -> str:
    """An openpyxl colour as RRGGBB, with Excel's own theme colours and their tints."""
    if c is None:
        return ""
    hexa = ""
    if c.type == "rgb" and isinstance(c.rgb, str):
        hexa = "" if c.rgb.startswith("00") and c.rgb != "00FFFFFF" and c.rgb[2:] == "000000" else c.rgb[-6:]
    elif c.type == "theme" and c.theme is not None and c.theme < len(THEME):
        hexa = THEME[c.theme]
    if hexa and c.tint:
        ch = [int(hexa[i:i + 2], 16) for i in (0, 2, 4)]
        ch = [v * (1 + c.tint) if c.tint < 0 else v + (255 - v) * c.tint for v in ch]
        hexa = "".join(f"{max(0, min(255, round(v))):02X}" for v in ch)
    return hexa


def _shown(v, fmt: str = "General") -> str:
    """A cell as Excel writes it: dates, percent, thousands, decimals, currency."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, datetime):
        return v.strftime("%d.%m.%Y" if v.time() == time() else "%d.%m.%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d.%m.%Y")
    if isinstance(v, (time, timedelta)):
        return str(v)
    if isinstance(v, (int, float)):
        f = re.sub(r'\[[^\]]*\]|_.|\*.', "", (fmt or "General").split(";")[0])
        if "General" in f or f == "@":
            return str(v) if isinstance(v, int) else f"{v:.10g}"
        dec = len(m[1]) if (m := re.search(r"\.([0#?]+)", f)) else 0
        n = v * 100 if "%" in f else v
        s = f"{n:,.{dec}f}" if "," in f else f"{n:.{dec}f}"
        if ui_lang() in ("tr", "de", "pt", "fr"):  # 1.234,5 as Excel writes it there
            s = s.translate({44: 46, 46: 44}) if ui_lang() != "fr" else s.replace(",", "\u202f").replace(".", ",")
        pre, post = re.match(r'^([^0#?.,%]*)', f)[1], re.search(r'([^0#?.,%]*)$', f)[1]
        tidy = lambda x: x.replace('"', "").replace("\\", "")  # noqa: E731
        return tidy(pre) + s + ("%" if "%" in f else "") + tidy(post)
    return str(v)


def _cell(text: str, style: str = "", span: str = "", num: bool = False) -> str:
    text = text if len(text) <= 900 else text[:900] + "…"
    out, at = [], 0
    for m in URL.finditer(text):
        u = m[0].rstrip(".,;)")
        out += [html.escape(text[at:m.start()]), f'<a href="{html.escape(u)}" target="_blank" rel="noopener noreferrer">{html.escape(u)}</a>']
        at = m.start() + len(u)
    out.append(html.escape(text[at:]))
    return f'<td{span}{' class="n"' if num else ""}{f' style="{style}"' if style else ""}>{"".join(out)}</td>'


def _width(texts: list[str]) -> int:
    """A column as wide as its words need: short ones stay narrow, long text gets room and wraps by words."""
    longest = max((len(x) for t in texts for x in t.split("\n")), default=0)
    word = max((min(len(x), 26) for t in texts for x in t.split()), default=0)
    return max(64, min(340, round(max(word, min(longest, 24 if longest <= 40 else 32 if longest <= 120 else 44)) * 7.4 + 26)))


def _grid(rows: list[list[str]], widths: list[int], letters: bool, limit: int) -> tuple[str, bool]:
    """rows: ready <td> cells per row. Cut at a whole row when it grows over limit."""
    out = [f'<div class="sheet plain"><table style="width:{sum(widths) + 46}px"><colgroup><col style="width:46px">'
           + "".join(f'<col style="width:{w}px">' for w in widths) + "</colgroup>"]
    size = len(out[0])
    if letters:
        out.append("<thead><tr><th></th>" + "".join(f"<th>{_letter(i)}</th>" for i in range(len(widths))) + "</tr></thead>")
    cut = False
    for i, r in enumerate(rows, 1):
        tr = f'<tr{' class="hd"' if i == 1 and not letters else ""}><th>{i}</th>{"".join(r)}</tr>'
        size += len(tr)
        if size > limit and i > 1:
            cut = True
            break
        out.append(tr)
    return "".join(out) + "</table></div>", cut


def csv_rows(p: Path, most: int = MAX_ROWS + 1) -> list[list[str]]:
    import csv
    from itertools import islice
    raw = p.read_bytes()[:3] if p.stat().st_size else b""
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    if enc == "utf-8-sig":
        try:
            with p.open(encoding=enc) as f:
                f.read(200_000)
        except UnicodeDecodeError:
            enc = "cp1254"  # Excel's own CSV on a Turkish Windows
    with p.open(encoding=enc, errors="replace", newline="") as f:
        first = f.readline()
        f.seek(0)
        sep = "\t" if p.suffix.lower() == ".tsv" else max(",;\t|", key=first.count)
        return list(islice(csv.reader(f, delimiter=sep), most))


def csv_table(p: Path, limit: int) -> tuple[str, bool]:
    rows = csv_rows(p)
    more, rows = len(rows) > MAX_ROWS, rows[:MAX_ROWS]
    wide = max((len(r) for r in rows), default=0)
    more, wide = more or wide > MAX_COLS, min(wide, MAX_COLS)
    if not wide:
        return "", False
    rows = [(r + [""] * wide)[:wide] for r in rows]
    num = [bool(v := [r[c].strip() for r in rows[1:] if r[c].strip()]) and all(NUMBER.fullmatch(x) for x in v) for c in range(wide)]
    cells = [[_cell(x, num=num[c]) for c, x in enumerate(r)] for r in rows]
    look, cut = _grid(cells, [_width([r[c][:900] for r in rows[:120]]) for c in range(wide)], False, limit)
    return f'<div class="book">{look}</div>', more or cut


def xlsx_sheets(p: Path):
    import openpyxl
    return openpyxl.load_workbook(p, data_only=True, read_only=p.stat().st_size > 3_000_000)


def xlsx_table(p: Path, limit: int) -> tuple[str, bool]:
    from itertools import islice
    wb = xlsx_sheets(p)
    more, tabs, sheets = False, [], []
    try:
        shown = [s for s in wb.worksheets if getattr(s, "sheet_state", "visible") == "visible"] or wb.worksheets
        more = len(shown) > MAX_SHEETS
        shown = shown[:MAX_SHEETS]
        for ws in shown:
            grid = [list(r[:MAX_COLS + 1]) for r in islice(ws.iter_rows(), MAX_ROWS + 1)]
            more |= len(grid) > MAX_ROWS or any(len(r) > MAX_COLS and r[MAX_COLS].value is not None for r in grid)
            grid = [r[:MAX_COLS] for r in grid]
            grid = grid[:MAX_ROWS]
            while grid and all(c.value is None for c in grid[-1]):
                grid.pop()
            wide = max((i + 1 for r in grid for i, c in enumerate(r) if c.value is not None), default=0)
            spans, under = {}, set()
            for m in getattr(getattr(ws, "merged_cells", None), "ranges", []):
                spans[m.min_row, m.min_col] = (min(m.max_row, len(grid)) - m.min_row + 1, min(m.max_col, wide) - m.min_col + 1)
                under |= {(r, c) for r in range(m.min_row, m.max_row + 1) for c in range(m.min_col, m.max_col + 1)} - {(m.min_row, m.min_col)}
            body, texts = [], [[] for _ in range(wide)]
            for i, r in enumerate(grid, 1):
                row = []
                for j in range(1, wide + 1):
                    if (i, j) in under:
                        continue
                    c = r[j - 1] if j <= len(r) else None
                    v = c.value if c is not None else None
                    text, css = _shown(v, getattr(c, "number_format", "") or "General"), []
                    sp = spans.get((i, j))
                    if not sp:
                        texts[j - 1].append(text[:900])
                    if c is not None and getattr(c, "has_style", False):
                        fill = _rgb(c.fill.fgColor) if c.fill and c.fill.fill_type == "solid" else ""
                        ink = _rgb(c.font.color) if c.font and c.font.color is not None else ""
                        if fill and fill != "FFFFFF":
                            light = sum(int(fill[k:k + 2], 16) * w for k, w in ((0, .3), (2, .59), (4, .11))) > 150
                            css.append(f"background:#{fill};color:#{ink or ('1b1b1f' if light else 'ffffff')}")
                        elif ink and ink not in ("000000", "FFFFFF"):
                            css.append(f"color:#{ink}")
                        if c.font and c.font.b:
                            css.append("font-weight:600")
                        if c.font and c.font.i:
                            css.append("font-style:italic")
                        if c.alignment and c.alignment.horizontal in ("center", "right", "left"):
                            css.append(f"text-align:{c.alignment.horizontal}")
                    row.append(_cell(text, ";".join(css), f' rowspan="{sp[0]}" colspan="{sp[1]}"' if sp else "",
                                     isinstance(v, (int, float)) and not isinstance(v, bool)))
                body.append(row)
            widths = []
            for j in range(wide):
                dim = ws.column_dimensions.get(_letter(j)) if hasattr(ws, "column_dimensions") else None
                own = round(dim.width * 7.2 + 10) if dim is not None and dim.customWidth and dim.width else 0
                widths.append(max(48, min(420, own)) if own else _width(texts[j][:120]))
            look, cut = _grid(body, widths, True, limit // len(shown))
            more |= cut
            sheets.append(look)
            tabs.append(html.escape(ws.title))
    finally:
        wb.close()
    if len(sheets) == 1:
        return f'<div class="book">{sheets[0]}</div>', more
    pick = "".join(f'<input type="radio" name="sheet" id="sheet{i}"{" checked" if not i else ""}>' for i in range(len(sheets)))
    labels = "".join(f'<label for="sheet{i}">{t}</label>' for i, t in enumerate(tabs))
    return f'<div class="book">{pick}<div class="leaves">{"".join(sheets)}</div><div class="names">{labels}</div></div>', more


def first_cells(p: Path) -> list[list[str]]:
    """The corner of a table for its card in the chat."""
    from itertools import islice
    try:
        if p.suffix.lower() in (".csv", ".tsv"):
            rows = csv_rows(p, 6)
        elif p.suffix.lower() == ".xlsx" and p.stat().st_size < 8_000_000:
            wb = xlsx_sheets(p)
            try:
                rows = [[_shown(c.value, getattr(c, "number_format", "") or "General") for c in r[:8]] for r in islice(wb.worksheets[0].iter_rows(), 8)]
            finally:
                wb.close()
            rows = [r for r in rows if any(r)][:6]
        else:
            return []
        return [[x[:40] for x in r[:6]] for r in rows]
    except Exception:  # noqa: BLE001 - the card then shows its name only
        return []


def prepare(p: Path) -> None:
    """Draws the pages in the background, so that the card has them when it asks."""
    if p.suffix.lower() in PAGED and not ready(p):
        threading.Thread(target=_quiet, args=(p,), daemon=True, name="office-pages").start()


def _quiet(p: Path) -> None:
    try:
        pages(p)
    except OSError:
        pass


_nth = lambda what: ",".join(what.replace("#", str(i)) for i in range(1, MAX_SHEETS + 1))  # noqa: E731
TABLE_CSS = """
.book{width:100%;height:100%;min-width:0;min-height:0;display:flex;flex-direction:column;background:var(--card)}.book>input{position:absolute;opacity:0;pointer-events:none}
.book .sheet{width:100%;flex:1;min-height:0;overflow:auto;border:0;border-radius:0;background:var(--card);overscroll-behavior-x:contain}.leaves{min-height:0;display:flex;flex-direction:column;flex:1}
.book .sheet table{table-layout:fixed;border-collapse:separate;border-spacing:0;font-size:13px;line-height:1.45}
.book .sheet td{padding:6px 10px;border:0 solid var(--line);border-width:0 1px 1px 0;vertical-align:top;white-space:pre-wrap;overflow-wrap:break-word;unicode-bidi:plaintext;max-width:none}
.book .sheet td.n{text-align:end;font-variant-numeric:tabular-nums}.book .sheet td a{color:var(--acc);text-decoration:none;overflow-wrap:anywhere}.book .sheet td a:hover{text-decoration:underline}
.book .sheet th{position:sticky;inset-inline-start:0;z-index:1;padding:6px 4px;border:0 solid var(--line);border-width:0 1px 1px 0;background:var(--soft);color:var(--mut);font-size:11.5px;font-weight:500;text-align:center;vertical-align:top;font-variant-numeric:tabular-nums}
.book .sheet thead th{top:0;z-index:2}.book .sheet thead th:first-child{z-index:3}.book .sheet tr.hd td,.book .sheet tr.hd th{position:sticky;top:0;z-index:2;background:var(--soft);font-weight:600;vertical-align:bottom}.book .sheet tr.hd th{z-index:3}
.book .sheet tr:hover>td{background-image:linear-gradient(color-mix(in srgb,var(--fg) 4%,transparent),color-mix(in srgb,var(--fg) 4%,transparent))}
.book .leaves>.sheet{display:none}""" + _nth(".book>input:nth-of-type(#):checked~.leaves>.sheet:nth-child(#)") + """{display:block}
.names{display:flex;gap:2px;overflow-x:auto;padding:5px 8px;border-top:1px solid var(--line);background:var(--soft)}.names label{flex:none;padding:5px 13px;border-radius:7px;color:var(--mut);font-size:12.5px;font-weight:600;cursor:pointer}.names label:hover{color:var(--fg)}
""" + _nth(".book>input:nth-of-type(#):checked~.names>label:nth-child(#)") + "{background:var(--card);color:var(--good);box-shadow:0 1px 3px #0002}" + """
.book>input:focus-visible~.names{outline:2px solid var(--acc);outline-offset:-2px}
"""
