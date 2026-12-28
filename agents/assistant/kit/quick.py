"""Small questions answered exactly instead of from the head: sums, percent, days between dates, time in other places, units, currency of today, random and codes.
Usage: calc "(1250*1.2)-15%"  |  days 2027-01-04 [2027-04-23]  |  add 2027-01-31 +45d|+3m|+2y|+10w  |  time Istanbul Tokyo "New York" [--at 15:00]
       unit 5.5 mi km  |  money 100 USD TRY  |  split 1840 4 [--tip 10]  |  pick a b c  |  password [20]  |  text "..."

Percent as people say it: 200+10% = 220. Money: the European Central Bank's daily rate, with its date.
"""
from __future__ import annotations

import ast
import calendar
import operator
import re
import secrets
import string
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills" / "_lib"))
import webkit as wk  # noqa: E402

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos}
UNIT = {"length": {"mm": .001, "cm": .01, "m": 1, "km": 1000, "in": .0254, "ft": .3048, "yd": .9144, "mi": 1609.344, "nmi": 1852}, "weight": {"mg": 1e-6, "g": .001, "kg": 1, "t": 1000, "oz": .028349523125, "lb": .45359237, "st": 6.35029318},
        "volume": {"ml": .001, "cl": .01, "l": 1, "m3": 1000, "tsp": .00492892, "tbsp": .0147868, "floz": .0295735, "cup": .236588, "pt": .473176, "gal": 3.78541}, "area": {"m2": 1, "km2": 1e6, "ha": 1e4, "donum": 1000, "ft2": .09290304, "acre": 4046.8564224},
        "speed": {"km/h": 1 / 3.6, "m/s": 1, "mph": .44704, "kn": .514444}, "data": {"b": 1, "kb": 1e3, "mb": 1e6, "gb": 1e9, "tb": 1e12, "kib": 1024, "mib": 1024**2, "gib": 1024**3, "tib": 1024**4}, "energy": {"j": 1, "kj": 1000, "cal": 4.184, "kcal": 4184, "wh": 3600, "kwh": 3.6e6}, "pressure": {"pa": 1, "bar": 1e5, "psi": 6894.757, "atm": 101325}, "time": {"s": 1, "min": 60, "h": 3600, "d": 86400, "w": 604800}}


def num(x: float) -> str:
    return f"{x:,.10g}" if abs(x) < 1e15 else f"{x:.6e}"


def calc(s: str) -> float:
    s = s.replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-").replace(" ", "")
    s = re.sub(r"(\d),(?=\d{3}(\D|$))", r"\1", s) if "." in s or s.count(",") > 1 else s.replace(",", ".")
    s = re.sub(r"^(.+)([+-])(\d+(?:\.\d+)?)%$", r"(\1)*(1\g<2>\3/100)", s)
    s = re.sub(r"(\d+(?:\.\d+)?)%(?!\d)", r"(\1/100)", s)

    def go(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) > 500:
                raise ValueError("too large")
            return OPS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
            return OPS[type(n.op)](go(n.operand))
        raise ValueError("only numbers and + - * / ^ % ( )")
    return go(ast.parse(s, mode="eval").body)


