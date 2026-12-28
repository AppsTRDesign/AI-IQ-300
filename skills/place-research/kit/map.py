"""Places on one map page: numbered pins by kind, a list beside it, circles for distances, a line in the order given; from a table or addresses.
Usage: <out.html> <places.csv> [--title "..."] [--centre 41.0369,28.9850] [--circles 500,1500] [--route] [--lang tr]
       <out.html> "Name|41.03,28.98" "Name|Street 5, City" ...

places.csv: name, lat, lon (or address), and any of kind, rating, price, hours, phone, link, note. Addresses are looked up with OpenStreetMap, one a second, and
written back as lat / lon beside the csv. Shows how far each is from the centre. The page needs the internet for the map tiles.
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parent))
import webkit as wk  # noqa: E402
from distance import find, metres, near  # noqa: E402

COLOURS = ["#1f6feb", "#c2410c", "#15803d", "#7e22ce", "#b91c1c", "#0f766e", "#a16207", "#be185d"]


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    out, src = Path(plain[0]), Path(plain[1])
    if src.suffix.lower() == ".csv":
        text = src.read_text(encoding="utf-8-sig")
        rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(text), delimiter=max(",;\t", key=text.split("\n")[0].count))]
        rows = [{**r, "lat": r.get("lat") or r.get("latitude") or r.get("enlem", ""), "lon": r.get("lon") or r.get("lng") or r.get("longitude") or r.get("boylam", ""), "address": r.get("address") or r.get("adres", ""), "name": r.get("name") or r.get("ad") or next(iter(r.values()))} for r in rows]
    else:
        rows = []
        for x in plain[1:]:
            n, _, w = x.partition("|")
            m = re.fullmatch(r"\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*", w)
            rows.append({"name": n.strip(), "lat": m[1] if m else "", "lon": m[2] if m else "", "address": "" if m else w.strip() or n.strip()})
    looked, lost = 0, []
    for r in rows:
        if not r["lat"] and r.get("address"):
            time.sleep(1.1 if looked else 0)
            looked += 1
            if p := find(r["address"]):
                r["lat"], r["lon"] = f"{p[0]:.6f}", f"{p[1]:.6f}"
        if not r["lat"]:
            lost.append(r["name"])
    rows = [r for r in rows if r["lat"]]
    if not rows:
        raise SystemExit("no place could be put on the map")
    if looked and src.suffix.lower() == ".csv":
        f = src.with_stem(src.stem + "-found")
        with open(f, "w", newline="", encoding="utf-8-sig") as h:
            w = csv.DictWriter(h, list(dict.fromkeys(k for r in rows for k in r)), extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"written: {f} (with lat / lon)")
    c = tuple(map(float, o["centre"].split(","))) if o.get("centre") else None
    kinds = list(dict.fromkeys(r.get("kind", "") for r in rows))
    pins = []
    for i, r in enumerate(rows, 1):
        d = metres(c, (float(r["lat"]), float(r["lon"]))) if c else None
        facts = [r[k] for k in ("kind", "rating", "price", "hours", "phone", "address", "note") if r.get(k)]
        pins.append({"n": i, "name": r["name"], "at": [float(r["lat"]), float(r["lon"])], "c": COLOURS[kinds.index(r.get("kind", "")) % len(COLOURS)], "facts": facts, "link": r.get("link", "") if r.get("link", "").startswith("http") else "", "d": near(d) if d is not None else ""})
        print(f"{i}. {r['name']}" + (f"  {near(d)}" if d is not None else ""))
    title = html.escape(o.get("title", "Map"))
    page = f"""<!DOCTYPE html>
<html lang="{o.get('lang', 'en')}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>*{{box-sizing:border-box}}body{{margin:0;height:100dvh;display:grid;grid-template-columns:340px 1fr;font:15px/1.45 system-ui,sans-serif;color:#1c1f24;background:#fff}}aside{{overflow:auto;border-right:1px solid #e2e5e9}}h1{{margin:0;padding:20px;font-size:1.25rem}}ol{{margin:0;padding:0;list-style:none}}li button{{display:grid;grid-template-columns:30px 1fr auto;gap:10px;width:100%;padding:12px 20px;border:0;border-top:1px solid #e2e5e9;background:none;font:inherit;color:inherit;text-align:start;cursor:pointer}}li button:hover{{background:#f4f6f8}}small{{display:block;color:#59616b}}.pin{{display:grid;place-items:center;width:28px;height:28px;border:2px solid #fff;border-radius:50%;color:#fff;font:700 13px system-ui;box-shadow:0 1px 5px #0006}}#map{{min-height:0}}:focus-visible{{outline:3px solid #1f6feb88;outline-offset:-3px}}@media(max-width:760px){{body{{grid-template:55dvh 1fr/1fr}}#map{{order:-1}}aside{{border:0}}}}</style></head>
<body><aside><h1>{title}</h1><ol id="list"></ol></aside><main id="map"></main>
<script>const P={json.dumps(pins, ensure_ascii=False).replace("</", "<\\/")},C={json.dumps(c)},R={json.dumps([int(x) for x in o.get('circles', '').split(',') if x.strip().isdigit()])};
const el=(t,x,c)=>{{const e=document.createElement(t);if(x)e.textContent=x;if(c)e.className=c;return e}};const pin=p=>{{const e=el("span",p.n,"pin");e.style.background=p.c;return e}};
const map=L.map("map");L.tileLayer("https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png",{{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}}).addTo(map);
P.forEach(p=>{{const b=el("div");b.append(el("b",p.name),...p.facts.map(f=>el("small",f)));if(p.link)b.append(Object.assign(el("a","Web"),{{href:p.link,target:"_blank",rel:"noopener"}}));const m=L.marker(p.at,{{title:p.name,icon:L.divIcon({{className:"",iconSize:[28,28],html:pin(p)}})}}).addTo(map).bindPopup(b);const x=el("button"),t=el("span");t.append(el("b",p.name),el("small",p.facts.slice(0,3).join(" · ")));x.append(pin(p),t,el("small",p.d));x.onclick=()=>{{map.setView(p.at,Math.max(map.getZoom(),16));m.openPopup()}};const l=el("li");l.append(x);document.getElementById("list").append(l)}});
if(C){{L.circleMarker(C,{{radius:8,color:"#111",fillColor:"#fff",fillOpacity:1}}).addTo(map);R.forEach(r=>L.circle(C,{{radius:r,color:"#111",weight:1,fillOpacity:.04}}).addTo(map))}}
{"L.polyline(P.map(p=>p.at),{color:'#111',weight:3,dashArray:'6 8'}).addTo(map);" if "route" in o else ""}
map.fitBounds(L.latLngBounds([...P.map(p=>p.at),...(C?[C]:[])]).pad(.15),{{maxZoom:16}});</script></body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"written: {out}: {len(rows)} places" + (f"; not found: {', '.join(lost)}" if lost else ""))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
