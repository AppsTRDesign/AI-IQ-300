"""The errors in a log, each kind once: how often, first and last time, where in the project's own code; instead of thousands of lines.
Usage: <file.log | folder> [more ...] [--since "2027-01-15 14:00"] [--top 12] [--grep word]

Reads server, PHP, Python, Node, Java, nginx / Apache and database logs, the newest 40 MB of each, .gz too. Numbers, ids and addresses are taken out to see which
errors are the same. For web server logs also: which addresses answer 5xx and 404 most.
"""
from __future__ import annotations

import gzip
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

BAD = re.compile(r"\b(fatal|panic|critical|crit|emerg|alert|error|exception|traceback|unhandled|uncaught|denied|refused|timed? ?out|failed|cannot|segfault|killed|ECONN\w+|EADDR\w+|ENOENT|OutOfMemory|out of memory)\b|\w+(Error|Exception)\b", re.I)
CALM = re.compile(r"\b(0 errors?|no errors?|error_log|errors?=0|failed=0|DEBUG|TRACE)\b", re.I)
WHEN = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d)?|\d\d/\w{3}/\d{4}:\d\d:\d\d:\d\d|\w{3} [ \d]\d \d\d:\d\d:\d\d(?: \d{4})?|\d\d-\w{3}-\d{4} \d\d:\d\d:\d\d")
WEB = re.compile(r"\"(GET|POST|PUT|PATCH|DELETE|HEAD) (\S+)[^\"]*\" (\d{3}) ")
FRAME = re.compile(r"(?:File \"([^\"]+)\", line (\d+)|\(?((?:[A-Za-z]:)?[^\s():]+\.(?:js|ts|tsx|mjs|php|rb|go|java|kt|py)):(\d+)|in (\S+\.php) on line (\d+))")


def same(s: str) -> str:
    s = WHEN.sub("", s)
    s = re.sub(r"0x[0-9a-f]+|\b[0-9a-f]{8}-[0-9a-f-]{27}\b|\b[0-9a-f]{16,}\b|\b\d+(\.\d+)*\b", "#", s, flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"^[\s\[\]#:.,+Z-]+", "", s)).strip()[:180]


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    files = []
    for x in map(Path, plain):
        files += sorted((f for f in x.rglob("*") if re.search(r"\.(log|err|out)(\.\d+)?(\.gz)?$", f.name)), key=lambda f: -f.stat().st_mtime)[:12] if x.is_dir() else [x]
    if not files:
        raise SystemExit("no log files there")
    kinds: dict[str, dict] = {}
    web = Counter()
    for f in files:
        if not f.is_file():
            raise SystemExit(f"{f} is not there")
        raw = gzip.open(f).read() if f.suffix == ".gz" else (h := open(f, "rb"), h.seek(max(0, f.stat().st_size - (40 << 20))), h.read(), h.close())[2]
        cur, now, trace = None, "", False
        for ln in raw.decode("utf-8", "replace").splitlines():
            if m := WHEN.search(ln[:80]):
                now = m[0]
                cur = None
            if o.get("since") and now[:4].isdigit() and now.replace("T", " ") < o["since"]:
                continue
            if m := WEB.search(ln):
                web[m[3], m[2].split("?")[0]] += m[3][0] in "45"
                continue
            if cur and (m := FRAME.search(ln)):
                p, n = next((a, b) for a, b in ((m[1], m[2]), (m[3], m[4]), (m[5], m[6])) if a)
                if not re.search(r"node_modules|site-packages|[\\/]lib[\\/]python|node:|vendor[\\/]|<frozen", p):
                    cur["at"] = f"{p}:{n}"
            if ln.startswith("Traceback"):
                trace, cur = True, {"at": ""}
                continue
            if trace and re.match(r"\S", ln) and not ln.startswith("File"):
                k, trace, at = same(ln), False, (cur or {}).get("at", "")
            elif trace or not BAD.search(ln) or CALM.search(ln) or re.match(r"\s+at |\s+File ", ln):
                continue
            else:
                k, at = same(ln), ""
            if o.get("grep") and o["grep"].lower() not in ln.lower():
                continue
            cur = kinds.setdefault(k, {"n": 0, "first": now, "text": ln.strip()[:220], "at": at, "file": f.name})
            cur["n"] += 1
            cur["last"] = now
            cur["at"] = at or cur["at"]
            if m := FRAME.search(ln):
                cur["at"] = cur["at"] or f"{m[1] or m[3] or m[5]}:{m[2] or m[4] or m[6]}"
    print(f"{len(files)} files; {sum(k['n'] for k in kinds.values())} error lines of {len(kinds)} kinds")
    for v in sorted(kinds.values(), key=lambda v: (v.get("last", ""), v["n"]), reverse=True)[:int(o.get("top", 12))]:
        print(f"\n{v['n']}x  {v['text']}\n    {v['file']}" + (f", {v['first']} to {v['last']}" if v["first"] != v["last"] else f", {v['last']}" if v["last"] else "") + (f"\n    in {v['at']}" if v["at"] else ""))
    if bad := [(k, n) for k, n in web.most_common(12) if n]:
        print("\nweb addresses with errors\n" + "\n".join(f"{n:>6}x {s}  {p[:100]}" for (s, p), n in bad))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
