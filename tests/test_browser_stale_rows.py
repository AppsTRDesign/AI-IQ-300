"""A to-do list that re-renders every row on each change: a stale ref of row 2's unnamed checkbox / "Sil" button must
find row 2 again (not row 1, not "not on the page"), and text="checkbox" means the role. Nemotron 550B's live test of
its own to-do app stopped three times on exactly this (2026-12-06).
Run: python -m pytest tests/test_browser_stale_rows.py"""
import asyncio
from types import SimpleNamespace

import pytest

from app.tools import browser_tools as bt

PAGE = """<html><body><input placeholder="Yeni görev"><button id=add>Ekle</button><ul id=l></ul><p id=c>Tamamlanan: 0</p>
<script>
let items = [{t: 'Bir', d: false}, {t: 'İki', d: false}, {t: 'Üç', d: false}];
function draw() {  // every change rebuilds the list (new elements: the old refs are gone)
  const l = document.getElementById('l'); l.innerHTML = '';
  items.forEach((it, i) => {
    const li = document.createElement('li');
    const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = it.d;
    cb.onchange = () => { items[i].d = cb.checked; draw(); };
    const del = document.createElement('button'); del.textContent = 'Sil';
    del.onclick = () => { items.splice(i, 1); draw(); };
    li.append(cb, ' ' + it.t + ' ', del); l.append(li);
  });
  document.getElementById('c').textContent = 'Tamamlanan: ' + items.filter(x => x.d).length;
}
draw();
</script></body></html>"""


def test_stale_row_refs_find_the_same_row():
    pw = pytest.importorskip("playwright.async_api")
    ctx = SimpleNamespace(root=None, settings={}, permission_mode="full")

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
                refs = [ln.split("[")[-1].rstrip("]") for ln in snap.splitlines() if "checkbox" in ln and "[" in ln]
                sil = [ln.split("[")[-1].rstrip("]") for ln in snap.splitlines() if '"Sil"' in ln and "[" in ln]
                # row 1 checked: the whole list is rebuilt, every old ref is stale now
                loc, *_ = await bt.AGENT.target(ref=refs[0])
                await loc.click()
                # row 2 by its stale ref -> row 2 again
                loc, *_ = await bt.AGENT.target(ref=refs[1])
                await loc.click()
                checked = await page.evaluate("[...document.querySelectorAll('input[type=checkbox]')].map(c => c.checked)")
                # the third row's stale "Sil" deletes the third row
                loc, *_ = await bt.AGENT.target(ref=sil[2])
                await loc.click()
                left = await page.evaluate("document.getElementById('l').innerText")
                loc, *_ = await bt.AGENT.target(text="checkbox")
                role_ok = await loc.evaluate("e => e.type")
            finally:
                bt.AGENT.active, bt.AGENT.pages, bt.AGENT.ids = old
                await b.close()
            return checked, left, role_ok
    checked, left, role_ok = asyncio.run(go())
    assert checked == [True, True, False]
    assert "Üç" not in left and "Bir" in left and "İki" in left
    assert role_ok == "checkbox"
