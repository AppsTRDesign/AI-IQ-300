"""Document Verification Engine: what a document really contains, read back from the file, compared with what was
asked - deterministic, the same for every provider and model, no AI call.

make_doc used to report only "generated docs/report.docx (37 KB)": evren wrote "over 150 words with Introduction,
Strengths and Conclusion" for a three-word .docx, later gave plain lines with no heading at all, and tried to check a
.docx with a web screenshot. Now every document is verified in four parts:

  parse_request(text)   the request as a structured spec: the title, required headings (in order or not), required
                        contents, forbidden phrases, sheet names, words (min / max / exact / range) and counts of
                        pages, slides, sheets, tables, rows and columns. A quoted phrase is a requirement only when its
                        clause says what it is ("sections ...", "mention ...", "do not use ...") - a quoted commit
                        message or an example is not a section.
  inspect(path, kind)   one reader per format: DOCX (python-docx: paragraphs, heading styles, tables, nested tables,
                        images), PPTX (python-pptx: slides, real titles, tables, charts, pictures, groups, empty slides,
                        shapes off the slide), XLSX (openpyxl: sheets, used ranges, tables, formulas and their cached
                        values, error values, charts), PDF (PyMuPDF: the reader's page count, text, headings by font
                        size, images; a PDF with no text layer is reported as such), HTML (a real parser; script /
                        style / template are not text).
  verify(...)           facts vs spec vs source content -> Result(status, findings, facts, checked, not_checked).
                        PASS: everything asked was checked and holds. PARTIAL: only warnings. FAILED: an error
                        finding. UNVERIFIED: something could not be checked (no text layer, formulas without values,
                        time / size limit) and nothing failed. Unverified is never reported as passing.
  limits                file size, unpacked archive size (zip bombs), cell count, page count, time.

The old helpers (words, headings_of, read_back, asked_names, check, summary) stay for callers and tests."""
from __future__ import annotations

import concurrent.futures
import html as _html
import re
import sys
import unicodedata
import zipfile
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path

LIMITS = {
    "file_bytes": 200 * 1024 * 1024,  # bigger files are not opened (UNVERIFIED)
    "unzipped_bytes": 600 * 1024 * 1024,  # an Office file unpacking to more is refused (zip bomb)
    "zip_ratio": 200,  # ... and so is one member compressed more than this with over 20 MB unpacked
    "cells": 2_000_000,  # XLSX cells read; past this the rest is not checked
    "pdf_pages_text": 400,  # PDF pages whose text is read
    "seconds": 60.0,  # one verification
}
STATUSES = ("PASS", "PARTIAL", "FAILED", "UNVERIFIED")
_TAG = re.compile(r"<[^>]+>")
_MD_HEAD = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t#]*$", re.M)
_HTML_HEAD = re.compile(r"<h([1-6])\b[^>]*>(.*?)</h\1>", re.S | re.I)
_WORD = re.compile(r"[^\W\d_][\w'’-]*", re.U)


