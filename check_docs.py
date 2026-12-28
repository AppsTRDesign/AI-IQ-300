"""English / Turkish documentation parity check.

Every `X.md` that has a Turkish twin `X.tr.md` (and every `X.tr.md`) must match its pair in shape:
the twin exists, each file links to the other, and both have the same headings per level, version
headings, fenced code blocks, tables (row counts), images and local links. Text is not compared;
a section added to one language only, a dropped table row or a missing release block fails.

    python check_docs.py            # check every pair, exit 1 on any mismatch
    python check_docs.py README     # only pairs whose path contains "README"

It also checks that every module of the installer has its texts in all languages. CI runs it on every push and pull request (.github/workflows/ci.yml).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIP_DIRS = {".git", "node_modules", "data", "chat", "workspace", "__pycache__", "dist", "samples", ".venv", "venv"}

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
VERSION = re.compile(r"\bv?(\d+\.\d+\.\d+)\b")
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
MD_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)")
HTML_IMAGE = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)", re.I)
MD_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)")
HTML_LINK = re.compile(r"<a\b[^>]*\bhref=[\"']([^\"']+)", re.I)
LANG_TOKEN = re.compile(r"(^|[/._-])(?:tr|en)(?=[._-])", re.I)


def doc_files() -> list[Path]:
    """Markdown files under version control, or every Markdown file outside the skipped folders."""
    try:
        out = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        if out.returncode == 0 and out.stdout.strip():
            return [ROOT / line for line in out.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        pass
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        found += [Path(base) / f for f in files if f.lower().endswith(".md")]
    return found


def pairs(files: list[Path]) -> tuple[list[tuple[Path, Path]], list[str]]:
    """(english, turkish) pairs and the problems of files whose twin is missing."""
    have = {p.resolve() for p in files}
    out, problems = [], []
    for p in sorted(files):
        name = p.name
        if name.lower().endswith(".tr.md"):
            en = p.with_name(name[:-6] + ".md")
            if en.resolve() not in have:
                problems.append(f"{rel(p)}: English twin {rel(en)} is missing")
            continue
        tr = p.with_name(name[:-3] + ".tr.md")
        if tr.resolve() in have:
            out.append((p, tr))
    return out, problems


def rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def local(target: str) -> str | None:
    """A link target inside the repository, normalized so both languages compare equal; None for URLs / anchors."""
    t = target.strip()
    if not t or t.startswith(("#", "mailto:")) or re.match(r"^[a-z][a-z0-9+.-]*://", t, re.I):
        return None
    t = t.split("#", 1)[0].split("?", 1)[0]
    if not t:
        return None
    t = re.sub(r"\.tr\.md$", ".md", t, flags=re.I)
    return LANG_TOKEN.sub(r"\1*", t)


def shape(text: str) -> dict:
    headings: dict[int, int] = {}
    versions: list[str] = []
    fences = 0
    tables: list[int] = []
    images: list[str] = []
    links: set[str] = set()
    in_fence = False
    rows = 0
    for line in text.splitlines():
        if FENCE.match(line):
            if not in_fence:
                fences += 1
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if TABLE_ROW.match(line) or (rows and TABLE_RULE.match(line)):
            if not TABLE_RULE.match(line):
                rows += 1
            continue
        if rows:
            tables.append(rows)
            rows = 0
        m = HEADING.match(line)
        if m:
            level = len(m.group(1))
            headings[level] = headings.get(level, 0) + 1
            v = VERSION.search(m.group(2))
            if v:
                versions.append(v.group(1))
        for rx in (MD_IMAGE, HTML_IMAGE):
            # a language folder (charts/en/x.jpg vs charts/tr/x.jpg) is the same image in each language
            images += [re.sub(r"(^|/)(?:en|tr)(?=/)", r"\1<lang>", n) for n in (local(t) for t in rx.findall(line)) if n]
        for rx in (MD_LINK, HTML_LINK):
            links |= {n for n in (local(t) for t in rx.findall(line)) if n}
    if rows:
        tables.append(rows)
    return {"headings": headings, "versions": versions, "fences": fences, "tables": tables,
            "images": images, "links": links}


def links_to(text: str, name: str) -> bool:
    """True when the text links to the file `name` (Markdown or HTML link)."""
    n = re.escape(name)
    return bool(re.search(rf"\]\(\s*<?(?:\./)?{n}[)#\s>]", text) or re.search(rf"href=[\"'](?:\./)?{n}[\"'#]", text))


def compare(en: Path, tr: Path) -> list[str]:
    e_text = en.read_text(encoding="utf-8")
    t_text = tr.read_text(encoding="utf-8")
    e, t = shape(e_text), shape(t_text)
    where = f"{rel(en)} <> {rel(tr)}"
    problems = []
    if not links_to(e_text, tr.name):
        problems.append(f"{where}: {en.name} does not link to {tr.name}")
    if not links_to(t_text, en.name):
        problems.append(f"{where}: {tr.name} does not link to {en.name}")
    for level in sorted(set(e["headings"]) | set(t["headings"])):
        a, b = e["headings"].get(level, 0), t["headings"].get(level, 0)
        if a != b:
            problems.append(f"{where}: {'#' * level} headings {a} vs {b}")
    if e["versions"] != t["versions"]:
        only_e = [v for v in e["versions"] if v not in t["versions"]]
        only_t = [v for v in t["versions"] if v not in e["versions"]]
        detail = f"only EN {only_e}, only TR {only_t}" if only_e or only_t else "same versions, different order"
        problems.append(f"{where}: version headings differ ({detail})")
    if e["fences"] != t["fences"]:
        problems.append(f"{where}: code blocks {e['fences']} vs {t['fences']}")
    if e["tables"] != t["tables"]:
        problems.append(f"{where}: table rows {e['tables']} vs {t['tables']}")
    if sorted(e["images"]) != sorted(t["images"]):
        problems.append(f"{where}: images differ (only EN {sorted(set(e['images']) - set(t['images']))}, "
                        f"only TR {sorted(set(t['images']) - set(e['images']))}, counts {len(e['images'])} vs {len(t['images'])})")
    skip = {local(en.name), local(tr.name)}
    e_links, t_links = e["links"] - skip, t["links"] - skip
    if e_links != t_links:
        problems.append(f"{where}: local links differ (only EN {sorted(e_links - t_links)}, only TR {sorted(t_links - e_links)})")
    return problems


def module_texts() -> list[str]:
    """Every module the installer offers has its name and text in every language, in the setup wizard and in the app
    (2026-12-28: two new modules showed as "m.dotnet" and "m.imagegen_d" in the wizard)."""
    sys.path.insert(0, str(ROOT))
    from setup_kit import catalog
    items = [it.id for g in catalog.build("en", [], {}, {}) for it in g.items]
    groups = [g.id for g in catalog.build("en", [], {}, {})]
    steps = {s for s in catalog.steps_for(set(items)) if not s.startswith("agent.")}
    wizard = {f"m.{i}{x}" for i in items for x in ("", "_d")} | {f"g_{g}" for g in groups} | {f"s.{s}" for s in steps}
    own = [i.replace(".", "_") for i in items if i not in ("deps", "core")]
    app = {f"mod_{i}{x}" for i in own for x in ("", "_d")} | {f"mod_g_{g}" for g in groups if g != "core"}
    texts = json.loads((ROOT / "setup_kit/wizard/i18n.json").read_text(encoding="utf-8"))
    out = [f"setup wizard ({lang}): no text for {k}" for lang in texts["_names"] for k in sorted(wizard - set(texts.get(lang) or {}))]
    for f in sorted((ROOT / "languages").glob("*.json")):
        have = json.loads(f.read_text(encoding="utf-8"))
        out += [f"languages/{f.name}: no text for {k}" for k in sorted(app - set(have))]
    return out


def main(argv: list[str]) -> int:
    only = argv[1] if len(argv) > 1 else ""
    files = doc_files()
    found, problems = pairs(files)
    found = [(e, t) for e, t in found if only.lower() in rel(e).lower()]
    if only:
        problems = [p for p in problems if only.lower() in p.lower()]
    for e, t in found:
        problems += compare(e, t)
    if not only:
        problems += module_texts()
    for p in problems:
        print(f"MISMATCH {p}")
    print(f"{len(found)} English / Turkish pairs checked, {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
