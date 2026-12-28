"""HyperFrames (installed in data/video/hyperframes): a video written as an HTML page with timed animation, and about 450 ready parts.
Usage: new <folder> [--resolution landscape|portrait|square] [--example blank]
    check <folder>              (lint, runtime, layout, motion and contrast in one go)
    snapshot <folder> [--frames 6]  (PNG frames to look at with inspect_media)
    render <folder> [--out videos/intro.mp4] [--quality draft|looks|delivery] [--format mp4|webm|mov|gif]
    parts [words] [--tag captions] [--json]   (ready parts: titles, lower thirds, charts, maps, transitions, mock-ups, 3D ...)
    part <name> [--json]        (one part: size, length, the values and texts that can be changed)
    make <name> --out videos/title.webm [--vars '{"headline":"..."}'] [--texts '{"old text":"new text"}'] [--files '{"avatar.jpg":"logo.png"}'] [--seconds 5] [--size 1920x1080]
                                (the part alone as a see-through clip: a layer for edit_video; --out x.mp4 for a full picture)
    add <folder> <name...>      (parts into your own project, to be changed freely)
    cli <folder> <command...>   (any other HyperFrames command there: audio, beats, keyframes, capture, normalize-audio,
                                 grade-compare, compare, measure, diff, timeline, history, media-treatment, auto ...)
    docs [topic]                (HyperFrames' own reference in the terminal: docs, docs gsap, docs captions ...)

The project is an ordinary folder (index.html + assets) in the working folder; its programs come from data/video/hyperframes.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _video import ENV, HOME, home, node_bin, opt, run  # noqa: E402

CACHE = HOME / "block_cache"
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
PICS = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"}
OUTSIDE = {"publish", "share", "cloud", "lambda", "cloudrun", "auth", "login", "figma", "open", "skills", "update", "upgrade", "feedback"}


def bare(name: str) -> bool:
    """A building piece that shows nothing (or only a word in the corner) by itself: it needs a page around it. Looked at one by one, 2026-12-28."""
    try:
        return name in json.loads(Path(__file__).with_name("hf_bare.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False


def ask(argv: list[str], cwd: Path) -> str:
    """A HyperFrames command whose answer is JSON on stdout."""
    p = subprocess.run([node_bin("hyperframes", "hyperframes"), *argv], cwd=str(cwd), env=ENV, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    if p.returncode and not p.stdout.strip():
        raise SystemExit(f"hyperframes {argv[0]}: {(p.stderr or '').strip()[-400:]}")
    return p.stdout


def catalog() -> list[dict]:
    f = CACHE / "catalog.json"
    if f.is_file() and time.time() - f.stat().st_mtime < 86400:
        return json.loads(f.read_text(encoding="utf-8"))
    CACHE.mkdir(parents=True, exist_ok=True)
    try:
        rows = json.loads(ask(["catalog", "--json"], CACHE))
        assert isinstance(rows, list) and rows
    except (ValueError, AssertionError, SystemExit, subprocess.TimeoutExpired):
        if f.is_file():  # offline: the list of the last time
            return json.loads(f.read_text(encoding="utf-8"))
        raise SystemExit("the list of parts could not be read (no internet?)") from None
    f.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return rows


def find(words: list[str], tag: str = "") -> list[dict]:
    want = [w.lower() for w in words]
    out = []
    for x in catalog():
        tags = [str(t).lower() for t in x.get("tags") or []]
        if tag and tag.lower() not in tags:
            continue
        name = f"{x['name']} {x.get('title', '')}".lower()
        text = f"{name} {x.get('description', '')} {' '.join(tags)}".lower()
        if all(w in text for w in want):
            out.append((sum(w in name for w in want) * 2 + sum(w in tags for w in want), x))
    return [x for _, x in sorted(out, key=lambda r: -r[0])]


class _Texts(HTMLParser):
    """The words a part shows, in order: what `texts` may replace."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.off, self.got = 0, []

    def handle_starttag(self, tag, attrs):
        self.off += tag in ("script", "style", "title")

    def handle_endtag(self, tag):
        self.off -= tag in ("script", "style", "title")

    def handle_data(self, data):
        s = " ".join(data.split())
        if s and not self.off and re.search(r"\w", s) and s not in self.got:
            self.got.append(s)