# ---- small text helpers -------------------------------------------------------------------------------------------
def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*_`#:]+", " ", _html.unescape(_TAG.sub(" ", s or "")))).strip().lower()


def _fold(s: str) -> str:
    """Letters and digits only, lower case, accents kept apart (for content matching across formats)."""
    s = unicodedata.normalize("NFKC", _html.unescape(s or "")).lower().replace("ı", "i").replace("i̇", "i")
    return re.sub(r"[^\w]+", " ", s, flags=re.U).replace("_", " ").strip()


def words(text: str) -> int:
    return len(_WORD.findall(_html.unescape(_TAG.sub(" ", text or ""))))


_NUM_PREFIX = re.compile(
    r"^\s*(?:(?:chapter|section|part|bölüm|kısım|madde|ünite|unit|appendix|ek)\s+)?"
    r"(?:\d+(?:\.\d+)*|[ivxlcdm]{1,6}|[a-h])\s*[.):\-–]?\s+", re.I)


def heading_key(text: str) -> str:
    """A heading without its numbering ("3.", "IV.", "Chapter 1:"), in folded form: '1. Introduction' == 'introduction'."""
    t = _norm(text)
    for _ in range(2):
        t = _NUM_PREFIX.sub("", t, count=1)
    t = re.sub(r"^(?:chapter|section|bölüm)\s+\d+\s*[:.\-–]\s*", "", t)
    return _fold(t)


def heading_matches(wanted: str, heading: str) -> bool:
    """The heading IS the wanted section (numbering and case aside) - containing the name is not enough
    ("Introduction to Strengths" is not the section "Strengths")."""
    w = heading_key(wanted)
    return bool(w) and w == heading_key(heading)


# ---- the request as a structured spec -----------------------------------------------------------------------------
_Q = r"[\"“”«»„]"
_QUOTED = re.compile(_Q + r"([^\"“”«»„\n]{1,80})" + _Q)
_NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
             "ten": 10, "eleven": 11, "twelve": 12, "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6,
             "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}
_N = r"(\d{1,6}|" + "|".join(sorted(_NUMWORDS, key=len, reverse=True)) + r")"
_UNITS = {  # unit name -> words for it (checked longest first: "çalışma sayfası" before "sayfa")
    "sheets": r"(?:work)?sheets?|tabs?|çalışma\s+sayfa(?:sı|ları|lık)?",
    "slides": r"slides?|slayt(?:lık|lı)?",
    "pages": r"pages?|sayfa(?:lık|lı)?",
    "tables": r"tables?|tablo(?:lu)?",
    "rows": r"rows?|satır(?:lı)?",
    "columns": r"columns?|sütun(?:lu)?|kolon(?:lu)?",
}
_SECTION_WORDS = re.compile(r"\b(sections?|headings?|chapters?|parts?|bölüm\w*|başlık\w*|kısım\w*|kısımlar\w*)\b", re.I)
_CONTENT_WORDS = re.compile(r"\b(mention\w*|include\w*|contain\w*|cover\w*|name\w*|cite\w*|state\w*|explain\w*|"
                            r"içer\w*|geçsin|geçmeli|bahset\w*|belirt\w*|yer\s+alsın|yazsın)\b", re.I)
_FORBID_WORDS = re.compile(r"\b(do\s+not|don['’]t|never|without|must\s+not|no\s+mention|avoid\w*|exclude\w*|"
                           r"olmasın|geçmesin|kullanma\w*|yazma\w*|olmamalı|içermesin|hariç)\b", re.I)
_SHEET_WORDS = re.compile(r"\b(sheets?|worksheets?|tabs?|çalışma\s+sayfa\w*)\b", re.I)
_TITLE_BEFORE = re.compile(r"(?i)\b(?:titled?|title\s*:|başlığı|başlık\s*:|named|adı)\s*:?\s*$")
_TITLE_AFTER = re.compile(r"(?i)^\s*(?:başlıklı|adlı|isimli|titled)\b")
_ORDER = re.compile(r"\b(in\s+(?:this\s+)?order|in\s+order|sırasıyla|şu\s+sırayla|bu\s+sırayla|then)\b", re.I)


@dataclass
class Spec:
    title: str = ""
    headings: list[str] = field(default_factory=list)
    ordered: bool = False
    contents: list[str] = field(default_factory=list)
    forbidden: list[str] = field(default_factory=list)
    sheet_names: list[str] = field(default_factory=list)
    words: tuple = (None, None)  # (min, max); exact = (n, n)
    counts: dict = field(default_factory=dict)  # unit -> (min, max)
    ignored: list[str] = field(default_factory=list)  # quoted phrases with no stated role (not checked)


def _num(s: str) -> int:
    return int(s) if s.isdigit() else _NUMWORDS[s.lower()]


def _clauses(text: str) -> list[str]:
    return [c for c in re.split(r"(?<=[.!?;])\s+|\n+", text or "") if c.strip()]


def _range(text: str, unit: str) -> tuple | None:
    """(min, max) for a count of `unit` written in any of the usual ways, or None."""
    u = f"(?:{unit})"
    t = text
    pats = [
        (rf"\bbetween\s+{_N}\s+and\s+{_N}\s+{u}", "range"), (rf"\b{_N}\s*(?:-|–|to)\s*{_N}\s+{u}", "range"),
        (rf"\b{_N}\s+ile\s+{_N}\s+(?:arası\w*\s+)?{u}", "range"), (rf"\b{_N}\s+ile\s+{_N}\s+{u}\s+arası", "range"),
        (rf"\b(?:exactly|precisely|tam(?:\s+olarak)?)\s+{_N}\s+{u}", "exact"),
        (rf"\b(?:at\s+least|minimum(?:\s+of)?|min\.?|no\s+fewer\s+than|not\s+less\s+than|en\s+az)\s+{_N}\s+{u}", "min"),
        (rf"\b{_N}\s*\+\s*{u}|\b{_N}\s+{u}\s+(?:or\s+more|ve\s+üzeri|veya\s+daha\s+fazla)", "min"),
        (rf"\b(?:at\s+most|maximum(?:\s+of)?|max\.?|no\s+more\s+than|not\s+more\s+than|up\s+to|under|en\s+fazla|"
         rf"en\s+çok|en\s+fazla)\s+{_N}\s+{u}", "max"),
        (rf"\b{_N}\s*-?\s*{u}\b", "exact"),
    ]
    for pat, how in pats:
        m = re.search(pat, t, re.I)
        if not m:
            continue
        nums = [_num(g) for g in m.groups() if g]
        if how == "range":
            return (min(nums), max(nums))
        if how == "min":
            return (nums[0], None)
        if how == "max":
            return (None, nums[0])
        return (nums[0], nums[0])
    return None


def parse_request(text: str) -> Spec:
    """The request as a structured spec (see the module doc). Words: "N words" alone is approximate and not
    checked; "at least / at most / exactly / between" and ranges are."""
    s = Spec()
    text = text or ""
    for clause in _clauses(text):
        quoted = [(m.group(1).strip(), m.start(), m.end()) for m in _QUOTED.finditer(clause)]
        if not quoted:
            continue
        forbid = _FORBID_WORDS.search(clause)
        for name, a, b in quoted:
            if re.search(r"[/\\]|\.\w{2,5}$|[{}<>=]", name):
                continue  # a path, a file name or code
            if _TITLE_BEFORE.search(clause[:a]) or _TITLE_AFTER.search(clause[b:]):
                s.title = s.title or name
            elif forbid and forbid.start() < a:
                s.forbidden.append(name)
            elif _SHEET_WORDS.search(clause):
                s.sheet_names.append(name)
            elif _SECTION_WORDS.search(clause):
                s.headings.append(name)
                s.ordered = s.ordered or bool(_ORDER.search(clause))
            elif _CONTENT_WORDS.search(clause):
                s.contents.append(name)
            else:
                s.ignored.append(name)
    w = _range(text, r"words?|kelime(?:lik|li)?|sözcük")
    if w and not re.search(
            r"(?:between|ile|exactly|tam|at\s+least|en\s+az|at\s+most|en\s+fazla|en\s+çok|no\s+more|no\s+fewer|"
            r"minimum|maximum|up\s+to|under|not\s+less|not\s+more|\d\s*(?:-|–|to)\s*\d|\+|or\s+more)", text, re.I):
        w = None  # "a 500-word report": approximate, not a requirement
    s.words = w or (None, None)
    for unit, pat in _UNITS.items():
        if r := _range(text, pat):
            s.counts[unit] = r
    for lst in ("headings", "contents", "forbidden", "sheet_names", "ignored"):
        setattr(s, lst, list(dict.fromkeys(getattr(s, lst))))
    return s


# ---- facts read from the file -------------------------------------------------------------------------------------
@dataclass
class Heading:
    text: str
    level: int = 1


@dataclass
class Facts:
    kind: str = ""
    text: str = ""
    words: int = 0
    headings: list = field(default_factory=list)  # [Heading]
    title: str = ""
    paragraphs: int = 0
    tables: int = 0
    nested_tables: int = 0
    max_rows: int = 0
    max_columns: int = 0
    images: int = 0
    charts: int = 0
    groups: int = 0
    pages: int | None = None
    pages_source: str = ""  # reader (PDF) | file (app.xml of Word / LibreOffice) | word | libreoffice | estimate
    pages_fill: float = 0.0  # an estimate's own number: 1.2 = one page and a fifth
    pages_min: int | None = None  # pages the document has for certain (explicit page / section breaks + 1)
    slides: int | None = None
    sheets: list = field(default_factory=list)
    empty_slides: list = field(default_factory=list)
    off_slide: list = field(default_factory=list)
    formulas: int = 0
    uncached_formulas: int = 0
    error_cells: list = field(default_factory=list)
    bad_refs: list = field(default_factory=list)
    data_rows: int = 0
    sheet_rows: dict = field(default_factory=dict)  # sheet -> non-empty rows (XLSX)
    text_layer: bool = True
    headings_known: bool = True  # False: the format gives no reliable heading structure (checked as unverified)
    truncated: str = ""  # a limit stopped the reading part way
    fonts: list = field(default_factory=list)  # PDF: font names used on the first pages (subset prefix removed)
    alt_text: str = ""  # PDF: the text in drawing order (columns kept whole), for the content check only

    def units(self) -> str:
        if self.kind == "pptx":
            return f"{self.slides} slides"
        if self.kind == "xlsx":
            return "sheets: " + ", ".join(f"{s} ({self.sheet_rows.get(s, 0)} rows)" for s in self.sheets)
        if self.kind == "pdf":
            return f"{self.pages} page(s)"
        if self.kind == "html":
            return "1 page"
        return f"{self.paragraphs} paragraphs" + (f", {self.tables} table(s)" if self.tables else "")


class Unreadable(Exception):
    """The file cannot be read as its format (broken, wrong format, refused by a limit)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _guard_archive(path: Path) -> None:
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
    except zipfile.BadZipFile as e:
        raise Unreadable("FILE_UNREADABLE", f"not a valid {path.suffix} file (BadZipFile: {e})")
    total = sum(i.file_size for i in infos)
    if total > LIMITS["unzipped_bytes"]:
        raise Unreadable("ARCHIVE_TOO_LARGE", f"unpacks to {total // 1_000_000} MB (limit "
                                              f"{LIMITS['unzipped_bytes'] // 1_000_000} MB); not opened")
    for i in infos:
        if i.file_size > 20_000_000 and i.compress_size and i.file_size / i.compress_size > LIMITS["zip_ratio"]:
            raise Unreadable("ARCHIVE_TOO_LARGE", f"{i.filename} is compressed {i.file_size // i.compress_size}x; "
                                                  "not opened (zip bomb guard)")


def _docx(path: Path) -> Facts:
    import docx
    from docx.oxml.ns import qn
    f = Facts(kind="docx")
    d = docx.Document(str(path))
    texts = []
    from docx.table import Table as _Table
    from docx.text.paragraph import Paragraph as _Para

    def heading_of(p) -> None:
        t = p.text.strip()
        style = (p.style.name if p.style is not None else "") or ""
        m = re.match(r"(?i)(?:heading|başlık)\s*(\d)", style)
        if m:
            f.headings.append(Heading(t, int(m.group(1))))
        elif re.match(r"(?i)title|konu\s*başlığı", style):
            f.title = f.title or t
            f.headings.append(Heading(t, 0))

    def cell_headings(tbl) -> None:
        # A heading inside a table cell (the report layout puts the <h1> title in a cover cell): read in place, so
        # the title is found and stays first - it was missed in DOCX and the order check failed (night 2026-12-08).
        seen = set()  # a merged cell comes back once per grid column it spans
        for row in tbl.rows:
            for cell in row.cells:
                if cell._tc in seen:
                    continue
                seen.add(cell._tc)
                for el in cell._tc.iterchildren():
                    if el.tag == qn("w:p"):
                        cp = _Para(el, cell)
                        if cp.text.strip():
                            heading_of(cp)
                    elif el.tag == qn("w:tbl"):
                        cell_headings(_Table(el, cell))

    for el in d.element.body.iterchildren():  # document order: paragraphs and tables as they appear
        if el.tag == qn("w:tbl"):
            cell_headings(_Table(el, d))
            continue
        if el.tag != qn("w:p"):
            continue
        p = _Para(el, d)
        t = p.text.strip()
        if not t:
            continue
        texts.append(t)
        f.paragraphs += 1
        heading_of(p)

    def walk(tables, depth):
        for t in tables:
            if depth == 0:
                f.tables += 1
            else:
                f.nested_tables += 1
            f.max_rows = max(f.max_rows, len(t.rows))
            f.max_columns = max(f.max_columns, len(t.columns))
            seen_cells = set()  # a merged cell is returned once per grid column it spans: counted once
            for row in t.rows:
                for cell in row.cells:
                    if cell._tc in seen_cells:  # the element itself (kept alive here, so its identity holds)
                        continue
                    seen_cells.add(cell._tc)
                    if cell.text.strip():
                        texts.append(cell.text.strip())
                    walk(cell.tables, depth + 1)
    walk(d.tables, 0)
    body = d.element.body
    f.images = len(body.findall(".//" + qn("a:blip"))) + len(body.findall(".//{urn:schemas-microsoft-com:vml}imagedata"))
    f.charts = len([r for r in d.part.rels.values() if r.reltype.endswith("/chart")])
    f.title = f.title or (d.core_properties.title or "").strip()
    f.pages, f.pages_source, f.pages_min, *fill = docx_pages(path, d, words("\n".join(texts)))
    f.pages_fill = fill[0] if fill else 0.0
    f.text = "\n".join(texts)  # every paragraph: two sections may hold the same sentence
    f.words = words(f.text)
    return f


def _pptx(path: Path) -> Facts:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    f = Facts(kind="pptx")
    prs = Presentation(str(path))
    W, H = prs.slide_width or 0, prs.slide_height or 0
    texts = []
    f.slides = len(prs.slides)
    for n, slide in enumerate(prs.slides, 1):
        content, off = 0, False

        def visit(shapes, top=True):
            nonlocal content, off
            for sh in shapes:
                if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
                    f.groups += 1
                    visit(sh.shapes, False)
                    continue
                if top and W and H and None not in (sh.left, sh.top, sh.width, sh.height):
                    tol = int(W * 0.01)
                    if sh.left < -tol or sh.top < -tol or sh.left + sh.width > W + tol or sh.top + sh.height > H + tol:
                        off = True
                if getattr(sh, "has_table", False) and sh.has_table:
                    f.tables += 1
                    f.max_rows = max(f.max_rows, len(sh.table.rows))
                    f.max_columns = max(f.max_columns, len(sh.table.columns))
                    for row in sh.table.rows:
                        for c in row.cells:
                            if c.text.strip():
                                texts.append(c.text.strip())
                    content += 1
                elif getattr(sh, "has_chart", False) and sh.has_chart:
                    f.charts += 1
                    content += 1
                elif sh.shape_type == MSO_SHAPE_TYPE.PICTURE or getattr(sh, "image", None) is not None and \
                        sh.shape_type == MSO_SHAPE_TYPE.PLACEHOLDER and hasattr(sh, "image"):
                    f.images += 1
                    content += 1
                elif getattr(sh, "has_text_frame", False) and sh.has_text_frame and sh.text_frame.text.strip():
                    texts.append(sh.text_frame.text.strip())
                    content += 1
        visit(slide.shapes)
        title = slide.shapes.title
        if title is not None and title.has_text_frame and title.text_frame.text.strip():
            f.headings.append(Heading(title.text_frame.text.strip(), 1))
        if not content:
            f.empty_slides.append(n)
        if off:
            f.off_slide.append(n)
    f.title = (prs.core_properties.title or "").strip() or (f.headings[0].text if f.headings else "")
    f.paragraphs = len(texts)
    f.text = "\n".join(texts)
    f.words = words(f.text)
    return f


_XL_ERRORS = {"#DIV/0!", "#N/A", "#NAME?", "#NULL!", "#NUM!", "#REF!", "#VALUE!", "#SPILL!", "#CALC!", "#GETTING_DATA"}
_SHEET_REF = re.compile(r"(?:'([^']+)'|([A-Za-z_][\w.]*))!\$?[A-Z]{1,3}\$?\d+")


def docx_pages(path: Path, d, n_words: int) -> tuple:
    """(pages, source, certain minimum) of a .docx. In order: the page count Word / LibreOffice stored in
    docProps/app.xml (trusted only when the stored word count matches the text: python-docx's template always says
    1 page, 0 words), Word itself, LibreOffice, then an estimate from the page size, margins, fonts, text, tables,
    pictures and explicit breaks. An estimate is labelled so and never passes a page-count requirement."""
    import math
    from docx.oxml.ns import qn
    body = d.element.body
    breaks = len(body.findall(".//" + qn("w:br") + "[@" + qn("w:type") + "='page']"))
    breaks += len(body.findall(".//" + qn("w:pageBreakBefore")))
    breaks += max(0, len(body.findall(".//" + qn("w:sectPr"))) - 1)
    sure = breaks + 1
    try:
        with zipfile.ZipFile(path) as z:
            app = z.read("docProps/app.xml").decode("utf-8", "replace") if "docProps/app.xml" in z.namelist() else ""
        mp, mw = re.search(r"<Pages>(\d+)</Pages>", app), re.search(r"<Words>(\d+)</Words>", app)
        if mp and mw and n_words and abs(int(mw.group(1)) - n_words) <= max(5, n_words * 0.15):
            return int(mp.group(1)), "file", sure
    except (OSError, zipfile.BadZipFile):
        pass
    exact = _laid_out_pages(path)
    if exact:
        return exact[0], exact[1], sure
    sec = d.sections[-1] if d.sections else None
    emu = 12700  # EMU per point
    page_h = (sec.page_height or 10692130) / emu if sec else 842
    page_w = (sec.page_width or 7560310) / emu if sec else 595
    top = (sec.top_margin or 914400) / emu if sec else 72
    bottom = (sec.bottom_margin or 914400) / emu if sec else 72
    left = (sec.left_margin or 914400) / emu if sec else 72
    right = (sec.right_margin or 914400) / emu if sec else 72
    usable_h, usable_w = max(100.0, page_h - top - bottom), max(100.0, page_w - left - right)
    try:
        base = d.styles["Normal"].font.size.pt if d.styles["Normal"].font.size else 11.0
    except Exception:  # noqa: BLE001
        base = 11.0
    pages, y = 1, 0.0

    def add(h: float) -> None:
        nonlocal pages, y
        while h > 0:
            room = usable_h - y
            if h <= room:
                y += h
                return
            h -= room
            pages, y = pages + 1, 0.0

    for el in body.iterchildren():
        tag = el.tag.split("}")[-1]
        if tag == "p":
            text = "".join(x.text or "" for x in el.iter(qn("w:t")))
            sizes = [int(s.get(qn("w:val"))) / 2 for s in el.iter(qn("w:sz")) if s.get(qn("w:val"), "").isdigit()]
            style = el.find(qn("w:pPr") + "/" + qn("w:pStyle"))
            size = max(sizes) if sizes else (base * (1.6 if style is not None and
                                                      re.match(r"(?i)heading|title", style.get(qn("w:val"), "")) else 1))
            if el.find(qn("w:pPr") + "/" + qn("w:pageBreakBefore")) is not None:
                pages, y = pages + 1, 0.0
            cpl = max(10, int(usable_w / (size * 0.5)))
            lines = max(1, math.ceil(len(text) / cpl)) if text.strip() else 1
            add(lines * size * 1.2 + size * 0.6)
            for ext in el.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent"):
                try:
                    add(int(ext.get("cy", "0")) / emu)
                except ValueError:
                    pass
            for br in el.iter(qn("w:br")):
                if br.get(qn("w:type")) == "page":
                    pages, y = pages + 1, 0.0
        elif tag == "tbl":
            for tr in el.iter(qn("w:tr")):
                cells = [("".join(x.text or "" for x in tc.iter(qn("w:t")))) for tc in tr.iter(qn("w:tc"))] or [""]
                width = usable_w / max(1, len(cells))
                lines = max(max(1, math.ceil(len(c) / max(5, int(width / (base * 0.5))))) for c in cells)
                add(lines * base * 1.25 + base * 0.5)
        elif tag == "sectPr":
            continue
    return max(pages, sure), "estimate", sure, round(max(pages, sure) - 1 + y / usable_h, 1)


def _laid_out_pages(path: Path) -> tuple | None:
    """(pages, "libreoffice" | "word") from a real layout engine when one is installed; None otherwise."""
    import shutil
    import subprocess
    import tempfile
    soffice = shutil.which("soffice") or shutil.which("soffice.exe")
    for cand in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                 r"C:\Program Files (x86)\LibreOffice\program\soffice.exe", "/usr/bin/soffice",
                 "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if not soffice and Path(cand).is_file():
            soffice = cand
    if soffice:
        try:
            with tempfile.TemporaryDirectory() as out:
                subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", out, str(path)],
                               capture_output=True, timeout=min(90, LIMITS["seconds"]))
                pdf = Path(out) / (Path(path).stem + ".pdf")
                if pdf.is_file():
                    import pymupdf
                    with pymupdf.open(str(pdf)) as doc:
                        return doc.page_count, "libreoffice"
        except (OSError, subprocess.SubprocessError, RuntimeError):
            pass
    if sys.platform == "win32":
        try:
            import winreg
            winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "Word.Application").Close()
        except OSError:
            return None
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            try:
                doc = word.Documents.Open(str(Path(path).resolve()), ReadOnly=True, AddToRecentFiles=False)
                n = int(doc.ComputeStatistics(2))  # wdStatisticPages
                doc.Close(False)
                return n, "word"
            finally:
                word.Quit()
        except Exception:  # noqa: BLE001 - Word missing or refusing automation: no exact count
            return None
    return None


def _xlsx(path: Path) -> Facts:
    import openpyxl
    f = Facts(kind="xlsx", headings_known=False)
    wb = openpyxl.load_workbook(str(path), data_only=False)  # formulas
    vals = openpyxl.load_workbook(str(path), data_only=True, read_only=True)  # cached values
    names = [ws.title for ws in wb.worksheets]
    f.sheets = names
    texts, cells = [], 0
    for ws in wb.worksheets:
        f.charts += len(getattr(ws, "_charts", []))
        f.images += len(getattr(ws, "_images", []))
        f.tables += len(getattr(ws, "tables", {}) or {})
        cached = {}
        try:
            for row in vals[ws.title].iter_rows():
                for c in row:
                    if getattr(c, "value", None) is not None:
                        cached[(c.row, c.column)] = c.value
        except Exception:  # noqa: BLE001 - a sheet without cached values
            pass
        rows = 0
        first: list | None = None
        for row in ws.iter_rows():
            vals_row = [c.value for c in row]
            if any(v is not None for v in vals_row):
                rows += 1
                if first is None:
                    first = vals_row
            for c in row:
                cells += 1
                if cells > LIMITS["cells"]:
                    f.truncated = f"only the first {LIMITS['cells']} cells were read"
                    break
                v = c.value
                if v is None:
                    continue
                if isinstance(v, str) and v.startswith("="):
                    f.formulas += 1
                    if cached.get((c.row, c.column)) is None:
                        f.uncached_formulas += 1
                    for a, b in _SHEET_REF.findall(v):
                        ref = a or b
                        if ref not in names:
                            f.bad_refs.append(f"{ws.title}!{c.coordinate} -> {ref}")
                    if v.count("(") != v.count(")"):
                        f.bad_refs.append(f"{ws.title}!{c.coordinate}: unbalanced parentheses")
                    continue
                if c.data_type == "e" or (isinstance(v, str) and v.strip() in _XL_ERRORS):
                    f.error_cells.append(f"{ws.title}!{c.coordinate}")
                    continue
                cv = cached.get((c.row, c.column))
                if isinstance(cv, str) and cv.strip() in _XL_ERRORS:
                    f.error_cells.append(f"{ws.title}!{c.coordinate}")
                texts.append(str(v))
            if f.truncated:
                break
        header = bool(first) and all(isinstance(v, str) or v is None for v in first) and rows > 1
        f.data_rows = max(f.data_rows, rows - (1 if header else 0))
        f.sheet_rows[ws.title] = rows
        f.max_rows = max(f.max_rows, rows)
        f.max_columns = max(f.max_columns, ws.max_column if rows else 0)
        if f.truncated:
            break
    vals.close()
    f.text = "\n".join(texts)
    f.words = words(f.text)
    f.paragraphs = len(texts)
    return f


def _cell_grids(page) -> int:
    """Tables drawn as filled cell backgrounds (the document template: a dark header row, light body rows), counted
    without PyMuPDF's line finder. On macOS Chromium lays the same cells out at sub-point widths and find_tables
    found none of them (CI 2026-12-10, same PyMuPDF that found both on Windows and Linux). A grid is two or more rows
    of two or more side-by-side cells (gap under 2 pt) whose rows touch and share their left and right edges; cards
    laid out with margins between them are not touching cells and are not counted."""
    try:
        cells = [x["rect"] for x in page.get_drawings() if x.get("fill") is not None and x.get("type") == "f"
                 and len(x.get("items") or []) == 1 and x["items"][0][0] == "re"]
    except Exception:  # noqa: BLE001 - drawings that cannot be read: no grid counted
        return 0
    page_area = page.rect.width * page.rect.height
    cells = [r for r in cells if r.height >= 6 and r.width >= 6 and r.width * r.height < page_area * 0.5]
    rows: dict = {}
    for r in cells:
        rows.setdefault((round(r.y0), round(r.y1)), []).append(r)
    spans = []  # (y0, y1, x0, x1) of every row made of 2+ touching cells
    for (y0, y1), rs in rows.items():
        rs.sort(key=lambda r: r.x0)
        run = [rs[0]]
        for r in rs[1:]:
            if abs(r.x0 - run[-1].x1) < 2:
                run.append(r)
            else:
                if len(run) > 1:
                    spans.append((y0, y1, run[0].x0, run[-1].x1))
                run = [r]
        if len(run) > 1:
            spans.append((y0, y1, run[0].x0, run[-1].x1))
    spans.sort()
    # a grid needs two rows: count runs of 2+ touching rows with the same left and right edges
    grids, run_len, last = 0, 0, None
    for sp in spans:
        if last and abs(sp[2] - last[2]) < 2 and abs(sp[3] - last[3]) < 2 and 0 <= sp[0] - last[1] < 3:
            run_len += 1
            if run_len == 2:
                grids += 1
        else:
            run_len = 1
        last = sp
    return grids


def _pdf(path: Path) -> Facts:
    import pymupdf
    f = Facts(kind="pdf")
    try:
        doc = pymupdf.open(str(path))
    except Exception as e:  # noqa: BLE001
        raise Unreadable("FILE_UNREADABLE", f"not a readable PDF ({type(e).__name__}: {e})")
    with doc:
        if doc.needs_pass:
            raise Unreadable("FILE_ENCRYPTED", "the PDF is password protected; its text cannot be read")
        f.pages = doc.page_count
        f.title = (doc.metadata or {}).get("title", "") or ""
        texts, lines, alt = [], [], []
        for i, page in enumerate(doc):
            if i >= LIMITS["pdf_pages_text"]:
                f.truncated = f"text of the first {LIMITS['pdf_pages_text']} of {doc.page_count} pages read"
                break
            f.images += len(page.get_images(full=True))
            if i < 3:
                try:
                    f.fonts.extend(n for x in page.get_fonts() if (n := str(x[3]).split("+")[-1]) and n not in f.fonts)
                except Exception:  # noqa: BLE001 - fonts are a hint only
                    pass
            try:  # ruled tables found by the reader on the page (PyMuPDF find_tables)
                f.tables += max(len(page.find_tables().tables), _cell_grids(page))
            except Exception:  # noqa: BLE001 - a page the table finder cannot read: tables not counted
                f.truncated = f.truncated or "tables of some pages could not be read"
            # Reading order on the page (top to bottom), not drawing order: a cover title drawn by the page callback
            # comes last in the content stream and failed the "sections in order" check (night run 2026-12-08).
            # Top-to-bottom order interleaves the lines of a two-column list ("localhost-project - Herhangi bir
            # projeyi / Yandex) / localhost'ta ..."): the drawing order keeps each column whole for the content check.
            alt.append(page.get_text("text"))
            d = page.get_text("dict", sort=True)
            for b in d.get("blocks", []):
                for ln in b.get("lines", []):
                    spans = [s for s in ln.get("spans", []) if s.get("text", "").strip()]
                    if not spans:
                        continue
                    t = " ".join(s["text"].strip() for s in spans)
                    size = max(s.get("size", 0) for s in spans)
                    bold = all("bold" in (s.get("font", "").lower()) or (s.get("flags", 0) & 16) for s in spans)
                    lines.append((t, size, bold))
                    texts.append(t)
        f.text = "\n".join(texts)
        f.alt_text = "\n".join(alt)
        f.words = words(f.text)
        f.paragraphs = len(texts)
        f.text_layer = f.words > 0
        sizes = sorted(s for _, s, _ in lines)
        if sizes:
            body = sizes[len(sizes) // 2]
            heads: list[list] = []
            prev = -2
            for idx, (t, s, b) in enumerate(lines):
                if not ((s >= body * 1.2 or (b and s >= body * 1.05)) and len(t) <= 120):
                    continue
                # A heading wrapped over two lines is one heading: "Bilgisayar Donanım ve Yetenekler" + "Raporu" was
                # read as two (2026-12-09), which can make a required heading look missing.
                if heads and prev == idx - 1 and abs(heads[-1][1] - s) < 0.6 and len(heads[-1][0]) + len(t) <= 160:
                    heads[-1][0] += " " + t
                else:
                    heads.append([t, s])
                prev = idx
            f.headings = [Heading(t, 1 if s >= body * 1.6 else 2) for t, s in heads]
            f.headings_known = bool(heads) and max(sizes) > body * 1.15
        else:
            f.headings_known = False
    return f


class _HTML(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "head"}
    BLOCK = {"p", "li", "div", "section", "article", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr",
             "blockquote", "pre", "figcaption", "dd", "dt", "header", "footer", "main", "aside", "nav"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.head: list | None = None
        self.parts: list[str] = []
        self.heads: list[Heading] = []
        self.tables = self.nested = self.images = self.paras = 0
        self.depth = 0
        self.title = ""
        self.in_title = False
        self.rows: list[int] = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag in self.SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in self.BLOCK:
            self.parts.append("\n")
        if re.fullmatch(r"h[1-6]", tag):
            self.head = [int(tag[1]), ""]
        elif tag == "table":
            if self.depth:
                self.nested += 1
            else:
                self.tables += 1
            self.depth += 1
        elif tag == "img":
            self.images += 1
        elif tag == "p":
            self.paras += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if self.head and tag == f"h{self.head[0]}":
            if self.head[1].strip():
                self.heads.append(Heading(re.sub(r"\s+", " ", self.head[1]).strip(), self.head[0]))
            self.head = None
        elif tag == "table":
            self.depth = max(0, self.depth - 1)
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.skip:
            return
        self.parts.append(data)
        if self.head is not None:
            self.head[1] += data


def _html_facts(path: Path) -> Facts:
    p = _HTML()
    p.feed(path.read_text(encoding="utf-8", errors="replace"))
    p.close()
    f = Facts(kind="html")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in "".join(p.parts).split("\n")]
    f.text = "\n".join(ln for ln in lines if ln)
    f.words = words(f.text)
    f.headings = p.heads
    f.title = p.title.strip() or next((h.text for h in p.heads if h.level == 1), "")
    f.tables, f.nested_tables, f.images, f.paragraphs = p.tables, p.nested, p.images, p.paras or len(lines)
    return f


def inspect(path: Path, kind: str = "") -> Facts:
    """The facts of a document file (raises Unreadable when it cannot be read as its format)."""
    path = Path(path)
    kind = (kind or path.suffix.lstrip(".")).lower()
    kind = {"htm": "html", "doc": "docx", "ppt": "pptx", "xls": "xlsx", "xlsm": "xlsx"}.get(kind, kind)
    if not path.is_file():
        raise Unreadable("FILE_MISSING", f"{path.name} does not exist")
    size = path.stat().st_size
    if size == 0:
        raise Unreadable("FILE_EMPTY", f"{path.name} is empty (0 bytes)")
    if size > LIMITS["file_bytes"]:
        raise Unreadable("FILE_TOO_LARGE", f"{size // 1_000_000} MB is over the {LIMITS['file_bytes'] // 1_000_000} "
                                           "MB check limit; not opened")
    readers = {"docx": _docx, "pptx": _pptx, "xlsx": _xlsx, "pdf": _pdf, "html": _html_facts}
    if kind not in readers:
        raise Unreadable("FORMAT_UNSUPPORTED", f"no reader for .{kind}")
    if kind in ("docx", "pptx", "xlsx"):
        _guard_archive(path)
    try:
        return readers[kind](path)
    except Unreadable:
        raise
    except Exception as e:  # noqa: BLE001 - any reader error is a finding about the file
        raise Unreadable("FILE_UNREADABLE", f"{type(e).__name__}: {str(e)[:200]}")


# ---- the result (the shared shape of the Verification Engine) ----------------------------------------------------
from ..verification.core import Finding, Result as _BaseResult, status_of  # noqa: E402


class Result(_BaseResult):
    """A document's verification: the shared result, with the document's facts."""

    def summary(self) -> str:
        if self.facts is None:
            return self.status + (": " + self.findings[0].message if self.findings else "")
        fa = self.facts
        # The document title (level 0, a Title style or a cover cell) first: left out, a model read "headings: Giriş |
        # ..." and turned its <h1> title into an <h2> to make the title "appear" (night run 2026-12-08).
        heads = [h.text for h in fa.headings if h.level >= 0] if fa.headings_known else []
        shown = (", headings: " + " | ".join(h[:50] for h in heads[:10]) + (" ..." if len(heads) > 10 else "")) \
            if heads else ""
        extra = []
        if fa.tables:
            extra.append(f"{fa.tables} table(s)" + (f" (+{fa.nested_tables} nested)" if fa.nested_tables else ""))
        if fa.images:
            extra.append(f"{fa.images} image(s)")
        if fa.charts:
            extra.append(f"{fa.charts} chart(s)")
        if fa.kind == "xlsx" and fa.formulas:
            extra.append(f"{fa.formulas} formula(s)")
        if fa.kind == "docx" and fa.pages:
            extra.append(f"{'about ' if fa.pages_source == 'estimate' else ''}{fa.pages} page(s)")
        units = fa.units() if fa.kind != "docx" else f"{fa.paragraphs} paragraphs"
        return f"{units}, {fa.words} words{shown}" + (f"; {', '.join(extra)}" if extra else "")

    def to_dict(self) -> dict:
        fa = self.facts
        facts = {} if fa is None else {k: v for k, v in asdict(fa).items() if k != "text"}
        if fa is not None:
            facts["headings"] = [h.text for h in fa.headings]
        return {**super().to_dict(), "findings": [f.to_dict() for f in self.findings], "facts": facts}


def _status(findings: list, not_checked: list) -> str:
    return status_of(findings)


# ---- content integrity --------------------------------------------------------------------------------------------
_COMPONENT = re.compile(r"<(svg|math)\b.*?</\1>|<div\s+class=\"(?:kpis?|bars|chart)\b.*?</div>\s*</div>|"
                        r"```.*?```|\$\$.*?\$\$|\\\[.*?\\\]|!\[[^\]]*\]\([^)]*\)", re.S | re.I)


_MD_LINK = re.compile(r"(?<!!)\[([^\]\n]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")


def _md_links(text: str) -> str:
    """A Markdown link as the reader sees it in the file: its text ([label](url) -> label; [url](url) -> url once).
    Compared raw, `Giriş sayfası: [https://x/login](https://x/login)` held the address twice, the PDF once, and a
    correct document was reported as having lost a line - the model then rebuilt it as docx, html and pdf (2026-12-09)."""
    return _MD_LINK.sub(lambda m: m.group(1).strip() or m.group(2), text or "")


def content_blocks(content: str) -> list[str]:
    """The text blocks of the source a document was made from (paragraphs, list items, cells, headings), without
    parts that become pictures (formulas, SVG, KPI / bar components, images, code)."""
    text = _COMPONENT.sub("\n", content or "")
    text = _md_links(text)
    text = re.sub(r"(?i)<(script|style)\b.*?</\1>", "\n", text, flags=re.S)
    text = re.sub(r"(?i)</?(p|li|h[1-6]|tr|td|th|div|br|section|blockquote|ul|ol|table)\b[^>]*>", "\n", text)
    text = _TAG.sub(" ", text)
    out = []
    for ln in re.split(r"\n+|\|", _html.unescape(text)):
        ln = re.sub(r"^\s*(?:#{1,6}|[-*+]|\d+[.)])\s+", "", ln).strip()
        if words(ln) >= 6 and "$" not in ln:
            out.append(ln)
    return list(dict.fromkeys(out))


def _shingles(s: str, n: int = 4) -> set:
    w = _fold(s).split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))} if w else set()


def lost_blocks(content: str, text: str) -> tuple[list[str], int]:
    """(blocks of the source not found in the file's text, number of blocks compared). A block counts as present when
    most of its 4-word runs are in the file (line breaks, hyphenation and numbering aside)."""
    blocks = content_blocks(content)
    have = _shingles(text)
    lost = []
    for b in blocks:
        sh = _shingles(b)
        if sh and len(sh & have) / len(sh) < 0.6:
            lost.append(b)
    return lost, len(blocks)


def _say(lo, hi) -> str:
    """A count requirement in words: 'at least 150', 'at most 80', 'exactly 5', '200-300'."""
    if lo is not None and lo == hi:
        return f"exactly {lo}"
    if hi is None:
        return f"at least {lo}"
    if lo is None:
        return f"at most {hi}"
    return f"{lo}-{hi}"


# ---- verify -------------------------------------------------------------------------------------------------------
def _cmp(unit: str, want: tuple, have: int | None, kind: str, findings: list, checked: list, not_checked: list) -> None:
    lo, hi = want
    label = f"{lo}" if lo == hi else (f">= {lo}" if hi is None else f"<= {hi}" if lo is None else f"{lo}-{hi}")
    if have is None:
        not_checked.append(f"{unit} count ({label}) - a .{kind} file has no fixed {unit}")
        return
    checked.append(f"{unit} {label}")
    if (lo is not None and have < lo) or (hi is not None and have > hi):
        findings.append(Finding(f"COUNT_{unit.upper()}", "error", label if lo != hi else str(lo), str(have),
                                f"the request asks for {_say(lo, hi)} {unit}; the file has {have}"))


_MD_TABLE_RULE = re.compile(r"^\s*(?:\|\s*:?-{3,}:?\s*)+\|\s*$|^\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$", re.M)
# The browser's default serif: what a page shows when no stylesheet reached the renderer
_DEFAULT_SERIF = re.compile(r"^(times|timesnewroman|liberationserif|dejavuserif|nimbusroman|tinos)", re.I)


def source_tables(content: str) -> int:
    """Tables in the source: HTML <table> elements and Markdown pipe tables (their |---| rule lines)."""
    return len(re.findall(r"<table\b", content, re.I)) + len(_MD_TABLE_RULE.findall(content))


def _structure(content: str, kind: str, fa: Facts, findings: list, checked: list, not_checked: list) -> None:
    """The source's tables are all in the file, and a PDF made from the template shows the template's design."""
    want = source_tables(content)
    if want and kind in ("docx", "pptx"):
        # Word and PowerPoint keep tables as tables: the count is exact (KPI rows and charts may add more)
        if fa.tables < want:
            findings.append(Finding("TABLES_LOST", "error", f"{want} table(s) of the source", str(fa.tables),
                                    f"the source has {want} table(s), the file read back {fa.tables}; the file was "
                                    "made from the right text", repairable=False))
        else:
            checked.append(f"tables: {want} in the source, {fa.tables} in the file")
    elif want and kind == "pdf":
        # A PDF has no tables, only drawn lines: readers find ruled ones only, so a count would be a guess. The
        # tables' text is checked with the content above.
        not_checked.append(f"table count ({want} in the source; a PDF reader finds only ruled tables, "
                           f"{fa.tables} found) - their text was checked with the content")
    if kind == "pdf" and fa.fonts:
        from .docs_gen import _has_own_design
        own = bool(re.match(r"\s*(<!doctype|<html)", content, re.I)) and _has_own_design(content)
        if not own and all(_DEFAULT_SERIF.match(f) for f in fa.fonts):
            findings.append(Finding("TEMPLATE_NOT_APPLIED", "warning", "the template's design (fonts, cover, tables)",
                                    ", ".join(fa.fonts[:4]),
                                    "the PDF shows the browser's default serif font only: the template's design was not "
                                    "applied (KPI cards and tables are unstyled)", repairable=False))
        else:
            checked.append("design: template fonts in the PDF" if not own else "design: the page's own")


def _verify(path: Path, kind: str, content: str, request: str) -> Result:
    findings, checked, not_checked = [], [], []
    try:
        fa = inspect(path, kind)
    except Unreadable as e:
        unver = e.code in ("ARCHIVE_TOO_LARGE", "FILE_TOO_LARGE", "FILE_ENCRYPTED", "FORMAT_UNSUPPORTED")
        sev = "unverified" if unver and e.code != "ARCHIVE_TOO_LARGE" else "error"
        f = Finding(e.code, sev, f"a readable .{kind} file", "unreadable", f"the file could not be read back: {e}",
                    repairable=e.code not in ("FILE_TOO_LARGE", "FILE_ENCRYPTED", "FORMAT_UNSUPPORTED"))
        return Result(_status([f], []), kind, [f], None, [], [f"everything: {e}"])
    kind = fa.kind
    spec = parse_request(request)
    text_n = _fold(fa.text + "\n" + fa.title)

    if kind == "pdf" and not fa.text_layer:
        findings.append(Finding("PDF_NO_TEXT", "unverified", "a text layer", "none (scanned / image pages)",
                                f"the PDF has {fa.pages} page(s) but no extractable text: its words, headings and "
                                "contents could not be checked", repairable=True))
        not_checked.append("text, words, headings and contents (no text layer in the PDF)")
    if fa.truncated:
        findings.append(Finding("CHECK_TRUNCATED", "unverified", "the whole file", fa.truncated,
                                f"only part of the file was checked: {fa.truncated}", repairable=False))
        not_checked.append(fa.truncated)
    readable = fa.text_layer

    # 1: content integrity
    if content and readable and kind != "xlsx":
        # Y1: KPI cards, charts and SVG (and callouts in PowerPoint) are pictures in Word / PowerPoint: their text is
        # not expected as text in the file. What is still missing after that is the converter's fault, never the
        # source's - models rewrote correct callouts as <p> three times when told to "fix the source".
        try:
            from .docs_gen import rasterized_text
            pictured = rasterized_text(content, kind)
        except Exception:  # noqa: BLE001
            pictured = []
        lost, n = lost_blocks(content, fa.text + "\n" + fa.title + "\n" + "\n".join(pictured))
        if lost and fa.alt_text:  # found in the other reading order: a layout of columns, not a loss
            lost = [b for b in lost if lost_blocks(b, fa.alt_text)[0]]
        if n:
            checked.append(f"content: {n - len(lost)}/{n} source blocks found in the file")
        if lost:
            # A few lines read back differently (a link, a symbol, a hyphenated word) are a reading difference, not
            # a broken document: only a real loss fails it. One line of 23 made a correct PDF "FAILED", the task
            # "not finished", and the model rebuilt it in three formats (2026-12-09).
            big = len(lost) / max(1, n) >= 0.2
            findings.append(Finding("CONTENT_LOST", "error" if big else "warning", f"all {n} text blocks of the source",
                                    "; ".join(b[:90] for b in lost[:4]),
                                    f"{len(lost)} of {n} text blocks of the content were not found when the file was "
                                    f"read back (e.g. '{lost[0][:80]}'); the file was made from the right text",
                                    repairable=False))
        src_heads = headings_of(content)
        if src_heads and fa.headings_known:
            pictured_n = _fold(" ".join(pictured))
            spelled = original_headings(content)
            gone = [spelled.get(h, h) for h in src_heads if not any(heading_matches(h, x.text) for x in fa.headings)
                    and _fold(h) not in text_n and _fold(h) not in pictured_n]
            if gone:
                findings.append(Finding("HEADING_LOST", "error", ", ".join(gone[:6]), "not in the file",
                                        "headings of the content that are not in the file: " + ", ".join(gone[:6])))

    # 2 / 3: title, required headings and their order, contents, forbidden phrases
    if spec.title and readable:
        checked.append(f"title '{spec.title}'")
        if _fold(spec.title) not in text_n and not heading_matches(spec.title, fa.title):
            findings.append(Finding("TITLE_MISSING", "error", spec.title, fa.title or "(none)",
                                    f"the title '{spec.title}' is not in the file"))
    if spec.headings and readable and kind != "xlsx":
        if not fa.headings_known:
            missing = [h for h in spec.headings if _fold(h) not in text_n]
            for h in missing:
                findings.append(Finding("HEADING_MISSING", "error", h, "not in the text",
                                        f"the section '{h}' is not in the file"))
            not_checked.append("whether the sections are real headings (the format gives no heading structure)")
        else:
            checked.append("sections as headings: " + ", ".join(spec.headings))
            pos = []
            for h in spec.headings:
                at = next((i for i, x in enumerate(fa.headings) if heading_matches(h, x.text)), None)
                if at is None:
                    plain = _fold(h) in text_n
                    findings.append(Finding(
                        "HEADING_NOT_STYLED" if plain else "HEADING_MISSING", "error", h,
                        "in the text but not as a heading" if plain else "not a heading of the file",
                        (f"'{h}' is in the text but not as a heading - give each section a heading (<h2> / ##)"
                         if plain else f"the section '{h}' is not a heading of the file")))
                else:
                    pos.append(at)
            if spec.ordered and len(pos) == len(spec.headings) and pos != sorted(pos):
                order = [x.text for x in sorted((fa.headings[i] for i in pos), key=lambda h: fa.headings.index(h))]
                findings.append(Finding("HEADING_ORDER", "error", " > ".join(spec.headings), " > ".join(order),
                                        "the sections are not in the order the request gives: "
                                        + " > ".join(spec.headings)))
    for c in spec.contents:
        if readable:
            checked.append(f"mentions '{c}'")
            if _fold(c) not in text_n:
                findings.append(Finding("CONTENT_MISSING", "error", c, "absent",
                                        f"the request asks the document to mention '{c}'; it does not"))
    for c in spec.forbidden:
        if readable:
            checked.append(f"does not contain '{c}'")
            if re.search(rf"(?<!\w){re.escape(_fold(c))}(?!\w)", text_n):
                findings.append(Finding("FORBIDDEN_PRESENT", "error", f"no '{c}'", "present",
                                        f"the request says not to use '{c}', and the file contains it"))
    if spec.ignored:
        not_checked.append("quoted phrases with no stated role: " + ", ".join(spec.ignored[:6]))

    # 4: words and counts
    lo, hi = spec.words
    if (lo or hi) and kind != "xlsx":
        if readable:
            label = f"{lo}" if lo == hi else (f">= {lo}" if hi is None else f"<= {hi}" if lo is None else f"{lo}-{hi}")
            checked.append(f"words {label}")
            if lo is not None and fa.words < lo:
                findings.append(Finding("WORDS_TOO_FEW", "error", label, str(fa.words),
                                        f"the request asks for {_say(lo, hi)} words; the file has {fa.words}"))
            elif hi is not None and fa.words > hi:
                findings.append(Finding("WORDS_TOO_MANY", "error", label, str(fa.words),
                                        f"the request asks for {_say(lo, hi)} words; the file has {fa.words}"))
    if kind == "docx" and "pages" in spec.counts and fa.pages_source == "estimate":
        # No layout engine laid the pages out: only what is certain (explicit breaks) or far off fails
        lo, hi = spec.counts.pop("pages")
        label = _say(lo, hi)
        sure_out = (hi is not None and (fa.pages_min or 1) > hi) or (lo is not None and fa.pages * 1.6 + 1 < lo)
        if sure_out:
            findings.append(Finding("COUNT_PAGES", "error", str(lo) if lo == hi else label, f"about {fa.pages}",
                                    f"the request asks for {label} pages; the document has about {fa.pages} "
                                    f"(at least {fa.pages_min or 1} for certain)"))
        else:
            findings.append(Finding("PAGES_ESTIMATED", "unverified", label, f"about {fa.pages}",
                                    f"the page count ({label}) could not be checked exactly: no Word / LibreOffice "
                                    f"to lay the document out; estimated about {fa.pages} page(s)", repairable=False))
            not_checked.append(f"exact page count (estimated about {fa.pages})")
    have = {"pages": fa.pages if kind in ("pdf", "docx") else None, "slides": fa.slides if kind == "pptx" else None,
            "sheets": len(fa.sheets) if kind == "xlsx" else None, "tables": fa.tables,
            "rows": fa.data_rows if kind == "xlsx" else (fa.max_rows or None),
            "columns": fa.max_columns or None}
    for unit, want in spec.counts.items():
        if unit in ("slides",) and kind != "pptx" or unit == "sheets" and kind != "xlsx" or \
                unit == "pages" and kind not in ("pdf", "docx"):
            continue  # a count for another document of the same request
        _cmp(unit, want, have.get(unit), kind, findings, checked, not_checked)

    # 4b: structure kept (P0-6, 2026-12-09: a PDF without the template, its 19 tables read back as 5, passed)
    if content:
        _structure(content, kind, fa, findings, checked, not_checked)

    # 5-7: format checks
    if kind == "pptx":
        checked.append(f"{fa.slides} slides: empty slides, shapes off the slide")
        for n in fa.empty_slides:
            findings.append(Finding("SLIDE_EMPTY", "warning", "content on every slide", f"slide {n} is empty",
                                    f"slide {n} has no text, picture, table or chart"))
        for n in fa.off_slide:
            findings.append(Finding("SHAPE_OFF_SLIDE", "warning", "every shape inside the slide",
                                    f"slide {n}", f"a shape on slide {n} reaches past the slide's edge"))
    if kind == "xlsx":
        checked.append(f"sheets {', '.join(fa.sheets)}; {fa.formulas} formula(s); error values")
        for want in spec.sheet_names:
            if want not in fa.sheets and _fold(want) not in {_fold(s) for s in fa.sheets}:
                findings.append(Finding("SHEET_MISSING", "error", want, ", ".join(fa.sheets),
                                        f"the request names a sheet '{want}'; the workbook has {', '.join(fa.sheets)}"))
        if fa.error_cells:
            findings.append(Finding("XLSX_ERROR_VALUE", "error", "no error values", ", ".join(fa.error_cells[:8]),
                                    f"{len(fa.error_cells)} cell(s) hold an error value: {', '.join(fa.error_cells[:8])}"))
        for b in fa.bad_refs[:8]:
            findings.append(Finding("FORMULA_BAD_REF", "error", "formulas that refer to existing sheets", b,
                                    f"formula problem: {b}"))
        if fa.uncached_formulas:
            findings.append(Finding("FORMULA_UNCACHED", "unverified", "computed formula values",
                                    f"{fa.uncached_formulas} formula(s) without a value",
                                    f"{fa.uncached_formulas} formula(s) have no computed value in the file (they are "
                                    "computed when opened in Excel): their results were NOT verified", repairable=False))
            not_checked.append("formula results (no computed values stored)")
    if kind == "docx":
        checked.append(f"{fa.paragraphs} paragraphs, {fa.tables} table(s), {fa.images} image(s)")
        if "pages" in spec.counts:
            not_checked[:] = [n for n in not_checked if not n.startswith("pages")]
    return Result(_status(findings, not_checked), kind, findings, fa, checked, not_checked)


# Sorun 1-2 (2026-12-09): only what is measured on the file itself fails a document - it cannot be opened, or a
# workbook holds error values / formulas pointing at sheets that do not exist. Everything read out of the request
# by patterns (title, sections, order, words, counts, mentions) and everything a reader guesses back from the file
# (headings by font size, text blocks, table count, template fonts) is a note for the user's step detail, never a
# FAILED that sends the model to rebuild: those guesses differ by model, request and converter, and they looped.
MEASURED_ERRORS = {"XLSX_ERROR_VALUE", "FORMULA_BAD_REF"}


def _soften(res: Result) -> Result:
    if res.facts is None:  # the file could not be read back at all: that stays an error
        return res
    for f in res.findings:
        if f.code not in MEASURED_ERRORS and f.severity in ("error", "unverified"):
            f.severity = "warning"
    res.status = _status(res.findings, res.not_checked)
    return res


def verify(path, kind: str = "", content: str = "", request: str = "") -> Result:
    """Verify a document file against the request and the content it was made from (see the module doc). Never
    raises: a reader crash, a limit or a timeout is a finding."""
    path = Path(path)
    kind = (kind or path.suffix.lstrip(".")).lower()
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    fut = ex.submit(_verify, path, kind, content or "", request or "")
    try:
        return _soften(fut.result(timeout=LIMITS["seconds"]))
    except concurrent.futures.TimeoutError:
        # our checker was slow: the document is made; that is no reason to send the model anywhere
        f = Finding("CHECK_TIMEOUT", "warning", f"a check within {LIMITS['seconds']} s", "timed out",
                    f"the check of {path.name} did not finish within {LIMITS['seconds']} s", repairable=False)
        return Result("PARTIAL", kind, [f], None, [], ["everything (time limit)"])
    except Exception as e:  # noqa: BLE001
        f = Finding("CHECK_ERROR", "warning", "a completed check", type(e).__name__,
                    f"the check itself failed ({type(e).__name__}: {e})", repairable=False)
        return Result("PARTIAL", kind, [f], None, [], ["everything (check error)"])
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


# ---- the earlier helpers, kept for callers --------------------------------------------------------------------------
def headings_of(content: str) -> list[str]:
    """The headings of the content make_doc was given (Markdown # .. ###### and HTML h1-h6), in order."""
    text = re.sub(r"```.*?```", " ", content or "", flags=re.S)
    found = [(m.start(), m.group(1)) for m in _MD_HEAD.finditer(text)]
    found += [(m.start(), m.group(2)) for m in _HTML_HEAD.finditer(text)]
    return [h for h in dict.fromkeys(_norm(h) for _, h in sorted(found)) if h]


def original_headings(content: str) -> dict[str, str]:
    """Normalised heading -> its spelling in the source (Y2: findings quote the source's own capitals, so a model
    searching for the heading finds it)."""
    text = re.sub(r"```.*?```", " ", content or "", flags=re.S)
    out: dict[str, str] = {}
    found = [m.group(1) for m in _MD_HEAD.finditer(text)] + [m.group(2) for m in _HTML_HEAD.finditer(text)]
    for h in found:
        shown = re.sub(r"\s+", " ", _html.unescape(_TAG.sub(" ", h))).strip(" *_#`:")
        out.setdefault(_norm(h), shown)
    return out


def read_back(path: Path, kind: str) -> dict:
    """{"words", "headings", "units", "text"} of a file; {"error"} when it cannot be read."""
    try:
        fa = inspect(path, kind)
    except Unreadable as e:
        return {"error": str(e)}
    return {"words": fa.words, "headings": [_norm(h.text) for h in fa.headings if fa.headings_known],
            "units": fa.units(), "text": fa.text}


def asked_names(request: str, path: str) -> list[str]:
    """Names the request quotes (not file names, paths or code) - every role; see parse_request for the roles."""
    out = []
    for m in _QUOTED.finditer(request or ""):
        name = m.group(1).strip()
        if len(name) < 2 or re.search(r"[/\\]|\.\w{2,5}$|^\W+$|[{}<>=]", name) or name.lower() in (path or "").lower():
            continue
        out.append(name)
    return list(dict.fromkeys(out))


def check(content: str, back: dict, request: str, path: str, kind: str) -> list[str]:
    """The earlier dict-based check (kept for callers): what the file lacks, as lines."""
    if back.get("error"):
        return [f"the generated file could not be read back ({back['error']}) - it may be broken"]
    found = _fold(back.get("text", "") + " " + " ".join(back.get("headings") or []))
    problems = []
    lost = [h for h in headings_of(content) if _fold(h) not in found]
    if lost:
        problems.append("headings of the content that are not in the file: " + ", ".join(lost[:6]))
    spec = parse_request(request)
    names = [*([spec.title] if spec.title else []), *spec.headings, *spec.contents]
    missing = [n for n in names if _fold(n) not in found]
    if missing:
        problems.append("names the request asks for that are not in the file: " + ", ".join(missing[:6]))
    lo, _ = spec.words
    if kind != "xlsx" and lo and back.get("words", 0) < lo:
        problems.append(f"the request asks for at least {lo} words; the file has {back.get('words', 0)}")
    return problems


def summary(back: dict, kind: str) -> str:
    if back.get("error"):
        return f"could not be read back: {back['error']}"
    heads = back.get("headings") or []
    shown = (", headings: " + " | ".join(h[:50] for h in heads[:10]) + (" ..." if len(heads) > 10 else "")) if heads else ""
    return f"{back.get('units', '')}, {back.get('words', 0)} words{shown}"
