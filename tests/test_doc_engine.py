"""Document Verification Engine (stabilization 2026-12-06, user spec of 15 points).

Every generated or given document is checked deterministically, for every provider: the request becomes a structured
spec (title, required headings in order, required contents, forbidden phrases, word / page / slide / sheet / table /
row / column counts), each format is read by its own inspector (python-docx, python-pptx, openpyxl, PyMuPDF, an HTML
parser), the source content is compared with what the file holds, and the result is a structured object
(PASS / PARTIAL / FAILED / UNVERIFIED, findings with code, severity, expected, actual, message, repairable).
make_doc builds into a temp file, verifies it and commits atomically; a failed build never replaces a good file.
Real files are generated and read back here - nothing is mocked except where a failure has to be forced."""
import asyncio
import zipfile

import pytest

from app.tools import doc_check as dc
from app.tools.registry import TOOLS, ToolContext

PARA = ("Python is a general purpose language with a clear syntax that many teams use for web services, data work, "
        "automation and teaching. ")
REQ = ('Write a short report on three strengths of the Python programming language. Title "Python Report"; sections '
       'in order "Introduction", "Strengths" and "Conclusion", at least 150 words in all. Save it as Word '
       '(docs/report.docx) and PDF (docs/report.pdf).')
FULL = (f"<h1>Python Report</h1><h2>Introduction</h2><p>{PARA * 3}</p><h2>Strengths</h2><p>{PARA * 3}</p>"
        f"<h2>Conclusion</h2><p>{PARA * 2}</p>")


def _ctx(tmp_path, goal=REQ):
    ctx = ToolContext("t", tmp_path, "full", asyncio.Event())
    ctx.goal = goal
    return ctx


def _make(ctx, args, body=""):
    return asyncio.run(TOOLS["make_doc"].fn(ctx, args, body))


def _gen(tmp_path, kind, content, name=None):
    from app.tools.docs_gen import generate
    target = tmp_path / (name or f"doc.{kind}")
    asyncio.run(generate(kind, content, target, base_dir=tmp_path))
    return target


def codes(res):
    return {f.code for f in res.findings}


# ---- 3 / 4: the request as a structured spec -----------------------------------------------------------------------
def test_the_request_becomes_a_structured_spec():
    s = dc.parse_request(REQ)
    assert s.title == "Python Report"
    assert s.headings == ["Introduction", "Strengths", "Conclusion"] and s.ordered
    assert s.words == (150, None)
    s = dc.parse_request('Write a memo. Mention "PEP 703" and "free threading". Do not mention "Java". '
                         'Commit it with the message "Initial version".')
    assert s.contents == ["PEP 703", "free threading"] and s.forbidden == ["Java"]
    assert s.headings == [] and "Initial version" not in s.contents  # not every quoted phrase is a requirement


@pytest.mark.parametrize("text,words", [
    ("between 200 and 300 words", (200, 300)), ("at most 120 words", (None, 120)), ("exactly 50 words", (50, 50)),
    ("300-500 words", (300, 500)), ("en az 150 kelime", (150, None)), ("en fazla 100 kelime", (None, 100)),
    ("200 ile 300 kelime arası", (200, 300)), ("no more than 80 words", (None, 80))])
def test_word_count_forms(text, words):
    assert dc.parse_request(f"Write a note, {text}.").words == words


def test_unit_counts():
    s = dc.parse_request("Make a deck of 5 slides with at least 2 tables. Also exactly three sheets, 4 sayfa, "
                         "at least 10 rows and 3 columns.")
    assert s.counts["slides"] == (5, 5) and s.counts["tables"] == (2, None) and s.counts["sheets"] == (3, 3)
    assert s.counts["pages"] == (4, 4) and s.counts["rows"] == (10, None) and s.counts["columns"] == (3, 3)


