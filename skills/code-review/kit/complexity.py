"""Where a project is hard to keep: the longest and most tangled functions, the biggest files, the same code in several places, names nobody uses.
Usage: <project folder> [--top 15] [--same 8] [--unused]

Python is read exactly (ast), JavaScript / TypeScript / PHP / Java / Kotlin / C# / Go / Rust / Dart by their blocks. Tangle = decisions inside a function, deep ones
count more: over 15 is hard to test, over 30 hides faults. Same code: at least 8 equal lines (--same). With git, files that also change often come first.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

OUT = {"node_modules", ".venv", "venv", "dist", "build", ".git", "vendor", "__pycache__", ".next", "coverage", "target", ".gradle", "Pods", "third_party", "migrations"}
BLOCK = re.compile(r"\.(m?[jt]sx?|cjs|php|java|kt|cs|go|rs|dart|swift)$")
HEAD = re.compile(r"(?:\b(?:function|func|fn|fun)\s+(?:\([^)]*\)\s*)?(\w+)|\b(\w+)\s*[:=]\s*(?:async\s*)?(?:function\b|\([^()]*\)\s*(?::[^={]+)?=>)|(?:public|private|protected|static|async|override|final)\s[\w<>\[\], ?]*?\b(\w+)\s*\([^;{}]*\))[^;{}]*\{")
DECIDE = re.compile(r"\b(if|for|foreach|while|case|catch|when|guard)\b|&&|\|\||\?\?|\?(?=[^.:]*:)")


def py(text: str):
    def cost(n, deep=0):
        s = 0
        for c in ast.iter_child_nodes(n):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(c, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension, ast.Match)):
                chained = isinstance(n, ast.If) and isinstance(c, ast.If) and c in n.orelse
                s += 1 + (0 if chained else deep) + cost(c, deep if chained else deep + 1)
            else:
                s += (len(c.values) - 1 if isinstance(c, ast.BoolOp) else 0) + cost(c, deep)
        return s
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield n.name, n.lineno, n.end_lineno - n.lineno + 1, cost(n), len(n.args.args) + len(n.args.kwonlyargs)


def blocks(text: str):
    clean = re.sub(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`|//[^\n]*|/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)
    for m in HEAD.finditer(clean):
        i, deep, s, k = m.end(), 1, 0, m.end()
        while i < len(clean) and deep:
            if clean[i] in "{}":
                s += len(DECIDE.findall(clean[k:i])) * max(1, deep - (deep > 1))
                deep += 1 if clean[i] == "{" else -1
                k = i + 1
            i += 1
        name = m[1] or m[2] or m[3]
        if name not in ("if", "for", "while", "switch", "catch"):
            yield name, clean.count("\n", 0, m.start()) + 1, clean.count("\n", m.start(), i) + 1, s, 0


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not Path(plain[0]).is_dir():
        print(__doc__)
        raise SystemExit(2)
    root, top, same = Path(plain[0]), int(o.get("top", 15)), int(o.get("same", 8))
    fns, sizes, seen, words, defs, broken = [], [], defaultdict(list), Counter(), [], []
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if any(p in OUT or p.startswith(".") for p in rel.parts[:-1]) or not f.is_file() or f.stat().st_size > 1_500_000 or not (f.suffix == ".py" or BLOCK.search(f.name)) or ".min." in f.name:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        sizes.append((len(lines), rel.as_posix()))
        words.update(re.findall(r"[A-Za-z_]\w{3,}", text))
        try:
            got = list(py(text) if f.suffix == ".py" else blocks(text))
        except SyntaxError as e:
            broken.append(f"{rel.as_posix()}:{e.lineno} {e.msg}")
            continue
        for n, at, ln, cost, args in got:
            fns.append((cost, ln, n, f"{rel.as_posix()}:{at}", args))
            if not re.match(r"(test|_{2}|on[A-Z]|get|set)", n):
                defs.append((n, f"{rel.as_posix()}:{at}"))
        real = [(i, re.sub(r"\s+", " ", x.strip())) for i, x in enumerate(lines, 1) if len(x.strip()) > 3 and not re.match(r"\s*(#|//|\*|/\*|import |from |use |using |package )", x)]
        for k in range(len(real) - same + 1):
            seen["\n".join(x for _, x in real[k:k + same])].append((rel.as_posix(), real[k][0]))
    if not sizes:
        raise SystemExit("no source files")
    log = subprocess.run(["git", "log", "-400", "--name-only", "--format="], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    often = Counter(x for x in log.splitlines() if x)
    print(f"{len(sizes)} files, {sum(s for s, _ in sizes):,} lines, {len(fns)} functions\n\nMOST TANGLED (tangle, lines)")
    fns.sort(key=lambda r: -(r[0] * (1 + min(often.get(r[3].rpartition(":")[0], 0), 40) / 40)))
    for cost, ln, n, at, args in fns[:top]:
        print(f"- {cost:>3} {ln:>4}  {n}  {at}" + (f"  changed {c}x" if (c := often.get(at.rpartition(':')[0])) else "") + (f"  {args} arguments" if args > 6 else ""))
    print("\nLONGEST FILES\n" + "\n".join(f"- {s:>5}  {f}" for s, f in sorted(sizes, reverse=True)[:6]))
    groups, used = [], set()
    for text, at in seen.items():
        if len(at) > 1 and (key := tuple(at)) and not any((f, ln) in used for f, ln in at):
            groups.append((text, at))
        if len(at) > 1:
            used |= {(f, ln + i) for f, ln in key for i in range(same * 2)}
    if groups:
        print(f"\nTHE SAME CODE IN SEVERAL PLACES ({len(groups)})")
        for text, at in groups[:top]:
            print("- " + ", ".join(f"{f}:{ln}" for f, ln in at[:5]) + f"\n    {text.splitlines()[0][:90]}")
    if "unused" in o and (gone := [(n, at) for n, at in defs if words[n] == 1]):
        print(f"\nNAMED ONLY ONCE ({len(gone)}): nobody calls them by name (routes, events and frameworks may)\n" + "\n".join(f"- {n}  {at}" for n, at in gone[:top * 2]))
    if broken:
        print("\nNOT READABLE\n- " + "\n- ".join(broken[:10]))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