def fetch(name: str) -> tuple[Path, dict]:
    """The part's own files, once (data/video/block_cache/<name>)."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,80}", name):
        raise SystemExit("a part's name is small letters, digits and -")
    d = CACHE / "parts" / name
    info = d / "part.json"
    if info.is_file():
        return d, json.loads(info.read_text(encoding="utf-8"))
    row = next((x for x in catalog() if x["name"] == name), None)
    if not row:
        raise SystemExit(f"no part named {name}: `parts <words>` finds them")
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "hyperframes.json").write_text('{"paths":{"blocks":"compositions","components":"compositions/components","assets":"assets"}}', encoding="utf-8")
    (d / "index.html").write_text(wrapper("", 1920, 1080, 5), encoding="utf-8")
    said = ask(["add", name, "--json", "--no-clipboard"], d)
    try:
        got = json.loads(said[said.index("{"):])
    except ValueError:
        got = {}
    src = re.search(r'data-composition-src="([^"]+)"', got.get("snippet") or "")
    if not got.get("ok"):
        shutil.rmtree(d, ignore_errors=True)
        raise SystemExit(f"{name} could not be fetched: {said.strip()[-300:]}")
    pages = [p.relative_to(d).as_posix() for p in (d / "compositions").rglob("*.html")] if (d / "compositions").is_dir() else []
    rel = src.group(1) if src else next((p for p in pages if Path(p).stem == name), pages[0] if pages else "")
    if not rel:
        shutil.rmtree(d, ignore_errors=True)
        raise SystemExit(f"{name} is a snippet for a project, not a picture of its own: `add <folder> {name}`")
    page = (d / rel).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"data-composition-variables='([^']*)'", page) or re.search(r'data-composition-variables="([^"]*)"', page)
    try:
        values = json.loads(html.unescape(m.group(1))) if m else []
    except ValueError:
        values = []
    seen = _Texts()
    seen.feed(page)
    length = re.search(r'data-(?:composition-)?duration="([\d.]+)"', page)
    cid = re.search(r'data-composition-id="([^"]+)"', page)
    size = row.get("dimensions") or {}
    now = {"name": name, "title": row.get("title") or name, "type": row.get("type"), "description": row.get("description") or "",
           "tags": row.get("tags") or [], "file": rel, "id": cid.group(1) if cid else name, "width": size.get("width"), "height": size.get("height"),
           "seconds": float(row.get("duration") or (length.group(1) if length else 5)),
           "values": [{k: v.get(k) for k in ("id", "type", "label", "description", "default", "options", "min", "max") if v.get(k) is not None}
                      for v in values if isinstance(v, dict) and v.get("id")],
           "texts": seen.got[:40],
           "pictures": sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.suffix.lower() in PICS and p.name in page)}
    info.write_text(json.dumps(now, ensure_ascii=False, indent=1), encoding="utf-8")
    return d, now


def wrapper(inner: str, w: int, h: int, seconds: float) -> str:
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width={w}, height={h}">'
            f'<script src="{GSAP}"></script><style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{w}px;height:{h}px;overflow:hidden;'
            f'background:transparent}}</style></head>\n<body><div id="root" data-composition-id="main" data-start="0" data-duration="{seconds:g}" '
            f'data-width="{w}" data-height="{h}">\n{inner}\n</div><script>window.__timelines=window.__timelines||{{}};'
            'window.__timelines["main"]=gsap.timeline({paused:true});</script></body></html>\n')


def _json(text: str, what: str) -> dict:
    try:
        d = json.loads(text or "{}")
        assert isinstance(d, dict)
        return d
    except (ValueError, AssertionError):
        raise SystemExit(f"{what} is one JSON object") from None


def make(name: str, rest: list[str]) -> int:
    d, part = fetch(name)
    if bare(name):
        raise SystemExit(f"{name} is a building piece, not a picture of its own: made alone it is an empty clip. Put it into a page: new <folder>, "
                         f"add <folder> {name}, write its markup with your text into index.html (the comment at the top of compositions/components/{name}.html "
                         "shows it), then snapshot and render --format webm")
    out = Path(opt(rest, "--out", f"videos/{name}.webm")).resolve()
    if out.suffix.lower() not in (".webm", ".mp4", ".mov", ".gif"):
        raise SystemExit("--out ends in .webm (see-through), .mov, .mp4 or .gif")
    files = _json(opt(rest, "--files"), "--files")
    values, texts = _json(opt(rest, "--vars"), "--vars"), _json(opt(rest, "--texts"), "--texts")
    known = {v["id"] for v in part["values"]}
    if (odd := [k for k in values if k not in known]):
        raise SystemExit(f"{name} has no value {', '.join(odd)}; it has: {', '.join(sorted(known)) or 'none (use --texts)'}")
    w, h = part["width"] or 1920, part["height"] or 1080
    if (size := opt(rest, "--size")):
        m = re.fullmatch(r"(\d{2,4})x(\d{2,4})", size)
        if not m:
            raise SystemExit("--size is WIDTHxHEIGHT, e.g. 1080x1920")
        if not part["width"]:  # a part with its own size keeps it: stretching would cut it off
            w, h = int(m.group(1)), int(m.group(2))
    seconds = min(max(float(opt(rest, "--seconds", "0") or 0) or part["seconds"], 0.5), 120)
    with tempfile.TemporaryDirectory(prefix="hf-part-", ignore_cleanup_errors=True) as tmp:
        job = Path(tmp) / "p"
        shutil.copytree(d, job, ignore=shutil.ignore_patterns("part.json", ".hyperframes", "renders"))
        page = job / part["file"]
        body = page.read_text(encoding="utf-8", errors="replace")
        for old, new in texts.items():
            words = r"\s+".join(re.escape(html.escape(x, quote=False)) for x in str(old).split())
            body, n = re.subn(rf"(>\s*){words}(\s*<)", lambda m, new=new: m.group(1) + html.escape(str(new), quote=False) + m.group(2), body)
            if not n:
                raise SystemExit(f"{name} does not show the text {old!r}; its texts: {' | '.join(part['texts']) or 'none'}")
        for old, new in files.items():  # the user's own logo or face in place of the example picture
            rel, src = next((p for p in part["pictures"] if old in (p, Path(p).name)), None), Path(str(new)).resolve()
            if not rel or not src.is_file():
                raise SystemExit(f"{name} has no picture {old!r} (it has: {', '.join(part['pictures']) or 'none'})" if not rel else f"no file {src}")
            to = job / rel
            if src.suffix.lower() == to.suffix.lower():
                shutil.copy2(src, to)
            else:
                same = to.with_name("own-" + to.stem + src.suffix.lower())
                shutil.copy2(src, same)
                body = body.replace(to.name, same.name)
        page.write_text(body, encoding="utf-8")
        inner = (f'<div data-composition-id="{part["id"]}" data-composition-src="{part["file"]}" data-start="0" data-duration="{seconds:g}" '
                 f'data-track-index="0" data-width="{w}" data-height="{h}"'
                 + (f' data-variable-values="{html.escape(json.dumps(values, ensure_ascii=False))}"' if values else "") + "></div>")
        (job / "index.html").write_text(wrapper(inner, w, h, seconds), encoding="utf-8")
        out.parent.mkdir(parents=True, exist_ok=True)
        code = run([node_bin("hyperframes", "hyperframes"), "render", ".", "--quality", opt(rest, "--quality", "looks"),
                    "--format", out.suffix[1:].lower(), "--output", str(out)], job)
    if code == 0 and out.is_file():
        print(f"\nmade: {out} ({w}x{h}, {seconds:g} s). As a layer: edit_video clips [{{\"type\": \"video\", \"src\": the file, \"start\": 0}}]")
        return 0
    return code or 1


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("new", "check", "snapshot", "render", "docs", "parts", "part", "make", "add", "cli"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    hf = node_bin("hyperframes", "hyperframes")
    as_json = "--json" in rest and cmd in ("parts", "part")
    if as_json:
        rest.remove("--json")
    if cmd == "docs":
        return run([hf, "docs", *rest], home("hyperframes"))
    if cmd == "parts":
        tag = opt(rest, "--tag")
        rows = find(rest, tag)
        if as_json:
            print(json.dumps(rows, ensure_ascii=False))
            return 0
        if not rest and not tag:
            count: dict[str, int] = {}
            for x in rows:
                for t in x.get("tags") or []:
                    count[t] = count.get(t, 0) + 1
            print(f"{len(rows)} parts. Search with words or --tag:\n" + ", ".join(f"{t} {n}" for t, n in sorted(count.items(), key=lambda r: -r[1])[:60]))
            return 0
        for x in rows[:40]:
            s = x.get("dimensions") or {}
            print(f"{x['name']} [{s.get('width', 'any')}x{s.get('height', 'size')}{', %gs' % x['duration'] if x.get('duration') else ''}] {str(x.get('description') or '')[:150]}")
        print(f"\n{len(rows)} found" + ("; the first 40 are shown" if len(rows) > 40 else "") + ". `part <name>` shows what can be changed.")
        return 0 if rows else 1
    if not rest:
        print(__doc__)
        return 2
    if cmd == "part":
        _, p = fetch(rest[0])
        p["bare"] = bare(p["name"])
        if as_json:
            print(json.dumps(p, ensure_ascii=False))
            return 0
        print(f"{p['name']}: {p['description']}\nsize {p['width'] or 'any'}x{p['height'] or 'any'}, {p['seconds']:g} s")
        if p["bare"]:
            print("  a building piece: nothing to see by itself. add <folder> it to a page and write its markup with your text there")
        for v in p["values"]:
            print(f"  value {v['id']} ({v.get('type', 'string')}) = {json.dumps(v.get('default'), ensure_ascii=False)}  {v.get('description') or v.get('label') or ''}")
        for t in p["texts"]:
            print(f"  text {t!r}")
        for f in p["pictures"]:
            print(f"  picture {f}")
        return 0
    if cmd == "make":
        return make(rest[0], rest[1:])
    folder = Path(rest.pop(0)).resolve()
    if cmd == "new":
        if folder.exists() and any(folder.iterdir()):
            print(f"{folder} is not empty: give a new folder")
            return 2
        folder.parent.mkdir(parents=True, exist_ok=True)
        code = run([hf, "init", folder.name, "--non-interactive", "--skip-skills", "--example", opt(rest, "--example", "blank"),
                    "--resolution", opt(rest, "--resolution", "landscape")], folder.parent)
        if code == 0:
            for f in ("AGENTS.md", "CLAUDE.md", "package.json"):  # notes for its makers' skills and npx scripts of another version
                (folder / f).unlink(missing_ok=True)
            print(f"\nproject: {folder}\nwrite the scenes in {folder / 'index.html'}, then: check, snapshot, render")
        return code
    if cmd == "cli":
        if not rest or not folder.is_dir():
            print(__doc__)
            return 2
        if rest[0] in OUTSIDE:
            print(f"`{rest[0]}` works with an account or sends the video outside: the user runs it.")
            return 2
        return run([hf, *rest], folder)
    if not (folder / "index.html").is_file():
        print(f"no index.html in {folder}: make the project with `new` first")
        return 2
    if cmd == "add":
        return run([hf, "add", *rest, "--no-clipboard"], folder)
    if cmd == "check":
        return run([hf, "check", str(folder)], folder)
    if cmd == "snapshot":
        out = folder / "snapshots"
        code = run([hf, "snapshot", str(folder), "--frames", opt(rest, "--frames", "6"), "--output", str(out)], folder)
        if code == 0:
            print(f"\nframes in {out}: look at them with inspect_media")
        return code
    out = opt(rest, "--out", "")
    argv2 = [hf, "render", str(folder), "--quality", opt(rest, "--quality", "looks"), "--format", opt(rest, "--format", "mp4")]
    if out:
        Path(out).resolve().parent.mkdir(parents=True, exist_ok=True)
        argv2 += ["--output", str(Path(out).resolve())]
    code = run(argv2, folder)
    if code == 0:
        print(f"\nrendered{': ' + str(Path(out).resolve()) if out else ' into ' + str(folder / 'renders')}. Next: inspect_media on it, "
              "or edit_video to add voice-over, music and subtitles ({\"scenes\": [{\"src\": the file}], ...})")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