# ---- 2: headings without substring false positives ----------------------------------------------------------------
def test_headings_match_whole_numbered_and_in_order():
    assert dc.heading_matches("Strengths", "3. Strengths")
    assert dc.heading_matches("Introduction", "Chapter 1: Introduction")
    assert dc.heading_matches("Sonuç", "IV. SONUÇ")
    assert not dc.heading_matches("Strengths", "Introduction to Strengths")  # a substring is not the heading
    assert not dc.heading_matches("Python", "Python Report")


def test_a_heading_that_only_contains_the_name_is_not_the_section(tmp_path):
    content = (f"<h1>Python Report</h1><h2>Introduction</h2><p>{PARA * 3}</p><h2>Introduction to Strengths</h2>"
               f"<p>{PARA * 3}</p><h2>Conclusion</h2><p>{PARA * 2}</p>")
    res = dc.verify(_gen(tmp_path, "docx", content), "docx", content=content, request=REQ)
    # "strengths" is in the text (inside another heading), so the finding says it is not a heading of its own
    heads = {"HEADING_MISSING", "HEADING_NOT_STYLED"}
    # Sorun 1 (2026-12-09): a section read out of the request is a warning (PARTIAL), never a FAILED
    assert res.status == "PARTIAL" and codes(res) & heads
    f = next(f for f in res.findings if f.code in heads)
    assert f.expected == "Strengths" and f.repairable and f.severity == "warning"


def test_sections_out_of_order_are_reported(tmp_path):
    content = (f"<h1>Python Report</h1><h2>Conclusion</h2><p>{PARA * 3}</p><h2>Introduction</h2><p>{PARA * 3}</p>"
               f"<h2>Strengths</h2><p>{PARA * 2}</p>")
    res = dc.verify(_gen(tmp_path, "docx", content), "docx", content=content, request=REQ)
    assert "HEADING_ORDER" in codes(res)


# ---- 1: content integrity ------------------------------------------------------------------------------------------
def test_content_lost_between_source_and_file_is_found(tmp_path):
    path = _gen(tmp_path, "docx", FULL)
    extra = FULL + "<h2>Appendix</h2><p>The appendix lists every benchmark run with its exact command and result.</p>"
    res = dc.verify(path, "docx", content=extra, request="")
    # Sorun 2 (2026-12-09): a read-back difference is the converter's, not the model's: a warning
    assert "CONTENT_LOST" in codes(res) and res.status == "PARTIAL"
    assert "appendix" in next(f for f in res.findings if f.code == "CONTENT_LOST").actual.lower()
    assert dc.verify(path, "docx", content=FULL, request="").status == "PASS"


# ---- 5: DOCX components --------------------------------------------------------------------------------------------
def test_docx_tables_nested_tables_and_images(tmp_path):
    import docx
    from docx.shared import Inches
    from PIL import Image
    Image.new("RGB", (40, 30), "red").save(tmp_path / "p.png")
    d = docx.Document()
    d.add_heading("Report", 1)
    d.add_paragraph(PARA)
    t = d.add_table(rows=2, cols=3)
    t.cell(0, 0).add_table(rows=1, cols=2)
    d.add_picture(str(tmp_path / "p.png"), width=Inches(1))
    d.save(tmp_path / "x.docx")
    f = dc.inspect(tmp_path / "x.docx", "docx")
    assert f.tables == 1 and f.nested_tables == 1 and f.images == 1 and f.max_columns == 3
    assert [h.text for h in f.headings] == ["Report"]


# ---- 6: PPTX -------------------------------------------------------------------------------------------------------
def test_pptx_slides_counted_against_the_request(tmp_path):
    content = "\n\n".join(f"## Slide {i}\n\n{PARA}" for i in range(1, 4))
    path = _gen(tmp_path, "pptx", "# Deck\n\n" + content)
    res = dc.verify(path, "pptx", content="", request="Make a deck of 6 slides about Python.")
    f = next(f for f in res.findings if f.code == "COUNT_SLIDES")
    assert f.expected == "6" and f.actual == str(dc.inspect(path, "pptx").slides)


