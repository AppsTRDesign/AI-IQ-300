import json
import re
import sys
from collections import Counter

LINE = re.compile(r'^(\d{4}-\d{2}-\d{2}) (\d{2}):\d{2}:\d{2} \[(INFO|WARN|ERROR)\] (\S+) (\S+) (\S+) (\d{3}) (\d+)ms(?: msg="([^"]*)")?\s*$')


def parse(text):
    total = skipped = 0
    levels, ips, hours = Counter(), Counter(), Counter()
    errors = set()
    slow = None
    for line in text.splitlines():
        m = LINE.match(line)
        if not m:
            skipped += 1
            continue
        day, hour, level, ip, _method, path, _status, ms, msg = m.groups()
        total += 1
        levels[level] += 1
        ips[ip] += 1
        hours[f"{day} {hour}"] += 1
        if level == "ERROR" and msg:
            errors.add(msg)
        if slow is None or int(ms) > slow["ms"]:
            slow = {"path": path, "ms": int(ms)}
    top = sorted(ips.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return {"total": total, "skipped": skipped,
            "by_level": {k: levels.get(k, 0) for k in ("INFO", "WARN", "ERROR")},
            "top_ips": [[ip, n] for ip, n in top], "errors": sorted(errors),
            "per_hour": dict(sorted(hours.items())), "slowest": slow}


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "logs/app.log"
    dst = sys.argv[2] if len(sys.argv) > 2 else "summary.json"
    with open(src, encoding="utf-8") as f:
        result = parse(f.read())
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
