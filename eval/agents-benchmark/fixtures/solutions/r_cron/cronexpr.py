import re
import sys
from datetime import datetime, timedelta

MONTHS = {m: i for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), 1)}
DAYS = {d: i for i, d in enumerate("SUN MON TUE WED THU FRI SAT".split())}
FIELDS = [(0, 59, {}), (0, 23, {}), (1, 31, {}), (1, 12, MONTHS), (0, 7, DAYS)]


def _num(tok, names, lo, hi):
    v = names.get(tok.upper()) if not tok.isdigit() else int(tok)
    if v is None or not lo <= v <= hi:
        raise ValueError(f"bad value {tok!r}")
    return v


def _field(text, lo, hi, names):
    out = set()
    for part in text.split(","):
        if not part:
            raise ValueError("empty list item")
        base, _, step = part.partition("/")
        step = int(step) if step else 1
        if step < 1 or (_ and not str(step).isdigit()):
            raise ValueError("bad step")
        if base == "*":
            a, b = lo, hi
        elif "-" in base:
            x, y = base.split("-", 1)
            a, b = _num(x, names, lo, hi), _num(y, names, lo, hi)
            if a > b:
                raise ValueError("bad range")
        else:
            a = b = _num(base, names, lo, hi)
            if _:
                b = hi
        out.update(range(a, b + 1, step))
    return out


def parse(expr):
    parts = expr.split()
    if len(parts) != 5 or any(not re.fullmatch(r"[\w*,/-]+", p) for p in parts):
        raise ValueError("need 5 fields")
    sets = [_field(p, lo, hi, names) for p, (lo, hi, names) in zip(parts, FIELDS)]
    if 7 in sets[4]:
        sets[4] = (sets[4] - {7}) | {0}
    return sets, parts[2] != "*", parts[4] != "*"


def next_run(expr, after):
    (mins, hours, doms, months, dows), dom_r, dow_r = parse(expr)
    t = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
    end = t + timedelta(days=366 * 5)
    while t < end:
        if t.month not in months:
            t = (t.replace(day=1, hour=0, minute=0) + timedelta(days=32)).replace(day=1)
            continue
        dow = (t.weekday() + 1) % 7
        dom_ok, dow_ok = t.day in doms, dow in dows
        day_ok = (dom_ok or dow_ok) if (dom_r and dow_r) else (dom_ok and dow_ok)
        if not day_ok:
            t = t.replace(hour=0, minute=0) + timedelta(days=1)
            continue
        if t.hour not in hours:
            t = t.replace(minute=0) + timedelta(hours=1)
            continue
        if t.minute not in mins:
            t += timedelta(minutes=1)
            continue
        return t
    raise ValueError("no matching time")


if __name__ == "__main__":
    try:
        expr, start = sys.argv[1], datetime.fromisoformat(sys.argv[2])
        for _ in range(5):
            start = next_run(expr, start)
            print(start.strftime("%Y-%m-%dT%H:%M"))
    except (ValueError, IndexError) as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
