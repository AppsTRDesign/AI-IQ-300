"""A plan worked out: order, what runs side by side, start and end days, the longest chain, who has too much; as table, Gantt page or Mermaid.
Usage: <steps.csv> [--from 2027-01-04] [--out plan.html|plan.md|plan.csv] [--holidays 2027-01-01,2027-04-23] [--people "Ada=5,Can=2.5"] [--lang tr]

steps.csv: step,days,after,who (days: 3, 0.5 or 2-3-6 = best, likely, worst; after: names of steps with ;). Weekends are left out. --people: working days a week each.
"""
from __future__ import annotations

import csv
import html
import io
import math
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills" / "_lib"))
import webkit as wk  # noqa: E402


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    t = Path(plain[0]).read_text(encoding="utf-8-sig")
    rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(t))]
    if not rows or not {"step", "days"} <= set(rows[0]):
        raise SystemExit("columns: step,days,after,who")
    pace = {k.strip(): float(v) / 5 for k, _, v in (x.partition("=") for x in o.get("people", "").split(",") if "=" in x)}
    s: dict[str, dict] = {}
    for r in rows:
        n = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", r["days"])]
        if not n:
            raise SystemExit(f"{r['step']}: how many days?")
        mid = (n[0] + 4 * n[1] + n[2]) / 6 if len(n) == 3 else sum(n) / len(n)
        s[r["step"]] = {"d": mid / pace.get(r.get("who", ""), 1), "sd": (n[2] - n[0]) / 6 if len(n) == 3 else 0, "after": [x.strip() for x in r.get("after", "").split(";") if x.strip()], "who": r.get("who", "")}
    for k, x in s.items():
        if bad := [a for a in x["after"] if a not in s]:
            raise SystemExit(f'"{k}" waits for "{bad[0]}", which is no step')
    order: list[str] = []
    while len(order) < len(s):
        now = [k for k in s if k not in order and all(a in order for a in s[k]["after"])]
        if not now:
            raise SystemExit("these wait for each other in a circle: " + ", ".join(k for k in s if k not in order))
        order += now
    for k in order:
        s[k]["a"] = max((s[a]["b"] for a in s[k]["after"]), default=0.0)
        s[k]["b"] = s[k]["a"] + s[k]["d"]
    free = {k: v["b"] for k, v in s.items()}
    end = max(free.values())
    late: dict[str, float] = {}
    for k in reversed(order):
        late[k] = min((late[j] - s[j]["d"] for j in s if k in s[j]["after"]), default=end)
        s[k]["room"] = late[k] - s[k]["b"]
    chain = [k for k in order if s[k]["room"] < 1e-6]
    # one person does one thing at a time: the step with less room goes first
    busy, done = defaultdict(float), set()
    while len(done) < len(s):
        k = min((k for k in s if k not in done and all(a in done for a in s[k]["after"])), key=lambda k: (max([busy[s[k]["who"]] if s[k]["who"] else 0, *(s[a]["y"] for a in s[k]["after"])]), late[k]))
        x = s[k]
        x["x"] = max([busy[x["who"]] if x["who"] else 0, *(s[a]["y"] for a in x["after"])])
        x["y"] = x["x"] + x["d"]
        if x["who"]:
            busy[x["who"]] = x["y"]
        done.add(k)
    total = max(x["y"] for x in s.values())
    off = {date.fromisoformat(x) for x in o.get("holidays", "").split(",") if x}
    days, d = [], date.fromisoformat(o.get("from", date.today().isoformat()))
    while len(days) < math.ceil(total) + 1:
        if d.weekday() < 5 and d not in off:
            days.append(d)
        d += timedelta(1)
    when = lambda v, last=False: days[max(0, math.ceil(v - 1e-9) - 1) if last else min(int(v + 1e-9), len(days) - 1)]  # noqa: E731
    order.sort(key=lambda k: (s[k]["x"], s[k]["y"]))
    print("| Step | Who | Days | Start | End | Room |\n|---|---|---|---|---|---|")
    for k in order:
        x = s[k]
        print(f"| {k}{' *' if k in chain else ''} | {x['who']} | {x['d']:.1f} | {when(x['x'])} | {when(x['y'], True)} | {x['room']:.1f} |")
    sd = math.sqrt(sum(s[k]["sd"] ** 2 for k in chain))
    print(f"\n{total:.1f} working days, ready {when(total, True)}" + (f"; safely (9 of 10): {total + 1.28 * sd:.0f} days" if sd else "") + f"\n* the longest chain ({end:.1f} days): {' -> '.join(chain)}. A day lost there is a day lost at the end.")
    if total > end + .05:
        print(f"{total - end:.1f} days longer than the chain because one person cannot do two things at once: " + ", ".join(f"{w} {sum(x['d'] for x in s.values() if x['who'] == w):.0f} days" for w in busy))
    if f := o.get("out"):
        p = Path(f)
        if p.suffix == ".csv":
            with open(p, "w", encoding="utf-8-sig", newline="") as h:
                csv.writer(h).writerows([["step", "who", "days", "start", "end", "room"], *([k, s[k]["who"], round(s[k]["d"], 1), when(s[k]["x"]), when(s[k]["y"], True), round(s[k]["room"], 1)] for k in order)])
        elif p.suffix == ".md":
            p.write_text("```mermaid\ngantt\n    dateFormat YYYY-MM-DD\n    excludes weekends\n" + "".join(f"    section {w or '-'}\n" + "".join(f"    {re.sub('[:;#,]', ' ', k)} :{'crit, ' if k in chain else ''}{when(s[k]['x'])}, {(when(s[k]['y'], True) + timedelta(1))}\n" for k in order if s[k]["who"] == w) for w in dict.fromkeys(s[k]["who"] for k in order)) + "```\n", encoding="utf-8")
        else:
            e, N = html.escape, len(days) - 1
            head = "".join(f'<span style="grid-column:{i + 2}">{d.day}.{d.month}</span>' for i, d in enumerate(days[:N]) if N <= 24 or d.weekday() == 0 or i == 0)
            body = "".join(f'<div class="r"><b>{e(k)}<small>{e(s[k]["who"])}</small></b><div class="t"><i class="{"c" if k in chain else ""}" style="left:{s[k]["x"] / N * 100:.2f}%;width:{s[k]["d"] / N * 100:.2f}%" title="{when(s[k]["x"])} – {when(s[k]["y"], True)}"></i></div></div>' for k in order)
            p.write_text(f"""<!doctype html><html lang="{e(o.get('lang', 'en'))}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(p.stem)}</title><style>:root{{color-scheme:light dark;--g:light-dark(#fff,#15171a);--t:light-dark(#1c1e22,#e9ebee);--l:light-dark(#e3e6ea,#2c3036);--m:light-dark(#5b616b,#a3aab4);--a:light-dark(#8aa4c4,#5b7698);--c:light-dark(#b4452f,#e07a5f)}}body{{margin:0;padding:28px;background:var(--g);color:var(--t);font:14px/1.4 system-ui,sans-serif}}.r,.h{{display:grid;grid-template-columns:200px 1fr;align-items:center;min-height:40px;border-top:1px solid var(--l)}}.h{{border:0;grid-template-columns:200px repeat({N},1fr);font-size:12px;color:var(--m)}}b{{font-weight:600;padding-right:12px}}small{{display:block;font-weight:400;color:var(--m)}}.t{{position:relative;height:20px}}i{{position:absolute;inset-block:2px;background:var(--a);border-radius:3px}}i.c{{background:var(--c)}}@media(max-width:640px){{body{{padding:16px}}.r{{grid-template-columns:110px 1fr}}.h{{grid-template-columns:110px repeat({N},1fr)}}}}</style><main><div class="h">{head}</div>{body}</main></html>""", encoding="utf-8")
        print(f"written: {f}")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
