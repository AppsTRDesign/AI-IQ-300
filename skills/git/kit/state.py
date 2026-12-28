"""Where a repository stands, in one look: branch and its remote, what is changed, unpushed, stashed or half done, last commits, and what must not be committed.
Usage: <project folder> [--log 8]

Reads only. Says what would go wrong with a commit now: conflict marks, keys, files over 5 MB, build folders that are not ignored, a detached head,
a merge or rebase that was left in the middle, a branch behind its remote.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

JUNK = re.compile(r"(^|/)(node_modules|\.venv|venv|__pycache__|dist|build|\.next|\.gradle|\.idea|\.DS_Store|Thumbs\.db|.*\.(log|pyc|sqlite3?|db|key|pem|p12|jks))(/|$)|(^|/)\.env(\.(?!example|sample|template)\w+)?$")


def git(d: Path, *a: str, check: bool = False) -> str:
    r = subprocess.run(["git", "-c", "core.quotepath=false", *a], cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise SystemExit(r.stderr.strip() or f"git {a[0]} failed")
    return r.stdout.rstrip("\n") if not r.returncode else ""


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    d = Path(plain[0])
    top = git(d, "rev-parse", "--show-toplevel", check=True)
    gd = Path(git(d, "rev-parse", "--absolute-git-dir"))
    branch, warn = git(d, "branch", "--show-current"), []
    print(f"{top}  on {branch or 'NO BRANCH (detached head)'}" + (f"  remote {r}" if (r := re.sub(r"//[^@/]+@", "//", git(d, "remote", "get-url", "origin"))) else "  no remote"))
    if not branch:
        warn.append("detached head: a commit here belongs to no branch; git switch -c <name> first")
    up = git(d, "rev-parse", "--abbrev-ref", "@{u}")
    if up:
        behind, ahead = (git(d, "rev-list", "--left-right", "--count", f"{up}...HEAD") or "0 0").split()
        print(f"against {up}: {ahead} to push, {behind} to pull (as of the last fetch)")
        if int(behind):
            warn.append(f"{behind} commits behind {up}: pull or rebase before pushing")
    elif branch:
        print("this branch was never pushed" if r else "")
    for f, say in (("MERGE_HEAD", "a merge"), ("rebase-merge", "a rebase"), ("rebase-apply", "a rebase"), ("CHERRY_PICK_HEAD", "a cherry-pick"), ("BISECT_LOG", "a bisect")):
        if (gd / f).exists():
            warn.append(f"{say} is half done: finish it or abort it")
    rows = [(x[:2], x[3:]) for x in git(d, "status", "--porcelain", "-uall").splitlines()]
    kinds = {"staged": [p for s, p in rows if s[0] not in " ?U"], "changed": [p for s, p in rows if s[1] in "MD"], "new": [p for s, p in rows if s == "??"], "conflict": [p for s, p in rows if "U" in s or s in ("AA", "DD")]}
    for k, v in kinds.items():
        if v:
            print(f"{k} ({len(v)}): " + ", ".join(v[:12]) + (" ..." if len(v) > 12 else ""))
    if not rows:
        print("nothing changed")
    if kinds["conflict"]:
        warn.append("conflicts to solve: " + ", ".join(kinds["conflict"][:8]))
    if stat := git(d, "diff", "HEAD", "--shortstat"):
        print(stat.strip())
    going = [p.split(" -> ")[-1].strip('"') for _, p in rows]
    if bad := [p for p in going if JUNK.search(p)]:
        warn.append(f"does not belong in git ({len(bad)}): " + ", ".join(bad[:6]) + "; put it into .gitignore")
    for p in going:
        f = Path(top) / p
        if f.is_file() and not JUNK.search(p):
            if f.stat().st_size > 5_000_000:
                warn.append(f"{p}: {f.stat().st_size // 1_000_000} MB, stays in the history for ever")
            elif f.stat().st_size < 1_000_000 and re.search(rb"(?m)^(<{7} |>{7} )", f.read_bytes()):
                warn.append(f"{p}: conflict marks inside")
    if s := git(d, "stash", "list"):
        print(f"stashed: {len(s.splitlines())} ({s.splitlines()[0]})")
    print("\n" + (git(d, "log", f"-{o.get('log', '8')}", "--format=%h %ad %an: %s", "--date=short") or "no commit yet"))
    if warn:
        print("\nLOOK FIRST\n- " + "\n- ".join(warn))
    print("\nkeys in what is staged: security/leaks <folder> --staged")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
