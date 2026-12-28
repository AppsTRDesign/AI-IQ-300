"""How far places are: between two, from one to many with walking and driving time, the shortest round through all, and how dense rivals stand around a point.
Usage: <from> <to> [more ...] [--walk|--drive]   |   round <start> <a> <b> <c> ...   |   dense <centre> <places.csv> [--rings 500,1000,3000]

A place is "41.0369,28.9850" or an address (looked up with OpenStreetMap). Times come from the OSRM road network when it answers, else from the straight line x 1.3, and the
output says which. Traffic is not in it.
"""
from __future__ import annotations

import csv
import io
import itertools
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

ROAD = {"walk": "https://routing.openstreetmap.de/routed-foot/table/v1/foot/", "drive": "https://routing.openstreetmap.de/routed-car/table/v1/driving/"}
HEAD = {"User-Agent": "place-tool/1.0"}


def metres(a, b) -> float:
    la, lb = math.radians(a[0]), math.radians(b[0])
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 12_742_000 * math.asin(math.sqrt(h))


def near(m: float) -> str:
    return f"{round(m, -1):.0f} m" if m < 1000 else f"{m / 1000:.1f} km"


def find(text: str):
    if m := re.fullmatch(r"\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)\s*", text):
        return float(m[1]), float(m[2])
    import httpx
    try:
        r = httpx.get("https://nominatim.openstreetmap.org/search", params={"q": text, "format": "jsonv2", "limit": 1}, headers=HEAD, timeout=20)
        d = r.json() if r.status_code == 200 else []
    except (httpx.HTTPError, ValueError):
        return None
    return (float(d[0]["lat"]), float(d[0]["lon"])) if d else None


def table(pts: list, how: str):
    """(seconds, metres) matrices by road, or None."""
    import httpx
    try:
        r = httpx.get(ROAD[how] + ";".join(f"{b},{a}" for a, b in pts), params={"annotations": "duration,distance"}, headers=HEAD, timeout=25).json()
        if r.get("code") == "Ok" and all(x is not None for row in r["durations"] for x in row):
            return r["durations"], r["distances"]
    except (httpx.HTTPError, ValueError, KeyError):
        pass
    return None


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    for k in ("walk", "drive"):  # a flag takes no value
        if o.get(k, "1") != "1":
            plain.append(o[k])
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "dense":
        c = find(plain[1])
        text = Path(plain[2]).read_text(encoding="utf-8-sig")
        rows = [{(k or "").lower(): v for k, v in r.items()} for r in csv.DictReader(io.StringIO(text), delimiter=max(",;\t", key=text.split("\n")[0].count))]
        pts = sorted((metres(c, (float(r["lat"]), float(r.get("lon") or r.get("lng")))), r.get("name") or next(iter(r.values()))) for r in rows if r.get("lat"))
        for ring in map(int, o.get("rings", "500,1000,3000").split(",")):
            n = sum(d <= ring for d, _ in pts)
            print(f"within {near(ring)}: {n}, {n / (math.pi * (ring / 1000) ** 2):.1f} per km2")
        print("nearest: " + ", ".join(f"{n} ({near(d)})" for d, n in pts[:5]))
        return
    names = plain[1:] if plain[0] == "round" else plain
    pts = []
    for i, n in enumerate(names):
        p = find(n)
        if not p:
            raise SystemExit(f"not found: {n} (give it as 41.0369,28.9850)")
        pts.append(p)
        if i + 1 < len(names) and not re.fullmatch(r"[\s\d.,-]+", n):
            time.sleep(1.1)  # the address service allows one question a second
    hows = [k for k in ("walk", "drive") if k in o] or ["walk", "drive"]
    got = {h: table(pts, h) for h in hows}
    line = [[metres(a, b) for b in pts] for a in pts]
    if plain[0] == "round":
        h = hows[-1]
        cost = got[h][0] if got[h] else line
        if len(pts) > 10:
            order, left = [0], set(range(1, len(pts)))
            while left:
                order.append(min(left, key=lambda j: cost[order[-1]][j]))
                left.remove(order[-1])
        else:
            order = [0, *min(itertools.permutations(range(1, len(pts))), key=lambda p: sum(cost[a][b] for a, b in zip((0, *p), p)))] if len(pts) < 10 else [0, *range(1, len(pts))]
        for a, b in zip(order, order[1:]):
            print(f"{names[a]} -> {names[b]}: " + (f"{near(got[h][1][a][b])}, {got[h][0][a][b] / 60:.0f} min" if got[h] else f"about {near(line[a][b] * 1.3)}"))
        if got[h]:
            print(f"in all {near(sum(got[h][1][a][b] for a, b in zip(order, order[1:])))}, {sum(got[h][0][a][b] for a, b in zip(order, order[1:])) / 60:.0f} min ({h}, by road, no traffic)")
        return
    for j in range(1, len(pts)):
        say = [f"straight {near(line[0][j])}"]
        for h in hows:
            say.append(f"{h} {near(got[h][1][0][j])}, {got[h][0][0][j] / 60:.0f} min" if got[h] else f"{h} about {near(line[0][j] * 1.3)}, {line[0][j] * 1.3 / (80 if h == 'walk' else 500):.0f} min (guessed)")
        print(f"{names[0]} -> {names[j]}: " + "; ".join(say))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
