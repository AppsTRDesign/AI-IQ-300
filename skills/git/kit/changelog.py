"""Release notes from the commits between two versions, grouped by what they did, and the next version number they ask for.
Usage: <project folder> [--from v1.2.0] [--to HEAD] [--out NOTES.md] [--new 1.3.0]

Without --from: since the last tag. feat / add -> new, fix -> repaired, breaking ("!" or BREAKING CHANGE) -> a new main number. Commits that only touch
tests, tools or texts stand at the end. The notes are the raw material: rewrite each line as what a user notices.
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402
from state import git  # noqa: E402

GROUPS = [("Breaking", None), ("New", r"^(feat|feature|add(ed|s)?|new|ekle\w*|yeni)\b"), ("Repaired", r"^(fix(ed|es)?|bug\w*|hotfix|repair\w*|düzelt\w*|gider\w*)\b"), ("Faster", r"^(perf|speed\w*|optimi\w*|hızlan\w*)\b"),
          ("Security", r"^(sec(urity)?|güvenlik)\b"), ("Changed", r"^(refactor|change[ds]?|update[ds]?|improve[ds]?|remove[ds]?|değiş\w*|güncel\w*|kaldır\w*)\b"), ("Behind the scenes", r"^(chore|docs?|test\w*|ci|build|style|deps?|bump|merge)\b")]


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    d, to = Path(plain[0]), o.get("to", "HEAD")
    git(d, "rev-parse", "--show-toplevel", check=True)
    last = o.get("from") or git(d, "describe", "--tags", "--abbrev=0", to) or ""
    log = git(d, "log", "--no-merges", "--format=%h%x1f%s%x1f%b%x1e", f"{last}..{to}" if last else to, check=True)
    rows: dict[str, list[str]] = {g: [] for g, _ in GROUPS} | {"Other": []}
    for c in filter(str.strip, log.split("\x1e")):
        h, s, b = (c.strip("\n").split("\x1f") + ["", ""])[:3]
        kind = re.match(r"(\w+)(\([^)]*\))?(!)?:\s*(.+)", s)
        text = f"{kind[2][1:-1]}: {kind[4]}" if kind and kind[2] else kind[4] if kind else s
        g = "Breaking" if (kind and kind[3]) or "BREAKING CHANGE" in b else next((g for g, p in GROUPS if p and re.search(p, s, re.I)), "Other")
        rows[g].append(f"- {text[:1].upper() + text[1:]} ({h})")
    n = sum(map(len, rows.values()))
    if not n:
        raise SystemExit(f"no commits since {last}")
    new = o.get("new", "")
    if not new and (m := re.search(r"(\d+)\.(\d+)\.(\d+)", last)):
        a, b, c = map(int, m.groups())
        new = f"{a + 1}.0.0" if rows["Breaking"] and a else f"{a}.{b + 1}.0" if rows["Breaking"] or rows["New"] else f"{a}.{b}.{c + 1}"
    text = f"## {new or 'Unreleased'} - {date.today()}\n\n" + "\n\n".join(f"### {g}\n" + "\n".join(v) for g, v in rows.items() if v) + "\n"
    if o.get("out"):
        Path(o["out"]).write_text(text, encoding="utf-8")
        print(f"written: {o['out']}")
    print(text + f"\n{n} commits since {last or 'the beginning'}" + (f"; version asked for: {new}" if new else ""))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
