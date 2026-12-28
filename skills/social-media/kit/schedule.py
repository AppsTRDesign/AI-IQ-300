"""A posting plan as a table, checked and turned into a calendar page, CSV and .ics: dates spread by rule, kinds of posts in balance, gaps and clashes named.
Usage: make <plan.csv> --from 2027-01-04 --weeks 4 --on "ig:mon,wed,fri 19:00|x:daily 09:00|li:tue,thu 08:30" [--themes "tip,behind the scenes,offer,customer story"]
       check <plan.csv>   |   page <plan.csv> <calendar.html> [--ics plan.ics] [--lang tr]

plan.csv: date,time,platform,theme,hook,text,picture,status. make leaves hook, text and picture open to be written. The usual hours are a start: the account's own numbers decide.
"""
from __future__ import annotations

import csv
import html
import io
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from itertools import cycle
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

COLS = ["date", "time", "platform", "theme", "hook", "text", "picture", "status"]
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
NAMES = {"ig": "Instagram", "x": "X", "li": "LinkedIn", "tt": "TikTok", "yt": "YouTube", "fb": "Facebook", "threads": "Threads", "pin": "Pinterest"}
TINT = {"ig": "#c13584", "x": "#111111", "li": "#0a66c2", "tt": "#00838f", "yt": "#c4302b", "fb": "#1877f2", "threads": "#444444", "pin": "#bd081c"}
MAX = {"x": 280, "ig": 2200, "li": 3000, "tt": 2200, "threads": 500, "pin": 500, "yt": 5000, "fb": 63206}
WEEK = {"tr": "Pzt Sal Çar Per Cum Cmt Paz", "de": "Mo Di Mi Do Fr Sa So", "fr": "lun mar mer jeu ven sam dim", "pt": "seg ter qua qui sex sáb dom", "en": "Mon Tue Wed Thu Fri Sat Sun"}


def read(f: str) -> list[dict]:
    t = Path(f).read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(t), delimiter=";" if t.split("\n")[0].count(";") > 2 else ","))
    if not rows or not {"date", "platform"} <= set(rows[0]):
        raise SystemExit("the table needs at least date and platform")
    for r in rows:
        try:
            r["at"] = datetime.fromisoformat(f"{r['date']}T{r.get('time') or '12:00'}")
        except ValueError:
            raise SystemExit(f"date like 2027-01-04, time like 09:00; not {r['date']} {r.get('time')}") from None
    return sorted(rows, key=lambda r: r["at"])


