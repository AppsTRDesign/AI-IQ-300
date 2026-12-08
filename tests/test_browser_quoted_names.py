"""The snapshot writes a " inside a name as ' (button "'Alışveriş yap' görevünü sil"). The model copies that name as
text, or its ref goes stale after a re-render: the element must still be found. Nemotron 3.5 Super's Delete click
stopped with "not on the page" while the button was there (2026-12-06).
Run: python -m pytest tests/test_browser_quoted_names.py"""
import asyncio
import re

import pytest

from app.tools import browser_tools as bt
from app.tools.browser import loose

PAGE = """<html><body><ul id=l></ul><script>
let items = ['Alışveriş yap', 'Kitap oku'];
function draw() {
  const l = document.getElementById('l'); l.innerHTML = '';
  items.forEach((t, i) => {
    const li = document.createElement('li'); li.textContent = t + ' ';
    const b = document.createElement('button'); b.textContent = '×';
    b.setAttribute('aria-label', '"' + t + '" görevini sil');
    b.onclick = () => { items.splice(i, 1); draw(); };
    li.append(b); l.append(li);
  });
}
draw();
</script></body></html>"""


def test_loose_matches_any_quote_mark():
    rx = loose("'Alışveriş yap' görevini sil")
    assert isinstance(rx, re.Pattern) and rx.search('"Alışveriş yap" görevini sil')
    assert loose("Kaydet") == "Kaydet"


ROWS = """<html><body><ul id=l></ul><script>
let items = ['Bir', 'İki', 'Üç'];
function draw() {
  const l = document.getElementById('l'); l.innerHTML = '';
  items.forEach((t, i) => {
    const li = document.createElement('li'); li.textContent = t + ' ';
    const b = document.createElement('button'); b.textContent = 'X';
    b.onclick = () => { items.splice(i, 1); draw(); };
    li.append(b); l.append(li);
  });
}
draw();
</script></body></html>"""


def test_a_deleted_row_ref_never_hits_another_row():
    # EVREN deleted a to-do with "X", then clicked the same ref again: it must not delete the next row
    pw = pytest.importorskip("playwright.async_api")

    async def go():
        async with pw.async_playwright() as p:
            try:
                b = await p.chromium.launch()
            except Exception as e:  # no browser installed on this machine
                pytest.skip(str(e))
            page = await b.new_page()
            await page.set_content(ROWS)
            old = (bt.AGENT.active, bt.AGENT.pages, bt.AGENT.ids)
            bt.AGENT.active, bt.AGENT.pages, bt.AGENT.ids = page, [page], {page: "t1"}
            try:
                snap = await bt.AGENT.snapshot()
                xs = [ln.split("[")[-1].rstrip("]") for ln in snap.splitlines() if '"X"' in ln and "[" in ln]
                loc, *_ = await bt.AGENT.target(ref=xs[1])
                await loc.click()  # "İki" deleted
                err = ""
                try:
                    await bt.AGENT.target(ref=xs[1])
                except bt.BrowserError as e:
                    err = str(e)
                left = await page.evaluate("document.getElementById('l').innerText")
            finally:
                bt.AGENT.active, bt.AGENT.pages, bt.AGENT.ids = old
                await b.close()
            return err, left
    err, left = asyncio.run(go())
    assert "no longer on the page" in err and "WORKED" in err
    assert "Bir" in left and "Üç" in left and "İki" not in left


def test_quoted_names_are_found_by_text_and_by_stale_ref():
    pw = pytest.importorskip("playwright.async_api")

    async def go():
        async with pw.async_playwright() as p:
            try:
                b = await p.chromium.launch()
            except Exception as e:  # no browser installed on this machine
                pytest.skip(str(e))
            page = await b.new_page()
            await page.set_content(PAGE)
            old = (bt.AGENT.active, bt.AGENT.pages, bt.AGENT.ids)
            bt.AGENT.active, bt.AGENT.pages, bt.AGENT.ids = page, [page], {page: "t1"}
            try:
                snap = await bt.AGENT.snapshot()
                line = next(ln for ln in snap.splitlines() if "Kitap oku" in ln and "[" in ln)
                assert "'Kitap oku'" in line  # the snapshot shows the quotes as '
                ref = line.split("[")[-1].rstrip("]")
                # by the text as the snapshot shows it
                loc, *_ = await bt.AGENT.target(text="'Alışveriş yap' görevini sil")
                await loc.click()  # the list re-renders: every ref is stale now
                loc, *_ = await bt.AGENT.target(ref=ref)
                await loc.click()
                left = await page.evaluate("document.getElementById('l').innerText")
            finally:
                bt.AGENT.active, bt.AGENT.pages, bt.AGENT.ids = old
                await b.close()
            return left
    assert asyncio.run(go()).strip() == ""
