"""Shared by the kit tools: an SVG (or any picture) drawn as a PNG by a real browser, sharp at any size, see-through kept."""
from __future__ import annotations

import base64
from pathlib import Path

KINDS = {".svg": "svg+xml", ".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp", ".gif": "gif"}


def picture(src: Path, width: int, height: int | None = None, ground: str | None = None, pad: float = 0.0):
    """A PIL image `width` x `height` (height left out: the drawing's own proportion), the drawing fitted inside with `pad` (0-0.4 of the
    size) around it, on `ground` (#hex) or see-through."""
    from io import BytesIO

    from PIL import Image
    from playwright.sync_api import sync_playwright
    data = base64.b64encode(src.read_bytes()).decode()
    kind = KINDS.get(src.suffix.lower())
    if not kind:
        raise SystemExit(f"{src.name}: not a picture this tool reads (svg, png, jpg, webp, gif)")
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:  # noqa: BLE001 - no downloaded Chromium: the Edge every Windows has
            browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 800, "height": 800})
        page.set_content(f'<body style="margin:0"><img id="i" src="data:image/{kind};base64,{data}"></body>', wait_until="load")
        w, h = page.evaluate("() => { const i = document.getElementById('i'); return [i.naturalWidth || 300, i.naturalHeight || 150]; }")
        height = height or round(width * h / w)
        inner_w, inner_h = width * (1 - 2 * pad), height * (1 - 2 * pad)
        scale = min(inner_w / w, inner_h / h)
        dw, dh = w * scale, h * scale
        page.set_viewport_size({"width": width, "height": height})
        bg = ground or "transparent"
        page.set_content(f'<body style="margin:0;width:{width}px;height:{height}px;background:{bg};display:grid;place-items:center">'
                         f'<img src="data:image/{kind};base64,{data}" style="width:{dw}px;height:{dh}px"></body>', wait_until="load")
        png = page.screenshot(omit_background=ground is None, clip={"x": 0, "y": 0, "width": width, "height": height})
        browser.close()
    return Image.open(BytesIO(png)).convert("RGBA")