def main(argv: list[str]) -> None:
    plain, o = wk.args([a if not re.match(r"-\d", a) else "\0" + a for a in argv])
    plain = [p.replace("\0", "") for p in plain]
    act, a = (plain[0], plain[1:]) if plain else ("", [])
    try:
        if act == "calc" and a:
            print(f"{' '.join(a)} = {num(calc(' '.join(a)))}")
        elif act == "days" and a:
            x, y = date.fromisoformat(a[0]), date.fromisoformat(a[1]) if len(a) > 1 else date.today()
            x, y = min(x, y), max(x, y)
            n = (y - x).days
            m = (y.year - x.year) * 12 + y.month - x.month - (y.day < x.day)
            print(f"{x} ({x:%A}) to {y} ({y:%A}): {n} days = {n // 7} weeks {n % 7} days = {m // 12} years {m % 12} months; {sum((x + timedelta(i)).weekday() < 5 for i in range(n))} weekdays (holidays not taken out)")
        elif act == "add" and len(a) > 1:
            d = date.today() if a[0] == "today" else date.fromisoformat(a[0])
            for n, u in re.findall(r"([+-]?\d+)([dwmy])", a[1]):
                n = int(n)
                if u in "dw":
                    d += timedelta(n * (7 if u == "w" else 1))
                else:
                    k = d.year * 12 + d.month - 1 + n * (12 if u == "y" else 1)
                    d = date(k // 12, k % 12 + 1, min(d.day, calendar.monthrange(k // 12, k % 12 + 1)[1]))
            print(f"{d} ({d:%A})")
        elif act == "time" and a:
            from zoneinfo import ZoneInfo, available_timezones
            zones = available_timezones()
            found = {}
            for x in a:
                z = x if x in zones else next((z for z in sorted(zones, key=len) if z.split("/")[-1].lower() == x.lower().replace(" ", "_") and "/" in z), None)
                if not z:
                    raise ValueError(f"{x}: a large city or a name like Europe/Istanbul")
                found[x] = ZoneInfo(z)
            now = datetime.now(found[a[0]])
            if o.get("at"):
                h, m = map(int, o["at"].split(":"))
                now = now.replace(hour=h, minute=m)
            for x, z in found.items():
                t = now.astimezone(z)
                print(f"{x}: {t:%Y-%m-%d %H:%M} ({t:%A}, UTC{t:%z})")
        elif act == "unit" and len(a) == 3:
            v, f, t = float(a[0].replace(",", ".")), a[1].lower(), a[2].lower()
            if {f, t} <= {"c", "f", "k"}:
                c = v if f == "c" else (v - 32) / 1.8 if f == "f" else v - 273.15
                r = c if t == "c" else c * 1.8 + 32 if t == "f" else c + 273.15
            else:
                g = next((g for g in UNIT.values() if f in g and t in g), None)
                if not g:
                    raise ValueError("units: " + "; ".join(f"{k}: {' '.join(v)}" for k, v in UNIT.items()) + "; c f k")
                r = v * g[f] / g[t]
            print(f"{num(v)} {a[1]} = {r:,.6g} {a[2]}")
        elif act == "money" and len(a) == 3:
            c = wk.client()
            r = c.get("https://api.frankfurter.dev/v1/latest", params={"base": a[1].upper(), "symbols": a[2].upper()})
            if r.status_code != 200:
                raise ValueError(f"no rate for {a[1]} -> {a[2]}")
            d = r.json()
            k = d["rates"][a[2].upper()]
            print(f"{num(float(a[0]))} {a[1].upper()} = {float(a[0]) * k:,.2f} {a[2].upper()} (1 = {k}; European Central Bank, {d['date']}; a bank's own rate differs)")
        elif act == "split" and len(a) == 2:
            total = float(a[0]) * (1 + float(o.get("tip", 0)) / 100)
            n = int(a[1])
            cents = round(total * 100)
            print(f"{total:,.2f} / {n}: " + (f"{cents // n / 100:,.2f} each" if cents % n == 0 else f"{cents % n} pay {(cents // n + 1) / 100:,.2f}, {n - cents % n} pay {cents // n / 100:,.2f}"))
        elif act == "pick" and a:
            print(secrets.choice(a))
        elif act == "password":
            n = max(12, int(a[0]) if a else 20)
            print("".join(secrets.choice(string.ascii_letters + string.digits + "!#%+-=?@_") for _ in range(n)))
        elif act == "text" and a:
            t = " ".join(a)
            print(f"{len(t)} characters, {len(t.replace(' ', ''))} without spaces, {len(t.split())} words, {len(t.encode())} bytes")
        else:
            print(__doc__)
            raise SystemExit(2)
    except (ValueError, SyntaxError, ZeroDivisionError, KeyError) as e:
        raise SystemExit(f"not worked out: {e}") from None


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