def test_pptx_empty_slides_off_slide_shapes_groups_tables_charts(tmp_path):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches
    prs = Presentation()
    s1 = prs.slides.add_slide(prs.slide_layouts[5])
    s1.shapes.title.text = "Results"
    s1.shapes.add_table(2, 2, Inches(1), Inches(2), Inches(4), Inches(1))
    data = CategoryChartData()
    data.categories = ["a", "b"]
    data.add_series("s", (1, 2))
    s1.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(5), Inches(2), Inches(3), Inches(2), data)
    grp = s1.shapes.add_group_shape()
    grp.shapes.add_textbox(Inches(1), Inches(4), Inches(2), Inches(1)).text_frame.text = "inside a group"
    prs.slides.add_slide(prs.slide_layouts[6])  # blank, nothing on it
    s3 = prs.slides.add_slide(prs.slide_layouts[6])
    s3.shapes.add_textbox(prs.slide_width - Inches(1), Inches(1), Inches(3), Inches(1)).text_frame.text = "cut off"
    prs.save(tmp_path / "x.pptx")
    f = dc.inspect(tmp_path / "x.pptx", "pptx")
    assert f.slides == 3 and f.tables == 1 and f.charts == 1 and f.groups == 1
    assert f.empty_slides == [2] and f.off_slide == [3] and "inside a group" in f.text
    res = dc.verify(tmp_path / "x.pptx", "pptx")
    assert {"SLIDE_EMPTY", "SHAPE_OFF_SLIDE"} <= codes(res) and res.status in ("PARTIAL", "FAILED")


# ---- 7: XLSX -------------------------------------------------------------------------------------------------------
def test_xlsx_sheets_formulas_errors_and_charts(tmp_path):
    import openpyxl
    from openpyxl.chart import BarChart, Reference
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sales"
    ws.append(["Month", "Amount"])
    for i in range(1, 5):
        ws.append([f"M{i}", i * 10])
    ws["C1"] = "=SUM(B2:B5)"  # no cached value: openpyxl never computes it
    ws["D1"] = "#DIV/0!"  # an error value in the sheet
    ws["E1"] = "=Costs!A1"  # a sheet that does not exist
    ch = BarChart()
    ch.add_data(Reference(ws, min_col=2, min_row=1, max_row=5), titles_from_data=True)
    ws.add_chart(ch, "G2")
    wb.save(tmp_path / "x.xlsx")
    f = dc.inspect(tmp_path / "x.xlsx", "xlsx")
    assert f.sheets == ["Sales"] and f.charts == 1 and f.formulas == 2 and f.uncached_formulas == 2
    assert f.error_cells == ["Sales!D1"]
    res = dc.verify(tmp_path / "x.xlsx", "xlsx", request='A workbook with sheets "Sales" and "Costs".')
    assert {"XLSX_ERROR_VALUE", "FORMULA_BAD_REF", "SHEET_MISSING", "FORMULA_UNCACHED"} <= codes(res)
    assert res.status == "FAILED"


def test_formulas_without_values_are_never_a_pass(tmp_path):
    import openpyxl
    wb = openpyxl.Workbook()
    wb.active.append(["a", 1])
    wb.active["B2"] = "=B1*2"
    wb.save(tmp_path / "y.xlsx")
    res = dc.verify(tmp_path / "y.xlsx", "xlsx")
    # Sorun 1-2 (2026-12-09): only measured workbook errors fail; an uncomputed formula is a warning, not a PASS
    assert res.status == "PARTIAL" and "FORMULA_UNCACHED" in codes(res)


