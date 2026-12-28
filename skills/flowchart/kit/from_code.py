"""A Mermaid diagram drawn from what is really there: the parts of a project and who uses whom, its web addresses, its tables, or the way through one function.
Usage: modules <project folder> [--depth 2] [--max 24]  |  routes <project folder>  |  tables <schema.sql | app.sqlite | project folder>  |  function <file.py> <name>

Prints the diagram and what it left out. Names are the code's own: change the labels into the reader's words, keep the arrows. Then flowchart/check.
"""
from __future__ import annotations

import ast
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

OUT = {"node_modules", ".venv", "venv", "dist", "build", ".git", "vendor", "__pycache__", ".next", "coverage", "target", "tests", "test", "__tests__"}


def files(root: Path, pattern: str):
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if f.is_file() and re.search(pattern, f.name) and not any(p in OUT or p.startswith(".") for p in rel.parts[:-1]) and f.stat().st_size < 1_500_000:
            yield rel, f.read_text(encoding="utf-8", errors="replace")


def nid(s: str) -> str:
    return "n_" + re.sub(r"\W+", "_", s)


def lab(s: str) -> str:
    return s.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")


def modules(root: Path, o: dict) -> str:
    depth, most = int(o.get("depth", 2)), int(o.get("max", 24))
    src = dict(files(root, r"\.(py|[cm]?[jt]sx?|vue|svelte)$"))
    known = {r.with_suffix("").as_posix(): r for r in src}
    group = lambda r: "/".join(r.parts[:-1][:depth]) or r.stem  # noqa: E731
    edges: Counter = Counter()
    size = Counter(group(r) for r in src)
    for r, text in src.items():
        aims = []
        if r.suffix == ".py":
            for m in re.finditer(r"(?m)^\s*(?:from\s+(\.*)([\w.]*)\s+import\s+([\w, ()\n]+?)(?:$|#)|import\s+([\w.]+))", text):
                dots, mod, names = len(m[1] or ""), (m[2] or m[4] or "").replace(".", "/"), [x.strip(" ()\n") for x in (m[3] or "").split(",")]
                base = "/".join(r.parts[:-1][:len(r.parts) - dots]) if dots else ""
                aims += [f"{base}/{mod}".strip("/"), *(f"{base}/{mod}/{n}".replace("//", "/").strip("/") for n in names)]
        else:
            for m in re.finditer(r"(?:from|import|require\()\s*[\"'](\.[^\"']+)[\"']", text):
                parts = list(r.parts[:-1])
                for p in m[1].split("/"):
                    parts = parts[:-1] if p == ".." else parts if p == "." else [*parts, p]
                j = "/".join(parts)
                aims += [re.sub(r"\.([cm]?[jt]sx?|vue|svelte)$", "", j), j + "/index"]
        for a in aims:
            hit = known.get(a) or known.get(a + "/__init__") or next((known[k] for k in known if a and not a.startswith(".") and k.endswith("/" + a)), None)
            if hit and group(hit) != group(r):
                edges[group(r), group(hit)] += 1
    keep = {g for g, _ in Counter({g: sum(n for e, n in edges.items() if g in e) + size[g] / 100 for g in size}).most_common(most)}
    out = ["flowchart LR"] + [f'  {nid(g)}["{lab(g)}<br/>{size[g]} file{"s" * (size[g] > 1)}"]' for g in sorted(keep)]
    big = max(edges.values(), default=1)
    for (a, b), n in edges.most_common():
        if a in keep and b in keep:
            out.append(f"  {nid(a)} {'==>' if n > big / 3 and n > 2 else '-->'} {nid(b)}")
    rounds = [f"{a} <-> {b}" for a, b in edges if a < b and (b, a) in edges and {a, b} <= keep]
    rest = [g for g, _ in size.most_common() if g not in keep]
    note = [f"left out ({len(rest)}): {', '.join(rest[:12])}{' ...' * (len(rest) > 12)}"] if rest else []
    return "\n".join(out) + "\n%% " + "; ".join(note + ([f"use each other: {', '.join(rounds)}"] if rounds else ["no two parts use each other"]))


def routes(root: Path, _o: dict) -> str:
    pats = [r"@\w+\.(get|post|put|patch|delete|route|websocket)\(\s*[\"']([^\"']+)", r"\b(?:app|router|server|fastify|r)\.(get|post|put|patch|delete|all)\(\s*[\"'`](/[^\"'`]*)", r"Route::(get|post|put|patch|delete|any)\(\s*[\"']([^\"']+)", r"@(Get|Post|Put|Patch|Delete|Request)Mapping\(\s*(?:value\s*=\s*)?[\"']([^\"']+)", r"\b(path|re_path)\(\s*r?[\"']([^\"']*)"]
    by: dict[str, list] = defaultdict(list)
    for r, text in files(root, r"\.(py|[cm]?[jt]s|php|java|kt|rb)$"):
        for p in pats:
            for m in re.finditer(p, text):
                by[r.as_posix()].append((m[1].upper(), m[2] or "/"))
    if not by:
        raise SystemExit("no web addresses found")
    out = ["flowchart LR", '  web(["Request"])']
    for k, (f, rs) in enumerate(sorted(by.items(), key=lambda x: -len(x[1]))[:10]):
        out.append(f'  subgraph g{k}["{lab(f)}"]')
        out += [f'    r{k}_{i}["{m} {lab(p)}"]' for i, (m, p) in enumerate(rs[:12])] + ([f'    r{k}_x["... {len(rs) - 12} more"]'] if len(rs) > 12 else []) + ["  end", f"  web --> g{k}"]
    return "\n".join(out) + f"\n%% {sum(map(len, by.values()))} addresses in {len(by)} files"


