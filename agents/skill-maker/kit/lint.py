"""A skill or agent file checked before it is saved, its ready tools really started: head, area, short line, tool names, length, links to other skills.
Usage: <file.md> [kit folder or tool.py ...]      (a skill or role that is saved: skills/seo.md)

Tools: must parse, open with a docstring with "Usage:", print it when called without arguments, use only packages that are there, hold no path of this computer.
"""
from __future__ import annotations

import ast
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
SKILLS = HERE.parents[3] / "skills"
sys.path.insert(0, str(SKILLS / "_lib"))
import webkit as wk  # noqa: E402

AREAS = ("design", "code", "web", "content", "research", "business", "system")


def tool(f: Path) -> list[str]:
    say, t = [], f.read_text(encoding="utf-8")
    try:
        tree = ast.parse(t)
    except SyntaxError as e:
        return [f"line {e.lineno}: {e.msg}"]
    d = ast.get_docstring(tree) or ""
    if "Usage:" not in d:
        say.append('the docstring needs a first line on what it does and "Usage: <arguments>"')
    elif len(d.strip().split("\n")[0]) > 190:
        say.append("the first line of the docstring is over 190 characters")
    local = {p.stem for p in f.parent.glob("*.py")} | {p.stem for p in (SKILLS / "_lib").glob("*.py")} | ({p.stem for p in SKILLS.glob("*/kit/*.py")} if "parents[" in t else set())
    maybe = {id(y) for x in ast.walk(tree) if isinstance(x, ast.Try) for y in ast.walk(x)}
    every = [x for x in ast.walk(tree) if id(x) not in maybe]
    names = {n.name.split(".")[0] for x in every if isinstance(x, ast.Import) for n in x.names} | {x.module.split(".")[0] for x in every if isinstance(x, ast.ImportFrom) and x.module and not x.level}
    if gone := sorted(n for n in names - local if n not in sys.stdlib_module_names and not importlib.util.find_spec(n)):
        say.append("packages that are not here: " + ", ".join(gone))
    if f.stem in sys.stdlib_module_names:
        say.append(f"{f.stem} is the name of a module of Python itself: another name")
    if m := re.search(r"[A-Za-z]:\\\\?Users|/home/\w+/|/Users/\w+/", t):
        say.append(f"a path of this computer: {m[0]}")
    if re.search(r"(?i)(api_?key|token|password)\s*=\s*['\"][^'\"\s]{12,}", t):
        say.append("a key stands in it")
    if not say:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                r = subprocess.run([sys.executable, str(f.resolve())], capture_output=True, timeout=25, cwd=tmp, stdin=subprocess.DEVNULL)
                out = (r.stdout + r.stderr).decode("utf-8", "replace")
                free = re.search(r"Usage:\s*\[", d) or "Without " in d  # it does its work without arguments
                if "Usage:" not in out and not free:
                    say.append("called without arguments it does not print its usage" + (": " + out.strip().split("\n")[-1][:140] if out.strip() else ""))
                if any(Path(tmp).iterdir()):
                    say.append("called without arguments it already writes files")
            except subprocess.TimeoutExpired:
                say.append("called without arguments it does not end")
    return say


def main(argv: list[str]) -> None:
    plain, _ = wk.args(argv)
    if not plain or not Path(plain[0]).is_file():
        print(__doc__)
        raise SystemExit(2)
    f, say, note = Path(plain[0]), [], []
    if f.suffix == ".py":
        files, m = [f], None
    else:
        t = f.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
        if not m:
            raise SystemExit("--- head --- first, then the text")
        head = {k.strip(): v.strip() for k, _, v in (x.partition(":") for x in m[1].split("\n")) if v.strip()}
        body, role = m[2].strip(), "agents" in f.resolve().parts or "kind" in head
        for k in ("name", "title", "title_tr", "title_en", "description", "description_tr", "description_en"):
            if k not in head:
                say.append(f"head: {k} is missing")
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", head.get("name", "")):
            say.append("name: lowercase-with-dashes")
        if not role:
            if head.get("area") not in AREAS:
                say.append("area: one of " + ", ".join(AREAS))
            if not 8 <= len(head.get("short", "")) <= 90:
                say.append("short: what a model reads in the list, 8-90 characters")
        for x in filter(None, head.get("with", "").split(";")):
            if not (SKILLS / f"{x.split('=')[0].strip()}.md").is_file():
                say.append(f"with: there is no skill {x.split('=')[0].strip()}")
        for k, v in head.items():
            if k.startswith("description") and len(v) > 380:
                say.append(f"{k}: {len(v)} characters, one sentence is enough")
        n = len(body.split())
        note.append(f"{n} words, about {len(body) // 4} tokens")
        if n < 60:
            say.append("the text is too thin to work by")
        if n > 2400:
            say.append(f"{n} words are read on every use: split with headings, or move steps into a tool")
        if len(body) > 6000 and "\n## " not in body:
            say.append("a long text without ## headings cannot be read in parts")
        if len(re.findall(r"\b(ALWAYS|NEVER|MUST|IMPORTANT)\b", body)) > 5:
            say.append("so many words in capitals that none counts")
        have = {p.stem for p in SKILLS.glob("*.md")}
        for x in set(re.findall(r"use_skill[ (]*(?:name=)?[\"']?([a-z][a-z-]+)", body)) - have - {"name", "with", "part", "gives", "and", "for", "video-production"}:
            say.append(f"speaks of the skill {x}, which is not here")
        near = [Path(x) for x in plain[1:]] or [f.with_suffix("") / "kit"]
        files = [p for x in near for p in (sorted(x.glob("*.py")) if x.is_dir() else [x]) if not p.name.startswith("_") and p.is_file()]
        for p in files:
            if not re.search(rf"\b{re.escape(p.stem)}\b", body):
                say.append(f"the text never says when to use {p.stem}")
    for p in files:
        for x in (r := tool(p)):
            say.append(f"{p.name}: {x}")
        if not r:
            note.append(f"{p.stem} starts")
    print("; ".join(note) + ("\n- " + "\n- ".join(say) if say else "\nit can be saved"))
    raise SystemExit(1 if say else 0)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