def check(rows: list[dict]) -> list[str]:
    say = []
    for a, b in zip(rows, rows[1:]):
        if a["platform"] == b["platform"] and (b["at"] - a["at"]) < timedelta(hours=3):
            say.append(f"{a['date']}: two posts on {a['platform']} within three hours")
    for p in {r["platform"] for r in rows}:
        mine = [r for r in rows if r["platform"] == p]
        for a, b in zip(mine, mine[1:]):
            if (b["at"] - a["at"]).days > 9:
                say.append(f"{p}: {(b['at'] - a['at']).days} days of silence from {a['date']}")
        for r in mine:
            if len(r.get("text") or "") > MAX.get(p, 10**6):
                say.append(f"{r['date']} {p}: text {len(r['text'])} of {MAX[p]}")
            if p in ("ig", "tt", "yt", "pin") and r.get("text") and not r.get("picture"):
                say.append(f"{r['date']} {p}: no picture or video")
    texts = Counter(r["text"].strip() for r in rows if (r.get("text") or "").strip())
    say += [f'the same text {n} times: "{t[:50]}"' for t, n in texts.items() if n > 1]
    th = Counter(r["theme"] for r in rows if r.get("theme"))
    if th and (top := th.most_common(1)[0])[1] > len(rows) * .5 and len(rows) > 5:
        say.append(f'"{top[0]}" is more than half of all posts')
    if sale := sum(n for t, n in th.items() if re.search(r"(?i)offer|sale|kampanya|indirim|satış|angebot|promo|oferta", t)):
        if sale > len(rows) * .34:
            say.append(f"{sale} of {len(rows)} posts sell: about one in five is borne")
    if n := sum(1 for r in rows if not (r.get("text") or "").strip()):
        say.append(f"{n} posts still have no text")
    return say


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2 or plain[0] not in ("make", "check", "page"):
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "make":
        if Path(plain[1]).exists():
            raise SystemExit(f"{plain[1]} is there already")
        start, rows = date.fromisoformat(o.get("from", date.today().isoformat())), []
        themes = [x.strip() for x in o.get("themes", "tip,behind the scenes,question,customer story,offer").split(",")]
        for spec in o.get("on", "ig:mon,wed,fri 19:00").split("|"):
            m = re.fullmatch(r"\s*(\w+):([a-z,]+)\s+(\d\d:\d\d)\s*", spec)
            if not m or m[1] not in NAMES:
                raise SystemExit(f'not understood: "{spec}" (like ig:mon,thu 19:00; platforms {", ".join(NAMES)})')
            days = range(7) if m[2] == "daily" else [DAYS.index(d[:3]) for d in m[2].split(",")]
            rows += [{"date": d.isoformat(), "time": m[3], "platform": m[1]} for i in range(7 * int(o.get("weeks", 4))) if (d := start + timedelta(i)).weekday() in days]
        by = {p: cycle(themes[i % len(themes):] + themes[:i % len(themes)]) for i, p in enumerate(dict.fromkeys(r["platform"] for r in rows))}
        rows.sort(key=lambda r: (r["date"], r["time"]))
        with open(plain[1], "w", encoding="utf-8-sig", newline="") as h:
            w = csv.DictWriter(h, COLS, restval="")
            w.writeheader()
            w.writerows({**r, "theme": next(by[r["platform"]]), "status": "idea"} for r in rows)
        print(f"written: {plain[1]}: {len(rows)} posts, " + ", ".join(f"{NAMES[p]} {n}" for p, n in Counter(r["platform"] for r in rows).items()) + "\nwrite hook, text and picture, then: check, page")
        return
    rows = read(plain[1])
    say = check(rows)
    print(f"{len(rows)} posts, {rows[0]['date']} to {rows[-1]['date']}\n" + ("- " + "\n- ".join(say[:25]) if say else "nothing to object"))
    if plain[0] == "check":
        return
    e = html.escape
    lang = o.get("lang", "en")
    first, last = rows[0]["at"].date(), rows[-1]["at"].date()
    day, cells = first - timedelta(first.weekday()), []
    while day <= last or day.weekday():
        posts = "".join(f'<li style="--c:{TINT.get(r["platform"], "#555")}"><b>{NAMES.get(r["platform"], e(r["platform"]))}</b> <time>{e(r.get("time") or "")}</time><span>{e(r.get("hook") or r.get("theme") or "")}</span>{"<p>" + e((r.get("text") or "")[:160]) + "</p>" if r.get("text") else ""}<i>{e(r.get("status") or "")}</i></li>' for r in rows if r["at"].date() == day)
        cells.append(f'<div class="{"" if first <= day <= last else "off"}{"" if posts else " none"}"><h2>{day.day}.{day.month}.</h2><ul>{posts}</ul></div>')
        day += timedelta(1)
    heads = "".join(f"<div>{x}</div>" for x in WEEK.get(lang, WEEK["en"]).split())
    Path(plain[2]).write_text(f"""<!doctype html><html lang="{e(lang)}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{first} – {last}</title><style>
:root{{color-scheme:light dark;--g:light-dark(#fff,#16181b);--l:light-dark(#d9dce1,#33373d);--t:light-dark(#1b1d21,#e8eaed);--m:light-dark(#5a606a,#a4abb5)}}body{{margin:0;padding:24px;background:var(--g);color:var(--t);font:14px/1.45 system-ui,sans-serif}}
.h,.k{{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:1px}}.h{{font-weight:600;color:var(--m);padding:0 0 8px}}.h div{{padding-left:10px}}.k{{background:var(--l);border:1px solid var(--l)}}.k>div{{background:var(--g);min-height:112px;padding:8px 10px}}.off{{opacity:.45}}h2{{font-size:13px;font-weight:600;margin:0 0 6px;color:var(--m)}}
ul{{list-style:none;margin:0;padding:0;display:grid;gap:8px}}li{{border-top:3px solid var(--c);padding-top:4px;overflow-wrap:anywhere}}time{{color:var(--m)}}span,li p,i{{display:block;margin:2px 0 0}}li p{{color:var(--m);font-size:13px}}i{{font-size:12px;color:var(--m)}}
@media(max-width:760px){{.h,.off.none,.none{{display:none}}.k{{grid-template-columns:1fr}}.k>div{{min-height:0}}}}@media print{{body{{padding:0;font-size:10px}}}}</style><main><div class="h">{heads}</div><div class="k">{"".join(cells)}</div></main></html>""", encoding="utf-8")
    print(f"written: {plain[2]}")
    if o.get("ics"):
        esc = lambda s: re.sub(r"([,;\\])", r"\\\1", s or "").replace("\n", "\\n")  # noqa: E731
        ev = "".join(f"BEGIN:VEVENT\r\nUID:post-{i}-{r['at']:%Y%m%d%H%M}@plan\r\nDTSTAMP:{datetime.now():%Y%m%dT%H%M%S}\r\nDTSTART:{r['at']:%Y%m%dT%H%M%S}\r\nDURATION:PT15M\r\nSUMMARY:{esc(NAMES.get(r['platform'], r['platform']) + ': ' + (r.get('hook') or r.get('theme') or ''))[:70]}\r\nEND:VEVENT\r\n" for i, r in enumerate(rows))
        Path(o["ics"]).write_text("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//posting plan//\r\n" + ev + "END:VCALENDAR\r\n", encoding="utf-8", newline="")
        print(f"written: {o['ics']}")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