# ---- 8: PDF --------------------------------------------------------------------------------------------------------
def test_pdf_page_count_comes_from_the_reader(tmp_path):
    path = _gen(tmp_path, "pdf", FULL)
    import pymupdf
    with pymupdf.open(path) as d:
        assert dc.inspect(path, "pdf").pages == d.page_count
    res = dc.verify(path, "pdf", content=FULL, request="A report of exactly 9 pages.")
    assert next(f for f in res.findings if f.code == "COUNT_PAGES").actual == str(dc.inspect(path, "pdf").pages)


def test_a_pdf_without_text_is_unverified_not_passed(tmp_path):
    import pymupdf
    d = pymupdf.open()
    d.new_page()
    d.save(tmp_path / "scan.pdf")
    d.close()
    res = dc.verify(tmp_path / "scan.pdf", "pdf", content=FULL, request=REQ)
    assert res.status == "PARTIAL" and "PDF_NO_TEXT" in codes(res)  # readable file: a warning (2026-12-09)
    assert "text" in " ".join(res.not_checked).lower()


# ---- 9: HTML -------------------------------------------------------------------------------------------------------
def test_html_is_parsed_and_scripts_are_not_text(tmp_path):
    page = ("<html><head><title>T</title><style>h2{color:red} .x{}</style></head><body><h1>Guide</h1>"
            "<script>var s = '<h2>Fake</h2> lots of words here to inflate the count';</script>"
            f"<h2>Setup</h2><p>{PARA}</p><table><tr><td><table><tr><td>in</td></tr></table></td></tr></table>"
            "<img src='a.png'></body></html>")
    (tmp_path / "p.html").write_text(page, encoding="utf-8")
    f = dc.inspect(tmp_path / "p.html", "html")
    assert [h.text for h in f.headings] == ["Guide", "Setup"]
    assert "Fake" not in f.text and "color" not in f.text and f.words == dc.words("Guide Setup " + PARA + " in")
    assert f.tables == 1 and f.nested_tables == 1 and f.images == 1


# ---- 10: the structured result ------------------------------------------------------------------------------------
def test_result_object_shape_and_statuses(tmp_path):
    path = _gen(tmp_path, "docx", FULL)
    ok = dc.verify(path, "docx", content=FULL, request=REQ)
    assert ok.status == "PASS" and ok.findings == []
    d = ok.to_dict()
    assert d["status"] == "PASS" and d["kind"] == "docx" and "words" in d["facts"] and isinstance(d["checked"], list)
    short = dc.verify(path, "docx", content=FULL, request=REQ.replace("150", "900"))
    f = next(f for f in short.findings if f.code == "WORDS_TOO_FEW")
    assert set(f.to_dict()) == {"code", "severity", "expected", "actual", "message", "repairable"}
    assert f.expected == ">= 900" and int(f.actual) < 900


def test_a_forbidden_phrase_and_a_missing_content_are_findings(tmp_path):
    path = _gen(tmp_path, "docx", FULL)
    res = dc.verify(path, "docx", content=FULL, request='Write about Python. Mention "PEP 703". Do not mention "teaching".')
    assert {"CONTENT_MISSING", "FORBIDDEN_PRESENT"} <= codes(res)


# ---- 14: broken and oversized files --------------------------------------------------------------------------------
def test_a_broken_file_fails_with_its_reason(tmp_path):
    (tmp_path / "b.docx").write_bytes(b"PK\x03\x04 not really a zip")
    res = dc.verify(tmp_path / "b.docx", "docx", content=FULL)
    assert res.status == "FAILED" and "FILE_UNREADABLE" in codes(res)


def test_an_archive_bomb_is_not_unpacked(tmp_path, monkeypatch):
    monkeypatch.setitem(dc.LIMITS, "unzipped_bytes", 1_000_000)
    with zipfile.ZipFile(tmp_path / "bomb.docx", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"0" * 5_000_000)
    res = dc.verify(tmp_path / "bomb.docx", "docx")
    assert "ARCHIVE_TOO_LARGE" in codes(res) and res.status in ("FAILED", "UNVERIFIED")


