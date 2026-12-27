"""How a Word file looks: drawn by docx-preview in the app's own browser and cut into pages, for inspect_media.

Without it a member that made a .docx could not see it: it unpacked the file, read its XML and searched the computer for Word and LibreOffice,
five steps and 100,000 tokens for one page (three runs of 2026-12-26)."""
import base64
import io
from pathlib import Path

LIB = Path(__file__).parent / "doc_assets" / "docx"
DRAW = r"""async (b) => {
  const x = document.getElementById('x'), u = Uint8Array.from(atob(b), (c) => c.charCodeAt(0));
  await docx.renderAsync(u, x, null, { inWrapper: false, breakPages: true });
  await document.fonts.ready;
  for (const f of x.querySelectorAll('footer, header')) if (/^[\s/|-]*$/.test(f.innerText)) f.style.visibility = 'hidden';  // page numbers Word fills in itself
  return [...x.querySelectorAll('section')].map((s) => {
    const full = parseFloat(getComputedStyle(s).minHeight) || 1123, c = getComputedStyle(s), a = s.querySelector('article') || s;
    const room = Math.max(200, full - parseFloat(c.paddingTop) - parseFloat(c.paddingBottom));
    const used = a.getBoundingClientRect().height, r = s.getBoundingClientRect();
    return { x: r.x, y: r.y + scrollY, w: r.width, h: r.height, page: full, fills: used / room };
  });
}"""


async def look(path: Path, out: Path, most: int = 3) -> tuple[int, float]:
    """Writes the first pages side by side as `out` (.png); returns (sections drawn, pages the text fills)."""
    from PIL import Image

    from .warm_browser import page as warm_page
    async with warm_page(viewport={"width": 1100, "height": 1123}) as page:
        await page.set_content('<body style="margin:0;background:#fff"><div id="x"></div></body>')
        for name in ("jszip.min.js", "docx-preview.min.js"):
            await page.add_script_tag(path=str(LIB / name))
        parts = await page.evaluate(DRAW, base64.b64encode(path.read_bytes()).decode())
        if not parts:
            raise ValueError(f"{path.name} has no page to show")
        whole = Image.open(io.BytesIO(await page.screenshot(full_page=True, type="png"))).convert("RGB")
    sheets, fills = [], 0.0
    for p in parts:
        fills += p["fills"]
        top, end = p["y"], p["y"] + p["h"]
        while top < end - 40 and len(sheets) < most:
            box = (int(p["x"]), int(top), int(p["x"] + p["w"]), int(min(top + p["page"], end)))
            sheets.append(whole.crop(box))
            top += p["page"]
    wide = sum(s.width for s in sheets) + 12 * (len(sheets) - 1)
    img = Image.new("RGB", (wide, max(s.height for s in sheets)), "#d9d9d9")
    x = 0
    for s in sheets:
        img.paste(s, (x, 0))
        x += s.width + 12
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return len(parts), fills
