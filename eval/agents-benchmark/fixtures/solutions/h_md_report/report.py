import json
import sys


def main(src="data/temps.json", dst="report.md"):
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    by, hot = {}, None
    for r in data:
        t = r.get("temp_c")
        if t is None:
            continue
        by.setdefault(r["city"], []).append(t)
        if hot is None or t > hot[2]:
            hot = (r["city"], r["date"], t)
    lines = ["# Temperature report", "", "| City | Min | Max | Avg |", "|---|---|---|---|"]
    for c in sorted(by):
        v = by[c]
        lines.append(f"| {c} | {min(v):.1f} | {max(v):.1f} | {sum(v) / len(v):.1f} |")
    if hot:
        lines += ["", f"Hottest: {hot[0]} on {hot[1]} ({hot[2]:.1f} °C)"]
    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
