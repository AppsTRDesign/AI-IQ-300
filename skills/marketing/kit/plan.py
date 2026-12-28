"""A plan with days and owners made from a few lines: launch, content, e-mail series; as a table, a calendar file for the phone and tagged links.
Usage: launch <YYYY-MM-DD> [--name "..."] [--out folder]  |  series <welcome|cart|winback|launch|trial> [--start YYYY-MM-DD]  |  file <rows.csv> --out folder
       utm <https://page> --source instagram --medium social --campaign spring [--content reel-1]

launch counts back from the day: what must stand 28, 14, 7, 1 days before, on the day, and after. Each writes plan.csv (day, time, what, where, owner, state)
to fill in and plan.ics to put into any calendar. The words of each piece are the writer's work; the plan says what each has to do.
"""
from __future__ import annotations

import csv
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

LAUNCH = [(-28, "One sentence: for whom, which problem, what is new", "document", "every later text is measured against it"), (-28, "Page with a sign-up for the first ones", "site", "counts interest before the day"),
          (-21, "Five talks with people it is for", "talks", "their own words become the headline"), (-14, "Pictures, short film, screenshots", "files", "1:1, 9:16 and 16:9"), (-14, "Tell the list: something is coming", "e-mail", "one question they can answer"),
          (-10, "Ask 10 people with their own audience", "personal messages", "a look before the day, no template"), (-7, "Price, questions and answers, refund rule", "site", "no doubt left on the page"), (-7, "Behind the scenes", "social", "why it was made"),
          (-3, "Try the whole way: buy, mail, sign in, cancel", "test", "on a phone too, with real money"), (-1, "Everything written and set in order", "all", "nothing is written on the day"), (0, "It is open", "e-mail", "one thing, one button"), (0, "It is open", "social", "the thing itself in the first second"),
          (0, "Answer every comment and question", "all", "within the hour"), (1, "What people asked yesterday, answered", "social", ""), (3, "First customer's result", "e-mail", "only a real one, with permission"), (7, "The offer for the first ones ends", "e-mail", "only when it really ends"),
          (14, "Look at the numbers: visits, sign-ups, sales, reasons not to buy", "table", "marketing/calc funnel"), (30, "What stays, what goes, what is next", "document", "")]
SERIES = {"welcome": [(0, "What they asked for, at once, and who writes"), (2, "The one thing that helps most in the first days"), (5, "A story: somebody like them, before and after"), (9, "The usual doubt, answered honestly"), (14, "The offer, one button")],
          "cart": [(0.05, "The cart is kept: what is in it, link back, help"), (1, "The commonest question about it, delivery and return"), (3, "Last note; a discount only when the margin bears it")],
          "winback": [(0, "What is new since they left"), (7, "One useful thing without an offer"), (14, "Shall we go on? Two buttons: stay, leave the list")],
          "launch": [(-7, "The problem, told well"), (-3, "What comes, and when"), (0, "It is open"), (2, "Questions and answers"), (5, "What the first ones say"), (7, "It ends today")],
          "trial": [(0, "The first step, two minutes"), (3, "The function that makes people stay"), (7, "Stuck? Answer this mail"), (11, "What they have made so far, what would be lost"), (13, "It ends tomorrow: price, how to go on, how to take the data along")]}


def ics(rows: list[dict]) -> str:
    esc = lambda s: re.sub(r"([,;\\])", r"\\\1", s).replace("\n", "\\n")  # noqa: E731
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//marketing plan//EN"]
    for n, r in enumerate(rows):
        at = datetime.fromisoformat(f"{r['day']}T{r.get('time') or '10:00'}")
        out += ["BEGIN:VEVENT", f"UID:{r['day']}-{n}@plan", f"DTSTAMP:{at:%Y%m%dT%H%M%S}", f"DTSTART:{at:%Y%m%dT%H%M%S}", f"DTEND:{at + timedelta(minutes=30):%Y%m%dT%H%M%S}", f"SUMMARY:{esc(r['what'])}", f"DESCRIPTION:{esc(' / '.join(x for x in (r.get('where'), r.get('note'), r.get('owner')) if x))}", "END:VEVENT"]
    return "\r\n".join([*out, "END:VCALENDAR", ""])


def write(rows: list[dict], out: Path, table: bool = True) -> None:
    out.mkdir(parents=True, exist_ok=True)
    keys = ["day", "time", "what", "where", "owner", "state", "note"]
    if table:
        with open(out / "plan.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, keys, extrasaction="ignore", restval="")
            w.writeheader()
            w.writerows(rows)
    (out / "plan.ics").write_text(ics(rows), encoding="utf-8", newline="")
    for r in rows:
        print(f"{r['day']} {r.get('time') or '10:00'}  {r['what']}" + (f"  [{r['where']}]" if r.get("where") else "") + (f"  - {r['note']}" if r.get("note") else ""))
    past = [r for r in rows if r["day"] < date.today().isoformat()]
    print(f"\n{out / 'plan.csv'} and {out / 'plan.ics'}: {len(rows)} entries" + (f"; {len(past)} days are already past: move the date or leave those steps out knowingly" if past else ""))


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    out = Path(o.get("out") or ".")
    if plain[0] == "launch":
        day = date.fromisoformat(plain[1])
        name = f"{o['name']}: " if o.get("name") else ""
        write([{"day": (day + timedelta(days=d)).isoformat(), "time": "10:00", "what": name + w, "where": where, "note": note, "state": "open"} for d, w, where, note in LAUNCH], out)
    elif plain[0] == "series" and plain[1] in SERIES:
        day = date.fromisoformat(o["start"]) if o.get("start") else date.today()
        write([{"day": (day + timedelta(days=int(d))).isoformat(), "time": "10:00" if d == int(d) else "11:00", "what": f"mail {n}: {w}", "where": "e-mail", "note": f"day {int(d)}" if d == int(d) else "one hour after", "state": "open"} for n, (d, w) in enumerate(SERIES[plain[1]], 1)], out)
    elif plain[0] == "file":
        with open(plain[1], encoding="utf-8-sig", newline="") as f:
            text = f.read()
        rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(text.splitlines(), delimiter=";" if text.split("\n")[0].count(";") > text.split("\n")[0].count(",") else ",")]
        if not rows or not {"day", "what"} <= set(rows[0]):
            raise SystemExit("the table needs the columns day (2026-12-31) and what")
        write(rows, out, table=False)
    elif plain[0] == "utm":
        if not all(o.get(k) for k in ("source", "medium", "campaign")):
            raise SystemExit("--source, --medium and --campaign are needed")
        u = urlsplit(plain[1])
        q = [x for x in parse_qsl(u.query) if not x[0].startswith("utm_")] + [(f"utm_{k}", re.sub(r"[^a-z0-9._-]+", "-", o[k].lower().translate(str.maketrans("çğıöşü", "cgiosu")))) for k in ("source", "medium", "campaign", "content", "term") if o.get(k)]
        print(urlunsplit((u.scheme, u.netloc, u.path, urlencode(q), u.fragment)))
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