def test_a_check_that_takes_too_long_is_unverified(tmp_path, monkeypatch):
    path = _gen(tmp_path, "docx", FULL)
    monkeypatch.setitem(dc.LIMITS, "seconds", 0.05)
    slow = dc._verify
    # a really slow check: a fast runner (macOS CI) finished the real one inside a 0.1 ms limit before the wait began
    monkeypatch.setattr(dc, "_verify", lambda *a: (__import__("time").sleep(0.5), slow(*a))[1])
    res = dc.verify(path, "docx", content=FULL)
    # our checker was slow: the document is made, so this is a warning and never a reason to rebuild
    assert res.status == "PARTIAL" and "CHECK_TIMEOUT" in codes(res)


# ---- 11: make_doc temp -> verify -> atomic commit ------------------------------------------------------------------
def test_a_broken_build_never_replaces_a_good_file(tmp_path, monkeypatch):
    # Sorun 6 (2026-12-09): only a file that cannot be opened keeps the old one; a readable build is written
    good = _gen(tmp_path, "docx", FULL, "report.docx")
    before = good.read_bytes()
    from app.tools import docs_gen

    async def broken(kind, content, target, **k):  # the renderer "succeeds" but the file is not a docx
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"PK\x03\x04 not really a zip")
        return {"bytes": 22}
    monkeypatch.setattr(docs_gen, "generate", broken)
    res = _make(_ctx(tmp_path), {"path": "report.docx"}, FULL)
    assert not res.ok and good.read_bytes() == before
    assert "kept" in res.output and res.data["verification"]["status"] == "FAILED"
    assert not [p for p in tmp_path.rglob("*") if ".aiiq-build" in str(p)]  # no temp files left


def test_a_readable_build_that_misses_request_parts_is_written(tmp_path):
    good = _gen(tmp_path, "docx", FULL, "report.docx")
    before = good.read_bytes()
    bad = f"<h1>Python Report</h1><h2>Introduction</h2><p>{PARA * 9}</p>"  # Strengths and Conclusion missing
    res = _make(_ctx(tmp_path), {"path": "report.docx"}, bad)
    assert res.ok and good.read_bytes() != before and "kept" not in res.output
    assert res.data["verification"]["status"] == "PARTIAL"


def test_a_crash_during_generation_leaves_the_old_file_and_no_temp(tmp_path, monkeypatch):
    good = _gen(tmp_path, "docx", FULL, "report.docx")
    before = good.read_bytes()
    from app.tools import docs_gen

    async def crash(kind, content, target, **k):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"PK\x03\x04half")
        raise RuntimeError("renderer died")
    monkeypatch.setattr(docs_gen, "generate", crash)
    res = _make(_ctx(tmp_path), {"path": "report.docx"}, FULL)
    assert not res.ok and "renderer died" in res.output and good.read_bytes() == before
    assert not [p for p in tmp_path.rglob("*") if ".aiiq-build" in str(p)]


def test_a_new_file_that_misses_request_parts_is_written_and_marked(tmp_path):
    ctx = _ctx(tmp_path)
    res = _make(ctx, {"path": "docs/new.docx"}, f"<h1>Python Report</h1><h2>Introduction</h2><p>{PARA * 9}</p>")
    assert res.ok and (tmp_path / "docs" / "new.docx").is_file() and "NOT AS ASKED" not in res.output
    # the findings stay in the step's data (the user sees them); "problems" keeps its key and holds only errors
    assert res.data["verification"]["status"] == "PARTIAL" and res.data["problems"] == []
    assert ctx.doc_results["docs/new.docx"]["status"] == "PARTIAL"


