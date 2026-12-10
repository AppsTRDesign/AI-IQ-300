"""The <h1> title of a report stays the first heading in DOCX and PDF read-back (night run 2026-12-08)."""
import asyncio

from backend.app.tools import doc_check
from backend.app.tools.doc_tools import make_doc
from backend.app.tools.registry import ToolContext

SRC = ("<h1>Python Raporu</h1><h2>Giriş</h2><p>" + "Python okunabilir bir dildir. " * 20 + "</p>"
       "<h2>Güçlü Yanlar</h2><p>" + "Kütüphaneleri çok geniştir. " * 20 + "</p><h2>Sonuç</h2><p>"
       + "Python güçlüdür. " * 15 + "</p>")
REQUEST = "Başlık \"Python Raporu\"; bölümler sırasıyla \"Giriş\", \"Güçlü Yanlar\" ve \"Sonuç\""


def test_title_is_the_first_heading_in_docx_and_pdf(tmp_path):
    ctx = ToolContext("t", tmp_path, "full", asyncio.Event())
    for kind in ("docx", "pdf"):
        res = asyncio.run(make_doc(ctx, {"type": kind, "path": f"docs/rapor.{kind}", "request": REQUEST}, SRC))
        assert res.ok, res.output
        heads = [h.text for h in doc_check.inspect(tmp_path / f"docs/rapor.{kind}").headings]
        assert heads[:4] == ["Python Raporu", "Giriş", "Güçlü Yanlar", "Sonuç"], (kind, heads)
        # Sorun 1 (2026-12-09): the one-line result no longer lists the headings; the read-back above is the check
