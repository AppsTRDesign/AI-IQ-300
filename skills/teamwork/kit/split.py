"""A cut of the work checked before it is handed out: files written twice, parts that wait in a circle, names used by one and defined by nobody, what runs at the same time.
Usage: <parts.json> [project folder]     (the same list the team call takes: [{"title", "task", "files": [...], "after": [...]}], or {"parts": [...], "shared": "..."})

files: "path" or {"path": "gives"}. Prints the rounds in which the parts run, the longest chain, and what to put right.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402


def main(argv: list[str]) -> None:
    plain, _ = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    d = json.loads(Path(plain[0]).read_text(encoding="utf-8-sig"))
    parts = d.get("parts") or d.get("tasks") if isinstance(d, dict) else d
    shared = d.get("shared", "") if isinstance(d, dict) else ""
    root = Path(plain[1]) if len(plain) > 1 else None
    aslist = lambda v: [x.strip() for x in v.split(",") if x.strip()] if isinstance(v, str) else list(v or [])  # noqa: E731
    say, by, owner = [], {}, defaultdict(list)
    for i, p in enumerate(parts, 1):
        t = p.get("title") or p.get("name") or f"part {i}"
        if t in by:
            say.append(f'two parts are called "{t}"')
        files = [f if isinstance(f, str) else f.get("path") or next(iter(f)) for f in ([{k: v} for k, v in p["files"].items()] if isinstance(p.get("files"), dict) else aslist(p.get("files")))]
        files = [re.split(r"\s+[-:(–]", f)[0].strip().replace("\\", "/").removeprefix("./") for f in files]
        by[t] = {"task": str(p.get("task", "")), "files": files, "after": aslist(p.get("after")), "role": p.get("role", "")}
        for f in files:
            owner[f.lower()].append(t)
    for f, who in owner.items():
        if len(set(who)) > 1:
            say.append(f"{f} is written by {' and '.join(dict.fromkeys(who))}: one owner, the others tell it what they need")
    for t, p in by.items():
        for a in p["after"]:
            if a not in by:
                say.append(f'"{t}" waits for "{a}", which is no part')
        if not p["files"] and p["role"] not in ("reviewer", "researcher", "tester"):
            say.append(f'"{t}" names no files: nobody knows what it leaves')
        if len(p["task"]) < 40:
            say.append(f'"{t}": the task is {len(p["task"])} characters; goal, limits, what must not be touched')
        for f in re.findall(r"[\w./-]+\.(?:py|jsx?|tsx?|css|html|json|sql|php|dart|kt|swift|go|rs|md)\b", p["task"]):
            who = next((w for k, w in owner.items() if k == f.lower() or k.endswith("/" + f.lower())), [])
            if who and t not in who and who[0] not in p["after"] and f not in shared:
                say.append(f'"{t}" speaks of {f}, which "{who[0]}" writes: after=["{who[0]}"], or its names in shared')
            elif not who and root and not any(root.rglob(Path(f).name)):
                say.append(f'"{t}" speaks of {f}, which is nowhere and nobody writes')
    rounds, done = [], set()
    while len(done) < len(by):
        now = [t for t, p in by.items() if t not in done and all(a in done or a not in by for a in p["after"])]
        if not now:
            say.append("these wait for each other in a circle: " + ", ".join(t for t in by if t not in done))
            break
        rounds.append(now)
        done |= set(now)
    if len(by) > 6:
        say.append(f"{len(by)} parts: more than 6 costs more in joining than it saves")
    if len(by) > 1 and len(rounds) == len(by):
        say.append("every part waits for the one before: no team, do it alone")
    if len(by) > 1 and not shared:
        say.append("no shared text: names, fields, routes, colours that more than one part uses")
    for i, r in enumerate(rounds, 1):
        print(f"round {i}: " + " | ".join(f"{t} ({len(by[t]['files'])} files)" for t in r))
    print("\nPUT RIGHT\n- " + "\n- ".join(dict.fromkeys(say)) if say else "\nit can be handed out")
    raise SystemExit(1 if say else 0)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