def tables(src: Path, _o: dict) -> str:
    sql = ""
    if src.is_dir():
        sql = "\n".join(t for _, t in files(src, r"\.sql$"))
        if not sql:
            sql = "\n".join(t for _, t in files(src, r"\.(py|[jt]s|php)$") if re.search(r"CREATE TABLE", t, re.I))
    elif src.read_bytes()[:15] == b"SQLite format 3":
        db = sqlite3.connect(f"file:{src.resolve().as_posix()}?mode=ro", uri=True)
        sql = ";\n".join(r[0] for r in db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'") if r[0]) + ";"
        db.close()
    else:
        sql = src.read_text(encoding="utf-8", errors="replace")
    out, links = ["erDiagram"], []
    q = r"[`\"\[]?([\w.]+)[`\"\]]?"
    for m in re.finditer(rf"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?{q}\s*\(", sql, re.I):
        i, deep, start = m.end(), 1, m.end()
        while i < len(sql) and deep:
            deep += {"(": 1, ")": -1}.get(sql[i], 0)
            i += 1
        t, rows = m[1].split(".")[-1], []
        for part in re.split(r",(?![^(]*\))", re.sub(r"--[^\n]*", "", sql[start:i - 1])):
            part = " ".join(part.split())
            if f := re.search(rf"(?:FOREIGN KEY\s*\(\s*{q}\s*\)\s*)?REFERENCES\s+{q}", part, re.I):
                links.append((f[2].split(".")[-1], t, f[1] or re.match(q, part)[1]))
            if re.match(r"(?i)(primary|foreign|unique|key|index|constraint|check|fulltext)\b", part) or not (c := re.match(rf"{q}\s*([A-Za-z]*)", part)):
                continue
            key = " PK" if re.search(r"primary key", part, re.I) else " FK" if re.search(r"references", part, re.I) else " UK" if re.search(r"\bunique\b", part, re.I) else ""
            rows.append(f"    {(c[2] or 'any').lower()} {c[1]}{key}")
        out += [f"  {t} {{", *rows[:20], "  }"]
    if len(out) == 1:
        raise SystemExit("no CREATE TABLE found")
    return "\n".join(out + [f'  {a} ||--o{{ {b} : "{c}"' for a, b, c in dict.fromkeys(links)])


def function(path: str, name: str) -> str:
    fn = next((n for n in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name), None)
    if not fn:
        raise SystemExit(f"no function {name} in {path}")
    out, k = ["flowchart TD", f'  S(["{name}"])'], [0]

    def node(shape: str, text: str) -> str:
        k[0] += 1
        text = lab(text if len(text) < 60 else text[:57] + "...")
        out.append(f"  a{k[0]}" + {"box": f'["{text}"]', "ask": f'{{"{text}"}}', "end": f'(["{text}"])'}[shape])
        return f"a{k[0]}"

    def join(ends, to):
        for e, say in ends:
            out.append(f"  {e} -->{f'|{say}|' if say else ''} {to}")

    def walk(body, ends, loop=None):
        plain: list[str] = []

        def flush():
            nonlocal ends, plain
            if plain and ends:
                n = node("box", plain[0] if len(plain) == 1 else f"{plain[0]} ... {len(plain) - 1} more")
                join(ends, n)
                ends = [(n, "")]
            plain = []
        for s in body:
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant):
                continue
            if isinstance(s, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith, ast.Return, ast.Raise, ast.Continue, ast.Break)):
                flush()
            if not ends:
                break
            if isinstance(s, ast.If):
                q = node("ask", ast.unparse(s.test) + "?")
                join(ends, q)
                ends = walk(s.body, [(q, "yes")], loop) + (walk(s.orelse, [(q, "no")], loop) if s.orelse else [(q, "no")])
            elif isinstance(s, (ast.For, ast.AsyncFor, ast.While)):
                q = node("ask", f"another {ast.unparse(s.target)} in {ast.unparse(s.iter)}?" if not isinstance(s, ast.While) else ast.unparse(s.test) + "?")
                join(ends, q)
                brk: list = []
                join(walk(s.body, [(q, "yes")], (q, brk)), q)
                ends = [(q, "no"), *brk]
            elif isinstance(s, ast.Try):
                first = k[0] + 1
                done = walk(s.body + s.orelse, ends, loop)
                for h in s.handlers:
                    done += walk(h.body, [(f"a{first}" if k[0] >= first else ends[0][0], ast.unparse(h.type).replace("|", "/") if h.type else "error")], loop)
                ends = walk(s.finalbody, done, loop) if s.finalbody else done
            elif isinstance(s, (ast.With, ast.AsyncWith)):
                ends = walk(s.body, ends, loop)
            elif isinstance(s, (ast.Return, ast.Raise)):
                join(ends, node("end", ast.unparse(s)))
                ends = []
            elif isinstance(s, ast.Continue) and loop:
                join(ends, loop[0])
                ends = []
            elif isinstance(s, ast.Break) and loop:
                loop[1].extend(ends)
                ends = []
            else:
                plain.append(ast.unparse(s).split("\n")[0])
        flush()
        return ends
    left = walk(fn.body, [("S", "")])
    if left:
        join(left, node("end", "done"))
    return "\n".join(out)


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2 or plain[0] not in ("modules", "routes", "tables", "function") or (plain[0] == "function" and len(plain) < 3):
        print(__doc__)
        raise SystemExit(2)
    if not Path(plain[1]).exists():
        raise SystemExit(f"{plain[1]} is not there")
    print(function(plain[1], plain[2]) if plain[0] == "function" else {"modules": modules, "routes": routes, "tables": tables}[plain[0]](Path(plain[1]), o))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
