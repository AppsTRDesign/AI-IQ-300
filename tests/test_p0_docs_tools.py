"""P0 of docs/DENETIM_2026-12-09: a loaded skill / hint opens the tools it names, "word ve pdf ile raporla" is a
document request, an unstyled full HTML page gets the template, and lost tables / a missing template are found."""
from pathlib import Path

import pytest

from app.agents import checks
from app.agents.runstate import Run
from app.agents.tooling import skill_tools_opened
from app.tools import doc_check, docs_gen
from app.tools.registry import ToolResult


def _run() -> Run:
    return Run(id="t", session={})


def test_groups_of_brings_companions():
    assert "docs" in checks.groups_of({"make_doc"})
    assert checks.groups_of({"system_info"}) == {"system"}
    assert checks.groups_of(set()) == set()


def test_use_skill_opens_its_tool_groups():
    run = _run()
    run.soft_gate = True
    res = skill_tools_opened(run, ToolResult(True, "# Skill: Article", {"skill": "article"}))
    assert "docs" in run.unlocked and "web" in run.unlocked
    assert "make_doc" in res.output and "[App note]" in res.output
    assert run.soft_gate is False and run.gate_lifted is True
    again = skill_tools_opened(run, ToolResult(True, "# Skill: Article", {"skill": "article"}))
    assert "[App note]" not in again.output  # nothing new opened: no note


def test_unknown_skill_changes_nothing():
    run = _run()
    res = skill_tools_opened(run, ToolResult(True, "x", {"skill": "no-such-skill"}))
    assert res.output == "x" and not run.unlocked


@pytest.mark.parametrize("text,kinds", [
    ("bu pcnin tüm donanım ve yeteneklerini word ve pdf ile raporla", ["pdf", "docx"]),
    ("donanımı pdf olarak hazırla", ["pdf"]),
    ("save the hardware report as a PDF", ["pdf"]),
    ("sistem raporunu excel formatında çıkar", ["xlsx"]),
])
def test_asked_documents(text, kinds):
    assert sorted(checks.asked_documents(text)) == sorted(kinds)


@pytest.mark.parametrize("text", ["pdf nedir?", "how do I make a pdf in word?", "pdf dosyası neden açılmıyor"])
def test_not_a_document_request(text):
    assert checks.asked_documents(text) == []


def test_hint_names_every_kind():
    hint = checks.tool_hint("bu pcnin donanımını word ve pdf ile raporla")
    assert "make_doc" in hint and ".pdf" in hint and ".docx" in hint


def test_missing_deliverables_on_format_phrase(tmp_path: Path):
    import time
    miss = checks.missing_deliverables("donanımı word ve pdf ile raporla", "Rapor hazır.", tmp_path, time.time())
    assert "*.pdf" in miss and "*.docx" in miss


PLAIN = ("<!DOCTYPE html><html><head><title>Rapor</title></head><body><h1>Sistem Raporu</h1>"
         "<h2>İşlemci</h2><table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>"
         "<h2>Bellek</h2><table><tr><th>C</th></tr><tr><td>3</td></tr></table></body></html>")
STYLED = "<!DOCTYPE html><html><head><style>body{font-family:Georgia}</style></head><body><p>x</p></body></html>"


def test_unstyled_full_page_gets_template():
    s = docs_gen.Source(PLAIN)
    assert not s.full_page and s.unstyled_page and s.is_html


def test_styled_full_page_kept():
    s = docs_gen.Source(STYLED)
    assert s.full_page and not s.unstyled_page


def test_source_tables_counts_html_and_markdown():
    md = "| a | b |\n|---|---|\n| 1 | 2 |\n\ntext\n\n| c |\n| --- |\n| 3 |"
    assert doc_check.source_tables(PLAIN) == 2
    assert doc_check.source_tables(md) == 2


def test_tables_lost_in_docx():
    fa = doc_check.Facts(kind="docx", tables=1)
    findings, checked, not_checked = [], [], []
    doc_check._structure(PLAIN, "docx", fa, findings, checked, not_checked)
    assert [f.code for f in findings] == ["TABLES_LOST"]
    fa.tables = 2
    findings.clear()
    doc_check._structure(PLAIN, "docx", fa, findings, checked, not_checked)
    assert not findings


def test_pdf_default_serif_is_flagged():
    fa = doc_check.Facts(kind="pdf", tables=0, fonts=["TimesNewRomanPSMT", "TimesNewRomanPS-BoldMT"])
    findings, checked, not_checked = [], [], []
    doc_check._structure(PLAIN, "pdf", fa, findings, checked, not_checked)
    assert [f.code for f in findings] == ["TEMPLATE_NOT_APPLIED"]
    assert any("table count" in n for n in not_checked)
    fa.fonts = ["SegoeUI", "SegoeUI-Bold"]
    findings.clear()
    doc_check._structure(PLAIN, "pdf", fa, findings, checked, not_checked)
    assert not findings
