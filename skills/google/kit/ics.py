"""Dates for any calendar without an account: an .ics file from a list, or an .ics / list read as a plain table with clashes and free time.
Usage: make <out.ics> "2027-01-15 14:00 60 Meeting with Ada @ Office" "2027-01-20 Birthday" [--zone Europe/Istanbul] [--remind 30] [--repeat weekly:10]
       read <file.ics> [--from 2027-01-01] [--days 30]

A line: day, time (left out: the whole day), minutes, what, "@ where". --repeat daily|weekly|monthly|yearly:TIMES for all of them. For the user's own Google
calendar use the google tool; this is for invitations, class plans and other people.
"""
from __future__ import annotations

import re
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

LINE = re.compile(r"(\d{4}-\d\d-\d\d)(?:\s+(\d{1,2}:\d\d)(?:\s*-\s*(\d{1,2}:\d\d)|\s+(\d+)(?=\s))?)?\s+(.+?)(?:\s+@\s+(.+))?$")


def zone(name: str):
    from zoneinfo import ZoneInfo
    try:
        return ZoneInfo(name)
    except Exception:  # noqa: BLE001 - Windows without tzdata
        raise SystemExit(f"time zone {name} is unknown here (Europe/Istanbul, UTC ...; Windows needs the package tzdata)") from None


def fold(s: str) -> str:
    out, b = [], s.encode()
    while len(b) > 73:
        k = 73
        while b[k] & 0xC0 == 0x80:
            k -= 1
        out.append(b[:k].decode())
        b = b" " + b[k:]
    return "\r\n".join([*out, b.decode()])


def make(out: str, lines: list[str], o: dict) -> None:
    z = zone(o["zone"]) if o.get("zone") else None
    esc = lambda s: re.sub(r"([\\;,])", r"\\\1", s)  # noqa: E731
    text, spans = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ics kit//EN", "CALSCALE:GREGORIAN"], []
    for ln in lines:
        if not (m := LINE.match(ln.strip())):
            raise SystemExit(f'not readable: "{ln}" (2027-01-15 14:00 60 What @ where)')
        d, at, till, mins, what, where = m.groups()
        text += ["BEGIN:VEVENT", f"UID:{uuid.uuid4()}", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"]
        if at:
            a = datetime.fromisoformat(f"{d} {at.zfill(5)}")
            b = datetime.fromisoformat(f"{d} {till.zfill(5)}") if till else a + timedelta(minutes=int(mins or 60))
            b += timedelta(days=b <= a)
            f = (lambda t: t.replace(tzinfo=z).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")) if z else (lambda t: t.strftime("%Y%m%dT%H%M%S"))
            text += [f"DTSTART:{f(a)}", f"DTEND:{f(b)}"]
            spans.append((a, b, what))
        else:
            a = datetime.fromisoformat(d)
            text += [f"DTSTART;VALUE=DATE:{a:%Y%m%d}", f"DTEND;VALUE=DATE:{a + timedelta(days=1):%Y%m%d}"]
        text += [f"SUMMARY:{esc(what)}"] + ([f"LOCATION:{esc(where)}"] if where else [])
        if o.get("repeat"):
            k, _, n = o["repeat"].partition(":")
            text.append(f"RRULE:FREQ={k.upper()}" + (f";COUNT={n}" if n else ""))
        if o.get("remind"):
            text += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc(what)}", f"TRIGGER:-PT{o['remind']}M", "END:VALARM"]
        text.append("END:VEVENT")
    Path(out).write_text("\r\n".join(map(fold, [*text, "END:VCALENDAR"])) + "\r\n", encoding="utf-8", newline="")
    print(f"written: {out}: {len(lines)} dates" + ("" if z or not spans else "; no --zone: each device shows them at its own local time"))
    clashes(spans)


def clashes(spans) -> None:
    spans.sort()
    for (a, b, x), (c, _, y) in zip(spans, spans[1:]):
        if c < b:
            print(f"- clash on {a:%Y-%m-%d}: {x} ({a:%H:%M}-{b:%H:%M}) and {y} ({c:%H:%M})")


def read(path: str, o: dict) -> None:
    text = re.sub(r"\r?\n[ \t]", "", Path(path).read_text(encoding="utf-8", errors="replace"))
    start = datetime.fromisoformat(o["from"]) if o.get("from") else datetime.min
    end = start + timedelta(days=int(o["days"])) if o.get("days") and o.get("from") else datetime.max
    rows, spans = [], []
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        g = lambda k: (m[1].strip() if (m := re.search(rf"(?m)^{k}(?:;[^:\n]*)?:(.*)$", ev)) else "")  # noqa: E731,B023
        when = lambda s: (datetime.strptime(s[:15], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None) if s.endswith("Z") else datetime.strptime(s[:15], "%Y%m%dT%H%M%S")) if "T" in s else datetime.strptime(s[:8], "%Y%m%d")  # noqa: E731
        if not g("DTSTART"):
            continue
        a, whole = when(g("DTSTART")), "T" not in g("DTSTART")
        b = when(g("DTEND")) if g("DTEND") else a + timedelta(hours=1)
        if start <= a < end:
            clean = lambda s: re.sub(r"\\(.)", r"\1", s)  # noqa: E731
            rows.append((a, f"{a:%Y-%m-%d} " + ("all day    " if whole else f"{a:%H:%M}-{b:%H:%M}") + "  " + clean(g("SUMMARY")) + (" @ " + clean(g("LOCATION")) if g("LOCATION") else "") + (f"  repeats: {g('RRULE')}" if g("RRULE") else "")))
            if not whole:
                spans.append((a, b, g("SUMMARY")))
    print("\n".join(r for _, r in sorted(rows)) or "nothing in this time")
    clashes(spans)


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) >= 3 and plain[0] == "make":
        make(plain[1], plain[2:], o)
    elif len(plain) >= 2 and plain[0] == "read":
        read(plain[1], o)
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
