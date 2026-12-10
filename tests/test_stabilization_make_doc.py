"""Stabilization 2026-12-06: make_doc's tool layer rewritten. One input contract (the whole document as content, or
source=<file>; a path given as the content is that source; a scrap is refused with what to send), and every
generated file is read back - words, headings, pages / slides / sheets - and compared with the content and the
request. evren wrote "over 150 words with Introduction, Strengths and Conclusion" for a three-word .docx and tried to
check it with a web screenshot; the result now says what the file really holds."""
import asyncio

from app.tools import doc_check
from app.tools.registry import TOOLS, ToolContext

REQ = ('Write a short report on three strengths of the Python programming language. Title "Python Report"; sections '
       'in order "Introduction", "Strengths" and "Conclusion", at least 150 words in all. Save it as Word '
       '(docs/report.docx) and PDF (docs/report.pdf).')
PARA = ("Python is a general purpose language with a clear syntax that many teams use for web services, data work, "
        "automation and teaching. ")
FULL = (f"<h1>Python Report</h1><h2>Introduction</h2><p>{PARA * 3}</p><h2>Strengths</h2><p>{PARA * 3}</p>"
        f"<h2>Conclusion</h2><p>{PARA * 2}</p>")


def _ctx(tmp_path, goal=REQ):
    ctx = ToolContext("t", tmp_path, "full", asyncio.Event())
    ctx.goal = goal
    return ctx


def _make(ctx, args, body=""):
    return asyncio.run(TOOLS["make_doc"].fn(ctx, args, body))


def test_a_complete_document_is_read_back_with_its_real_contents(tmp_path):
    res = _make(_ctx(tmp_path), {"path": "docs/report.docx"}, FULL)
    assert res.ok, res.output
    # Sorun 3 (2026-12-09): the result is one short line; the read-back stays in the step's data, not in the output
    assert res.output.startswith("generated docs/report.docx (") and "NOT AS ASKED" not in res.output
    assert "Read back from the file" not in res.output and "Verification" not in res.output
    assert res.data["words"] >= 150 and res.data["verification"]["status"] == "PASS"


def test_two_report_outputs_share_a_source_but_keep_separate_proofs(tmp_path, monkeypatch):
    from app.agents import tooling
    from app.agents.runstate import Run

    monkeypatch.setattr(tooling, "_emit", lambda *args, **kwargs: None)
    ctx = _ctx(tmp_path)
    run = Run(id="r", session={"id": "s"})
    run.todos = [
        {"content": "PDF raporunu oluştur", "status": "in_progress"},
        {"content": "DOCX raporunu oluştur", "status": "pending"},
        {"content": "Raporları doğrula", "status": "pending", "check": "document",
         "paths": ["docs/report.pdf", "docs/report.docx"]},
    ]
    source = "report.html"
    (tmp_path / source).write_text(FULL, encoding="utf-8")
    ctx.files_changed.append(source)
    for ext in ("pdf", "docx"):
        path = f"docs/report.{ext}"
        args = {"path": path, "source": source, "template": "report"}
        res = _make(ctx, args)
        assert res.ok and res.data["verification"]["status"] == "PASS", res.output
        tooling._auto_todo(run, "make_doc", args, res, len(ctx.files_changed))
        tooling.reconcile_documents(run, ctx, len(ctx.files_changed))
        if ext == "pdf":
            assert run.todos[0]["status"] == "completed"
            assert run.todos[1]["status"] != "completed"
            assert run.todos[2]["status"] != "completed"
    assert not tooling.page_changed(ctx.delivery_files())
    assert [item["state"] for item in tooling.todo_states(run, len(ctx.files_changed) + 1)] == ["completed"] * 3

    res = _make(ctx, {"path": "docs/report.pdf", "template": "made_up_template"}, FULL)
    assert not res.ok and res.data["code"] == "invalid_template"
    assert ctx.doc_results["docs/report.pdf"]["status"] == "PASS"


def test_a_document_missing_what_the_request_names_says_so(tmp_path):
    short = f"<h1>Python Report</h1><h2>Strengths</h2><p>{PARA}</p>"
    res = _make(_ctx(tmp_path), {"path": "docs/report.docx"}, short)
    assert res.ok  # the file was written
    # Sorun 1 (2026-12-09): what is read out of the request is never an order to rebuild; the missing sections are
    # warnings in the step's data, and only a count missed by far is one line for the answer.
    assert "NOT AS ASKED" not in res.output
    assert res.data["verification"]["status"] == "PARTIAL"
    assert {"HEADING_MISSING"} <= set(res.data["verification"]["codes"])
    assert "note for the answer" in res.output and "at least 150 words" in res.output
    assert res.data["problems"] == [] and res.data["words"] < 150


