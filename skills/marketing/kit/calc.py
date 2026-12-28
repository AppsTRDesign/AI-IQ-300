"""The sums behind a marketing decision, worked out: what a customer may cost, break-even, a price change, a funnel, an A/B test that proves something.
Usage: unit price=500 cost=300 buys=3 [ads=20000 customers=80]  |  breakeven price=.. cost=.. fixed=..  |  price now=100 new=120 cost=60 sold=200
       funnel visits=10000 signup=400 trial=150 paid=30 [value=900]  |  sample base=3% lift=20% [daily=500]  |  ab a=30/1000 b=45/1010  |  goal income=.. basket=.. rate=2% [click=5]

Numbers as 1234.5, percent as 3% or 0.03. Every answer says what it rests on; a guess that was put in stays a guess in the report.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

Z = NormalDist()


def num(s: str) -> float:
    s = s.strip().replace(" ", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):  # 1.234,50
        s = s.replace(".", "")
    s = s.replace(",", ".")
    try:
        return float(s[:-1]) / 100 if s.endswith("%") else float(s)
    except ValueError:
        raise SystemExit(f'"{s}" is no number') from None


def f(x: float, n: int = 2) -> str:
    return f"{x:,.{n}f}".rstrip("0").rstrip(".") if n else f"{x:,.0f}"


def pc(x: float) -> str:
    return f"{100 * x:.2f}".rstrip("0").rstrip(".") + " %"


def need(d: dict, *keys: str) -> list[float]:
    if gone := [k for k in keys if k not in d]:
        raise SystemExit("missing: " + ", ".join(gone))
    return [d[k] for k in keys]


def unit(d):
    price, cost, buys = need(d, "price", "cost", "buys")
    m = price - cost
    ltv = m * buys
    print(f"margin per sale {f(m)} ({pc(m / price)}); a customer brings {f(ltv)} gross profit over {f(buys)} purchases")
    print(f"most a new customer may cost: {f(ltv / 3)} (a third of it, sound), {f(ltv)} (nothing left), {f(m)} (paid back by the first sale)")
    print(f"ROAS to break even on the first sale: {f(price / m) if m > 0 else 'never'}")
    if "ads" in d and d.get("customers"):
        cac = d["ads"] / d["customers"]
        print(f"now: {f(cac)} per customer; value / cost = {f(ltv / cac)} " + ("(healthy: 3 or more)" if ltv / cac >= 3 else "(thin: raise margin or repeat purchases before spending more)" if ltv > cac else "(each customer loses money)")
              + f"; paid back after {math.ceil(cac / m) if m > 0 else '-'} purchase(s)")


def breakeven(d):
    price, cost, fixed = need(d, "price", "cost", "fixed")
    if price <= cost:
        raise SystemExit("each sale loses money: no number of sales reaches break-even")
    n = math.ceil(fixed / (price - cost))
    print(f"{f(n, 0)} sales ({f(n * price)} income) cover the fixed costs; {f(n / 30, 1)} a day over a month")


def price(d):
    now, new, cost, sold = need(d, "now", "new", "cost", "sold")
    if new <= cost:
        raise SystemExit("the new price is not above the cost")
    old = (now - cost) * sold
    keep = old / (new - cost)
    print(f"profit now {f(old)}. At {f(new)} the same profit needs {f(math.ceil(keep), 0)} sales: " + (f"you may lose up to {pc(1 - keep / sold)} of the sales" if new > now else f"you must sell {pc(keep / sold - 1)} more"))


def funnel(d):
    value = d.pop("value", None)
    steps = list(d.items())
    if len(steps) < 2:
        raise SystemExit("at least two steps: visits=1000 orders=20")
    worst = min(range(1, len(steps)), key=lambda i: steps[i][1] / (steps[i - 1][1] or 1))
    for i, (k, v) in enumerate(steps):
        print(f"{k:14}{f(v, 0):>10}" + (f"  {pc(v / (steps[i - 1][1] or 1)):>9} of the step before, {pc(v / (steps[0][1] or 1)):>9} of all" + ("   <- the greatest loss" if i == worst else "") if i else ""))
    if value:
        a, b, last = steps[worst - 1][1], steps[worst][1], steps[-1][1]
        print(f"\none tenth more through \"{steps[worst][0]}\" = {f(last * 0.1, 1)} more {steps[-1][0]}, {f(last * 0.1 * value)} a period ({f(b, 0)} of {f(a, 0)} today)")
    print("the greatest loss is not always the first to work on: compare each step with your own earlier months")


def sample(d):
    base, lift = need(d, "base", "lift")
    p2 = base * (1 + lift)
    n = math.ceil((Z.inv_cdf(0.975) + Z.inv_cdf(0.8)) ** 2 * (base * (1 - base) + p2 * (1 - p2)) / (p2 - base) ** 2)
    print(f"to see {pc(base)} -> {pc(p2)}: {f(n, 0)} visitors in EACH version (95 % sure, 80 % chance to catch it)")
    if daily := d.get("daily"):
        days = math.ceil(2 * n / daily)
        print(f"with {f(daily, 0)} visitors a day: {days} days" + (" - whole weeks, at least 14 days" if days <= 14 else "") + (" - too long: test a bolder change, or a step more people reach" if days > 56 else ""))


def ab(raw: dict):
    (ca, na), (cb, nb) = ([num(x) for x in raw[k].split("/")] for k in ("a", "b"))
    pa, pb = ca / na, cb / nb
    se = math.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    pool = (ca + cb) / (na + nb)
    p = 2 * (1 - Z.cdf(abs(pb - pa) / math.sqrt(pool * (1 - pool) * (1 / na + 1 / nb)))) if 0 < pool < 1 else 1.0
    lo, hi = pb - pa - 1.96 * se, pb - pa + 1.96 * se
    print(f"A {pc(pa)}  B {pc(pb)}  difference {pc(pb - pa)} ({'+' if pb >= pa else ''}{pc(pb / pa - 1) if pa else '-'}), between {pc(lo)} and {pc(hi)}; p = {p:.3f}")
    print(("B is better" if pb > pa else "A is better") + " (chance under 5 %)" if p < 0.05 else "nothing proven: the difference may be chance. Run it to the planned number (sample), do not stop at a good moment")
    if min(ca, cb) < 25:
        print("fewer than 25 results in a version: too few to trust whatever p says")


def goal(d):
    income, basket, rate = need(d, "income", "basket", "rate")
    orders = math.ceil(income / basket)
    visits = math.ceil(orders / rate)
    print(f"{f(orders, 0)} orders, {f(visits, 0)} visits ({f(visits / 30, 0)} a day in a month)")
    if c := d.get("click"):
        print(f"all bought as clicks: {f(visits * c)} ({pc(visits * c / income)} of the income, {f(visits * c / orders)} per order)")


def main(argv: list[str]) -> None:
    kinds = {"unit": unit, "breakeven": breakeven, "price": price, "funnel": funnel, "sample": sample, "ab": ab, "goal": goal}
    if len(argv) < 2 or argv[0] not in kinds:
        print(__doc__)
        raise SystemExit(2)
    raw = dict(x.split("=", 1) for x in argv[1:] if "=" in x)
    kinds[argv[0]](raw if argv[0] == "ab" else {k: num(v) for k, v in raw.items()})


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
