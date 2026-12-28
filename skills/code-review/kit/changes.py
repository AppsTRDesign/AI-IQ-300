"""The changes under review laid out by risk: which files, which functions, who else uses them, whether tests came along, and what in the new lines is suspicious.
Usage: <project folder> [--base main] [--staged] [--max 25]

Without --base: what is not committed yet, else the last commit. The order is the order to read in: the most used and most delicate (sign-in, money,
rights, data changes) first. It says where to look, not what is wrong.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

DELICATE = re.compile(r"(auth|login|session|token|passw|payment|billing|price|invoice|permission|role|admin|migrat|schema|delete|upload|crypt|webhook|config|deploy|\.sql$|lock)", re.I)
TEST = re.compile(r"(^|/)(tests?|spec|__tests__)/|(\.|_)(test|spec)\.|(^|/)test_", re.I)
NAME = re.compile(r"^\s*(?:export\s+|public\s+|private\s+|protected\s+|static\s+|async\s+|default\s+)*(?:def|function|class|func|fn|interface|fun)\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w+)|^\s*(?:export\s+)?const\s+([A-Za-z_]\w+)\s*=\s*(?:async\s*)?\(")
ODD = [(r"\b(console\.log|print_r|var_dump|dd|debugger|breakpoint)\b\s*\(?", "left from trying things out"), (r"\b(TODO|FIXME|XXX|HACK)\b", "a note that something is open"), (r"except\s*(Exception)?\s*:\s*(pass)?\s*$|catch\s*(\([^)]*\))?\s*\{\s*\}", "an error swallowed"),
       (r"@ts-ignore|eslint-disable|# noqa|# type: ignore|@SuppressWarnings", "a checker silenced"), (r"\b(it|test|describe)\.(only|skip)\b|@pytest\.mark\.skip", "a test left out"), (r"(password|secret|api_?key|token)\s*[:=]\s*[\"'][^\"'\s]{8,}", "a secret in the code?"),
       (r"localhost|127\.0\.0\.1", "an address of this computer"), (r"\bsleep\(", "waiting instead of knowing"), (r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false", "certificate check off")]


def git(d: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "core.quotepath=false", *a], cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(r.stderr.strip() or "git failed")
    return r.stdout


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    d = Path(git(Path(plain[0]), "rev-parse", "--show-toplevel").strip())
    what = ["--cached"] if "staged" in o else [f"{o['base']}...HEAD"] if o.get("base") else ["HEAD"]
    diff = git(d, "diff", "-U0", "--no-color", *what)
    if not diff.strip() and what == ["HEAD"] and not git(d, "ls-files", "--others", "--exclude-standard").strip():
        what = ["HEAD~1", "HEAD"]
        diff = git(d, "diff", "-U0", "--no-color", *what)
    new = [] if o.get("base") or "staged" in o or what[0] != "HEAD" else git(d, "ls-files", "--others", "--exclude-standard").splitlines()
    files: dict[str, dict] = {}
    cur, line = None, 0
    for x in diff.splitlines():
        if x.startswith("+++ "):
            cur = files.setdefault(x[6:], {"add": [], "gone": 0, "names": set()}) if x != "+++ /dev/null" else None
        elif x.startswith("--- ") and x != "--- /dev/null":
            old = x[6:]
        elif x.startswith("@@") and cur is not None:
            line = int(re.search(r"\+(\d+)", x)[1])
            tail = x.split("@@")[-1]
            if m := NAME.search(tail):
                cur["names"].add(m[1] or m[2])
        elif x.startswith("+") and cur is not None:
            cur["add"].append((line, x[1:]))
            line += 1
        elif x.startswith("-") and not x.startswith("---"):
            (cur if cur is not None else files.setdefault(f"{old} (deleted)", {"add": [], "gone": 0, "names": set()}))["gone"] += 1
    for f in new:
        p = d / f
        if p.is_file() and p.stat().st_size < 400_000:
            files[f] = {"add": list(enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1)), "gone": 0, "names": set(), "new": True}
    if not files:
        raise SystemExit("no changes")
    rows, odd = [], []
    for f, c in files.items():
        for n, t in c["add"]:
            if m := NAME.search(t):
                c["names"].add(m[1] or m[2])
            if not TEST.search(f) and re.search(r"\.(py|[cm]?[jt]sx?|php|go|rs|java|kt|cs|rb|dart|vue|svelte|swift)$", f):
                odd += [f"{f}:{n} {say}: {t.strip()[:100]}" for p, say in ODD if re.search(p, t, re.I)]
        users = set()
        for name in [x for x in c["names"] if len(x) > 3 and x not in ("main", "setup", "init", "render", "constructor")][:12]:
            r = subprocess.run(["git", "grep", "-lwF", name], cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            users |= {u for u in r.splitlines() if u != f and not TEST.search(u)}
        size = len(c["add"]) + c["gone"]
        rows.append((bool(DELICATE.search(f)) * 40 + min(30, len(users) * 3) + min(30, size // 10), f, c, users))
    rows.sort(key=lambda r: -r[0])
    code = [r for r in rows if not TEST.search(r[1])]
    tests = [r[1] for r in rows if TEST.search(r[1])]
    print(f"{' '.join(what)}: {len(files)} files, +{sum(len(c['add']) for c in files.values())} -{sum(c['gone'] for c in files.values())}\n\nREAD IN THIS ORDER")
    for _, f, c, users in code[:int(o.get("max", 25))]:
        print(f"- {f} +{len(c['add'])} -{c['gone']}" + (" new" if c.get("new") else "") + (" DELICATE" if DELICATE.search(f) else "") + (f"\n    {', '.join(sorted(c['names'])[:8])}" if c["names"] else "") + (f"\n    used in {len(users)}: {', '.join(sorted(users)[:5])}" if users else ""))
    print(f"\ntests in this change: {', '.join(tests[:8]) or 'NONE'}")
    if odd:
        print(f"\nLOOK AT ({len(odd)})\n- " + "\n- ".join(odd[:30]))
    if sum(len(c["add"]) for _, _, c, _ in code) > 600:
        print("\nover 600 new lines: review it in parts, one subject at a time")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
