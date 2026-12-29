"""A Mermaid diagram really drawn before it is given away: does it parse, and is it readable (loose ends, nodes twice, too much for one picture); as SVG or PNG on wish.
Usage: <file.mmd | file.md | -> [--out diagram.svg|diagram.png] [--dark]

- reads the diagram from the input. In a .md file every ```mermaid block is checked. Drawn by Mermaid itself in a browser (the app's own copy, else from the net).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
import webkit as wk  # noqa: E402

LOCAL = HERE.parents[3] / "frontend" / "node_modules" / "mermaid" / "dist" / "mermaid.min.js"
CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"


def look(code: str) -> list[str]:
    out = []
    if not re.match(r"\s*(?:%%[^\n]*\n\s*)*(?:---.*?---\s*(?:%%[^\n]*\n\s*)*)?(flowchart|graph)\b", code, re.S):
        return out
    body = re.sub(r"\"[^\"]*\"|%%[^\n]*", '""', code)
    ids = {m[1] for m in re.finditer(r"(?m)(?:^|[\s&>|-])([A-Za-z_]\w*)\s*(?:\[|\(|\{|>\")", body)} - {"subgraph", "flowchart", "graph"}
    pairs = [(a, b) for a, b in re.findall(r"([A-Za-z_]\w*)(?:\s*[\[({>][^\n]*?[\])}])?\s*(?:<?[-=.]{2,}[->xo]?|--[^-\n]*-->)\s*(?:\|[^|]*\|)?\s*([A-Za-z_]\w*)", body)]
    linked = {x for p in pairs for x in p}
    if lone := sorted(i for i in ids - linked if not re.search(rf"subgraph\s+{i}\b", body)):
        out.append("nothing leads to or from: " + ", ".join(lone[:8]))
    if len(ids) > 30:
        out.append(f"{len(ids)} nodes: over 30 nobody reads; one overview and one diagram per part")
    for m in re.finditer(r"([A-Za-z_]\w*)\s*\{", body):
        n = len(re.findall(rf"(?m)^\s*{m[1]}\b[^\n]*?(?:--|==|-\.)", body))
        if n == 1:
            out.append(f"the question {m[1]} has one way out")
    labels = re.findall(r"[\[({]+\"([^\"]+)\"", code)
    if long := [x for x in labels if len(re.sub(r"<br\s*/?>", " ", x)) > 60]:
        out.append(f"long text in a node: \"{long[0][:60]}...\"")
    if twice := {x for x in labels if labels.count(x) > 1}:
        out.append("the same text in several nodes: " + ", ".join(sorted(twice)[:4]))
    return out


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    text = sys.stdin.read() if plain[0] == "-" else Path(plain[0]).read_text(encoding="utf-8")
    parts = re.findall(r"```mermaid[^\n]*\n(.*?)```", text, re.S) or [text]
    from playwright.sync_api import sync_playwright
    bad = 0
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:  # noqa: BLE001
            b = pw.chromium.launch(channel="msedge")
        page = b.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=2)
        page.set_content(f'<body style="margin:0;background:{"#151515" if "dark" in o else "#fff"}"><div id="d" style="display:inline-block;padding:24px"></div></body>')
        try:
            page.add_script_tag(path=str(LOCAL)) if LOCAL.is_file() else page.add_script_tag(url=CDN)
        except Exception as e:  # noqa: BLE001
            raise SystemExit(f"Mermaid could not be loaded ({str(e).splitlines()[0]})") from None
        for n, code in enumerate(parts, 1):
            r = page.evaluate("""async ([c, dark, n]) => { mermaid.initialize({startOnLoad: false, theme: dark ? "dark" : "default", securityLevel: "strict"});
              try { const {svg} = await mermaid.render("m" + n, c); const d = document.getElementById("d"); d.innerHTML = svg; const r = d.firstElementChild.viewBox.baseVal; d.firstElementChild.style.width = r.width + "px"; d.firstElementChild.style.maxWidth = "none"; return {svg, w: Math.round(r.width), h: Math.round(r.height)}; } catch (e) { return {err: String(e.message || e)}; } }""", [code, "dark" in o, n])
            if r.get("err"):
                bad += 1
                print(f"diagram {n}: DOES NOT PARSE\n{r['err'][:600]}")
                continue
            notes = look(code) + ([f"{r['w']} px wide: turn it (TD) or divide it"] if r["w"] > 2400 else [])
            print(f"diagram {n}: drawn, {r['w']}x{r['h']}" + ("\n- " + "\n- ".join(notes) if notes else ""))
            if o.get("out"):
                f = Path(o["out"])
                f = f.with_stem(f"{f.stem}-{n}") if len(parts) > 1 else f
                f.write_text(r["svg"], encoding="utf-8") if f.suffix == ".svg" else page.locator("#d").screenshot(path=str(f))
                print(f"written: {f}")
        b.close()
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