def test_a_scrap_is_refused_and_a_path_as_content_is_the_source(tmp_path):
    ctx = _ctx(tmp_path)
    res = _make(ctx, {"path": "docs/report.docx"}, "Python Report")
    assert not res.ok and "only 2 words" in res.output and not (tmp_path / "docs" / "report.docx").exists()
    (tmp_path / "report.html").write_text(FULL, encoding="utf-8")
    ctx.files_changed.append("report.html")
    res = _make(ctx, {"path": "docs/report.docx"}, "report.html")  # the file named as the content
    assert res.ok and "NOT AS ASKED" not in res.output, res.output
    assert res.data["source"] == "report.html"


def test_an_empty_call_names_the_text_files_this_task_wrote(tmp_path):
    ctx = _ctx(tmp_path)
    (tmp_path / "report.html").write_text(FULL, encoding="utf-8")
    ctx.files_changed.append("report.html")
    res = _make(ctx, {"path": "docs/report.pdf"}, "")
    assert not res.ok and "report.html" in res.output and "source=" in res.output


def test_slides_and_sheets_are_read_back(tmp_path):
    ctx = _ctx(tmp_path, "Make a short deck about Python.")
    deck = "# Python\n\nA short tour of the language and why teams use it today.\n\n## Syntax\n\n- clear\n- short\n\n" \
           "## Libraries\n\n- web\n- data\n"
    res = _make(ctx, {"path": "deck.pptx"}, deck)
    assert res.ok and "slides" in res.output, res.output
    res = _make(_ctx(tmp_path, "a sales table"), {"path": "t.xlsx"}, '[["Month", "Sales"], ["Jan", 10], ["Feb", 12]]')
    assert res.ok and "sheets:" in res.output and "3 rows" in res.output, res.output


def test_the_checks_on_their_own():
    assert doc_check.asked_names(REQ, "docs/report.docx") == ["Python Report", "Introduction", "Strengths",
                                                               "Conclusion"]
    assert doc_check.asked_names("Python's strengths and it's fine", "") == []  # apostrophes are not quotes
    assert doc_check.headings_of("# A\n\ntext\n\n## B c\n\n<h2>D</h2>") == ["a", "b c", "d"]
    back = {"words": 40, "headings": ["introduction"], "text": "Python Report introduction text"}
    probs = doc_check.check("<h2>Introduction</h2><h2>Usage</h2>", back, REQ, "docs/report.docx", "docx")
    assert any("usage" in p for p in probs) and any("Strengths" in p for p in probs) and any("150" in p for p in probs)
    assert doc_check.check("", {"error": "BadZipFile: x"}, REQ, "r.docx", "docx")[0].startswith("the generated file")


# EVREN rerun 2026-12-06: make_doc got plain lines ("Introduction Python is ...") and made a .docx with no heading at
# all; every quoted name was somewhere in the text, so the read-back said nothing was wrong.
def test_named_sections_written_as_plain_text_are_reported(tmp_path):
    flat = (f"Python Report\n\nIntroduction {PARA * 3}\n\nStrengths\n\n{PARA * 3}\n\nConclusion {PARA * 2}")
    res = _make(_ctx(tmp_path), {"path": "docs/report.docx"}, flat)
    # Sorun 1 (2026-12-09): still found, but as a warning in the step's data - the model is not sent to rebuild
    assert res.ok and "NOT AS ASKED" not in res.output, res.output
    assert "HEADING_NOT_STYLED" in res.data["verification"]["codes"]
    assert res.data["verification"]["status"] == "PARTIAL"
    f = next(f for f in res.data["verification"]["findings"] if f["code"] == "HEADING_NOT_STYLED")
    assert f["severity"] == "warning" and "not as a heading" in f["message"]


def test_headings_are_not_demanded_when_the_request_names_no_sections(tmp_path):
    back = {"text": "the alpha plan " * 20, "headings": [], "words": 60}
    assert doc_check.check("", back, 'Write a note that mentions "alpha plan".', "n.docx", "docx") == []


# The same run "opened both documents to verify them" with browser_check: the browser only downloaded the files
# ("Download is starting") and the model told the user to check them by hand.
def test_a_browser_given_a_document_reads_it_back(tmp_path):
    ctx = _ctx(tmp_path)
    assert _make(ctx, {"path": "docs/report.docx"}, FULL).ok
    url = (tmp_path / "docs" / "report.docx").resolve().as_uri()
    for name, args in (("browser_check", {"url": url}), ("web_screenshot", {"url": "docs/report.docx"}),
                       ("browser_navigate", {"url": url})):
        res = asyncio.run(TOOLS[name].fn(ctx, dict(args), ""))
        assert res.ok and "is a document, not a web page" in res.output and "Introduction" in res.output, name
    missing = asyncio.run(TOOLS["browser_check"].fn(ctx, {"url": "docs/none.pdf"}, ""))
    assert not missing.ok and "does not exist" in missing.output
