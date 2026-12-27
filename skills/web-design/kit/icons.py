"""Real Lucide icons (1,500+, one consistent set) for a page, as one SVG sprite file, instead of emoji or hand-drawn guesses.
Usage: <project folder> phone,map-pin,clock [--stroke 1.75]
    find <word> [<word>...]   (names that fit, from the icons' own tags: find coffee cup)
    inline <name> [--size 24]  (prints one <svg> to paste)

The sprite goes to <project>/images/icons.svg (icons already in it stay). Use an icon with
<svg class="i" aria-hidden="true"><use href="images/icons.svg#phone"/></svg>; the printed CSS line makes it follow the text colour and size.
Icons come from the app's own copy of Lucide when it is there, else from unpkg.com (lucide-static), and are kept in a cache.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[3]
LOCAL = ROOT / "frontend" / "node_modules" / "lucide-react" / "dist" / "esm" / "icons"
CDN = "https://unpkg.com/lucide-static@latest"
CACHE = Path(tempfile.gettempdir()) / "aiiq-lucide"
CSS = ".i{display:inline-block;width:1.25em;height:1.25em;flex:none;fill:none;stroke:currentColor;stroke-width:var(--icon-stroke,1.75);stroke-linecap:round;stroke-linejoin:round;vertical-align:-.2em}"


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "aiiq-kit"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8")


def _from_local(name: str) -> str:
    """The inner shapes of an icon from lucide-react's module (an array of [tag, {attributes}])."""
    f = LOCAL / f"{name}.js"
    if not f.is_file():
        return ""
    text = f.read_text(encoding="utf-8")
    out = []
    for tag, attrs in re.findall(r'\[\s*"(\w+)",\s*\{(.*?)\}\s*\]', text, re.S):
        pairs = re.findall(r'(\w+):\s*"([^"]*)"', attrs)
        out.append(f"<{tag} " + " ".join(f'{k}="{v}"' for k, v in pairs if k != "key") + "/>")
    return "".join(out)


def inner(name: str) -> str:
    """The shapes inside the icon's <svg>, from the cache, the app's copy or the network ('' = no such icon)."""
    name = name.strip().lower()
    if not re.fullmatch(r"[a-z0-9-]+", name):
        return ""
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f"{name}.svg"
    if cached.is_file():
        return cached.read_text(encoding="utf-8")
    shapes = _from_local(name)
    if not shapes:
        try:
            svg = _get(f"{CDN}/icons/{name}.svg")
        except Exception:  # noqa: BLE001 - not found or offline
            return ""
        m = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S)
        shapes = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    if shapes:
        cached.write_text(shapes, encoding="utf-8")
    return shapes


def names() -> dict[str, list[str]]:
    """Every icon name with its tags."""
    f = CACHE / "tags.json"
    if not f.is_file():
        try:
            CACHE.mkdir(parents=True, exist_ok=True)
            f.write_text(_get(f"{CDN}/tags.json"), encoding="utf-8")
        except Exception:  # noqa: BLE001
            return {p.stem: [] for p in LOCAL.glob("*.js")} if LOCAL.is_dir() else {}
    return json.loads(f.read_text(encoding="utf-8"))


def find(words: list[str]) -> list[str]:
    words = [w.lower() for w in words]
    scored = []
    for name, tags in names().items():
        hay = [name, *name.split("-"), *(t.lower() for t in tags)]
        score = sum(3 if w == name else 2 if w in hay else 1 if any(w in h for h in hay) else 0 for w in words)
        if score:
            scored.append((-score, len(name), name))
    return [n for _, _, n in sorted(scored)[:30]]


def sprite(project: Path, wanted: list[str], stroke: str) -> int:
    target = project / "images" / "icons.svg"
    have: dict[str, str] = {}
    if target.is_file():
        for sid, body in re.findall(r'<symbol id="([\w-]+)"[^>]*>(.*?)</symbol>', target.read_text(encoding="utf-8"), re.S):
            have[sid] = body
    missing = []
    for n in wanted:
        if n in have:
            continue
        if shapes := inner(n):
            have[n] = shapes
        else:
            missing.append(n)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('<svg xmlns="http://www.w3.org/2000/svg" style="display:none">\n' + "".join(
        f'<symbol id="{k}" viewBox="0 0 24 24">{v}</symbol>\n' for k, v in sorted(have.items())) + "</svg>\n", encoding="utf-8")
    print(f"{target}: {len(have)} icons ({', '.join(sorted(have))})")
    if missing:
        for n in missing:
            near = find([n.replace("-", " ")])[:5]
            print(f"no icon '{n}'" + (f"; near: {', '.join(near)}" if near else ""))
    print("\nUse:  <svg class=\"i\" aria-hidden=\"true\"><use href=\"images/icons.svg#NAME\"/></svg>   (a button with only an icon gets aria-label)")
    print(f"CSS:  {CSS.replace('1.75', stroke)}")
    print("Pages in a sub-folder: href=\"../images/icons.svg#NAME\". The sprite must be served (http), not opened as a file, for <use> to work in Chrome.")
    return 1 if missing and len(missing) == len(wanted) else 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    stroke = "1.75"
    if "--stroke" in argv:
        i = argv.index("--stroke")
        stroke = argv[i + 1]
        del argv[i:i + 2]
    if argv[0] == "find":
        got = find(argv[1:])
        print("\n".join(got) if got else "nothing fits; try a simpler English word")
        return 0 if got else 1
    if argv[0] == "inline":
        size = "24"
        if "--size" in argv:
            size = argv[argv.index("--size") + 1]
        shapes = inner(argv[1]) if len(argv) > 1 else ""
        if not shapes:
            print(f"no icon '{argv[1] if len(argv) > 1 else ''}'")
            return 1
        print(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
              f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{shapes}</svg>')
        return 0
    if len(argv) < 2:
        print(__doc__)
        return 2
    project = Path(argv[0])
    if not project.is_dir():
        print(f"no such folder: {project}")
        return 2
    wanted = [n.strip().lower() for part in argv[1:] for n in part.split(",") if n.strip()]
    return sprite(project, wanted, stroke)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