# ---- 12: no per-file repair limit (Sorun 7, 2026-12-09) ------------------------------------------------------------
def test_the_same_build_is_written_each_time_without_a_repair_limit(tmp_path):
    ctx = _ctx(tmp_path)
    bad = f"<h1>Python Report</h1><h2>Introduction</h2><p>{PARA * 9}</p>"
    results = [_make(ctx, {"path": "docs/r.docx"}, bad) for _ in range(3)]
    # the general "same calls 3 times" brake of the tool loop stops a real loop; make_doc itself no longer refuses
    assert all(r.ok for r in results)
    assert not any("REPAIR_LIMIT" in r.output or "same findings" in r.output for r in results)


# ---- 13: ledger, working memory, truthful completion --------------------------------------------------------------
def test_the_ledger_keeps_each_document_verdict(tmp_path):
    import uuid
    from app.agents import ledger
    sid = uuid.uuid4().hex[:16]
    (tmp_path / "docs").mkdir(exist_ok=True)  # a document that is gone has no verdict any more (ledger, 2026-12-09)
    (tmp_path / "docs" / "r.docx").write_bytes(b"x")
    step = {"kind": "document", "title": "docs/r.docx", "status": "done", "detail": "",
            "data": {"tool": "make_doc", "path": "docs/r.docx", "output": "x",
                     "verification": {"status": "FAILED", "codes": ["HEADING_MISSING"]}}}
    ledger.record(sid, tmp_path, request="r", answer="a", status="ok", steps=[step], files=[], commands=[], todos=[])
    led = ledger.load(sid)
    assert led["documents"]["docs/r.docx"]["status"] == "FAILED"
    assert "docs/r.docx" in ledger.view(sid) and "FAILED" in ledger.view(sid)


def test_working_memory_shows_only_failed_documents(tmp_path):
    # plan 29 (2026-12-09): an UNVERIFIED / PARTIAL document is made; only a measured failure is an open finding
    import types
    from app.agents import workmem
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "r.docx").write_bytes(b"x")
    (tmp_path / "docs" / "f.xlsx").write_bytes(b"x")
    ctx = types.SimpleNamespace(doc_results={"docs/r.docx": {"status": "UNVERIFIED", "why": "formulas not computed"},
                                             "docs/f.xlsx": {"status": "FAILED", "why": "#REF! in B2"}},
                                files_changed=["docs/r.docx", "docs/f.xlsx"])
    run = types.SimpleNamespace(live_ctx=ctx, started=0, files_read={}, seen={})
    view = workmem.view(run, tmp_path, "s")
    assert "docs/f.xlsx FAILED" in view and "UNVERIFIED" not in view


# ---- file tools and documents --------------------------------------------------------------------------------------
def test_edit_file_never_turns_a_document_into_text(tmp_path):
    good = _gen(tmp_path, "docx", FULL, "report.docx")
    before = good.read_bytes()
    res = asyncio.run(TOOLS["edit_file"].fn(_ctx(tmp_path), {"path": "report.docx"}, "# New report\n\n" + PARA * 4))
    assert not res.ok and good.read_bytes() == before and "make_doc" in res.output


def test_write_file_into_a_document_points_to_make_doc(tmp_path):
    res = asyncio.run(TOOLS["write_file"].fn(_ctx(tmp_path), {"path": "r.docx"}, "# Report\n\n" + PARA))
    assert not res.ok and "make_doc" in res.output and not (tmp_path / "r.docx").exists()


def test_a_changed_source_makes_its_document_stale(tmp_path):
    ctx = _ctx(tmp_path)
    assert _make(ctx, {"path": "docs/report.docx"}, FULL).ok
    src = "docs/.doc-sources/report.docx.md"
    res = asyncio.run(TOOLS["edit_file"].fn(ctx, {"path": src},
                                            "<<<<<<< SEARCH\n<h2>Conclusion</h2>\n=======\n<h2>Summary</h2>\n>>>>>>> REPLACE"))
    assert res.ok and "docs/report.docx" in res.output and "make_doc" in res.output
    assert ctx.doc_results["docs/report.docx"]["status"] == "STALE"
