"""Runs a ready tool of a skill or an agent role by its short name.
Usage: SKILL/TOOL [arguments]     |  list [SKILL]     |  help SKILL/TOOL

One command for every tool in skills/<name>/kit/ and agents/<name>/kit/, so that a model needs no long paths: "seo/audit https://..." runs
skills/seo/kit/audit.py with the app's own Python, in the folder the command is given in. A .link file stands for a tool of another kit.
"""
from __future__ import annotations

import ast
import difflib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tools() -> dict[str, Path]:
    """{"seo/audit": file} of every skill and role; a skill comes before a role of the same name."""
    out: dict[str, Path] = {}
    for base in ("skills", "agents"):
        for f in sorted((ROOT / base).glob("*/kit/*")):
            if f.name.startswith(("_", ".")) or f.suffix not in (".py", ".link"):
                continue
            real = f if f.suffix == ".py" else (f.parent / f.read_text(encoding="utf-8").strip()).resolve()
            if real.is_file():
                out.setdefault(f"{f.parts[-3]}/{f.stem}", real)
    return out


def find(name: str, have: dict[str, Path]) -> str:
    """The tool meant by a name written a little differently: "seo audit.py", "audit" when only one kit has it."""
    want = name.strip().strip("/").replace("\\", "/").lower().removesuffix(".py")
    if want in have:
        return want
    ends = [k for k in have if k.endswith("/" + want.rsplit("/", 1)[-1])]
    return ends[0] if len({have[k] for k in ends}) == 1 else ""


def doc(f: Path) -> str:
    try:
        return ast.get_docstring(ast.parse(f.read_text(encoding="utf-8"))) or ""
    except (SyntaxError, OSError, ValueError):
        return ""


def main(argv: list[str]) -> int:
    have = tools()
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "list":
        for k, f in have.items():
            if len(argv) < 2 or k.split("/")[0] == argv[1]:
                print(f"{k:32} {doc(f).strip().splitlines()[0] if doc(f) else ''}")
        return 0
    ask = argv[0] == "help" and len(argv) > 1
    key = find(argv[1] if ask else argv[0], have)
    if not key:
        near = difflib.get_close_matches(argv[1] if ask else argv[0], have, 4, 0.4)
        print(f"no tool '{argv[1] if ask else argv[0]}'. " + (f"Near it: {', '.join(near)}. " if near else "") + "All of them: list")
        return 2
    if ask:
        print(doc(have[key]))
        return 0
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "AIIQ_KIT": key}
    return subprocess.call([sys.executable, str(have[key]), *argv[1:]], env=env)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
