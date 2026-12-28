"""A comparison worked out: weighted points, best value for the money, and what would change the verdict; or a searchable catalog page from a table.
Usage: score <items.csv> --weights "price=3-,battery=2,weight=1-" [--price price] [--out table.md]   |   catalog <items.csv> <out.html> [--title "..."] [--brand "#hex"] [--lang tr]

items.csv: first column the name, one column per criterion, units in the head ("weight (g)"). "price=3-": weight 3, less is better. Text such as yes / no,
A+ or 4.5/5 is read as well. An empty cell stays unknown: it earns nothing and is named. catalog: cards or table, search, filters, sorting; columns named
picture / image, link, price and group / category are used as such.
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

WORD = {"yes": 1, "no": 0, "evet": 1, "hayır": 0, "var": 1, "yok": 0, "ja": 1, "nein": 0, "oui": 1, "non": 0, "sim": 1, "não": 0, "✓": 1, "✗": 0, "x": 0, "a+++": 7, "a++": 6, "a+": 5, "a": 4, "b": 3, "c": 2, "d": 1, "e": 0}


def read(path: str) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8-sig")
    first = text.split("\n")[0]
    rows = [{(k or "").strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(text), delimiter=max(",;\t", key=first.count))]
    if len(rows) < 1 or len(rows[0]) < 2:
        raise SystemExit("the table needs a head row, a name column and at least one more")
    return rows


def num(s: str) -> float | None:
    t = s.strip().lower()
    if t in WORD:
        return float(WORD[t])
    if not (m := re.search(r"-?\d[\d.,\s]*", t)):
        return None
    x = m[0].strip().replace(" ", "").rstrip(".,")
    if "," in x and "." in x:
        x = x.replace("." if x.rfind(",") > x.rfind(".") else ",", "")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", x) or re.fullmatch(r"-?\d{1,3}(,\d{3})+", x):
        x = re.sub(r"[.,]", "", x)
    return float(x.replace(",", "."))


def score(path: str, o: dict) -> None:
    rows = read(path)
    cols = list(rows[0])
    name = cols[0]
    find = lambda k: next((c for c in cols if c.lower() == k.lower()), None) or next((c for c in cols if c.lower().startswith(k.lower())), None)  # noqa: E731
    want = []
    for part in re.split(r"[,;]", o.get("weights", "")):
        if m := re.fullmatch(r"\s*(.+?)\s*=\s*([\d.]+)\s*(-?)\s*", part):
            if not (c := find(m[1])):
                raise SystemExit(f"no column {m[1]}; there are: {', '.join(cols[1:])}")
            want.append((c, float(m[2]), m[3] == "-"))
    if not want:
        raise SystemExit('--weights "price=3-,battery=2" is needed: how much each criterion matters to THIS user')
    val = {(r[name], c): num(r[c]) for r in rows for c, _, _ in want}

    def points(weights):
        out = {}
        for r in rows:
            s = 0.0
            for c, w, less in weights:
                have = [v for x in rows if (v := val[(x[name], c)]) is not None]
                v = val[(r[name], c)]
                if v is None or not have:
                    continue
                lo, hi = min(have), max(have)
                p = 1.0 if hi == lo else (v - lo) / (hi - lo)
                s += w * ((1 - p) if less and hi != lo else p)
            out[r[name]] = 100 * s / sum(w for _, w, _ in weights)
        return out
    all_ = points(want)
    rank = sorted(rows, key=lambda r: -all_[r[name]])
    esc = lambda s: s.replace("|", "/") or "unknown"  # noqa: E731
    table = "| | " + " | ".join(esc(r[name]) for r in rank) + " |\n|" + "---|" * (len(rank) + 1) + "\n"
    best = {}
    for c, _, less in want:
        have = [v for r in rows if (v := val[(r[name], c)]) is not None]
        best[c] = (min if less else max)(have) if have else None
    for c in cols[1:]:
        if re.fullmatch(r"(?i)(link|url|picture|image|resim)", c):
            continue
        table += f"| {esc(c)} | " + " | ".join((f"**{esc(r[c])}**" if c in best and best[c] is not None and val[(r[name], c)] == best[c] else esc(r[c])) for r in rank) + " |\n"
    table += "| **Points** | " + " | ".join(f"**{all_[r[name]]:.0f}**" for r in rank) + " |\n"
    if o.get("out"):
        Path(o["out"]).write_text(table, encoding="utf-8")
    print(table)
    first = rank[0][name]
    print(f"best for these weights: {first}" + (f", {all_[first] - all_[rank[1][name]]:.0f} points before {rank[1][name]}" if len(rank) > 1 else ""))
    pc = find(o.get("price", "price")) or find("fiyat")
    if pc:
        rest = [w for w in want if w[0] != pc]
        cost = {r[name]: p for r in rows if (p := num(r[pc]))}
        if rest and cost:
            q = points(rest)
            v = max(cost, key=lambda n: q[n] / cost[n])
            print(f"most for the money: {v} ({q[v]:.0f} points without the price, for {next(r[pc] for r in rows if r[name] == v)})")
            if out := [n for n in cost if any(m != n and cost[m] <= cost[n] and q[m] >= q[n] and (cost[m], q[m]) != (cost[n], q[n]) for m in cost)]:
                print("another one is at least as good for no more money: " + ", ".join(out))
    turn = []
    for i, (c, w, less) in enumerate(want):
        for f, say in ((2, "twice as important"), (0, "no matter at all")):
            t = points([*want[:i], (c, w * f, less), *want[i + 1:]]) if len(want) > 1 or f else all_
            if (n := max(t, key=t.get)) != first:
                turn.append(f"{c} {say}: {n}")
    print("the verdict changes when: " + "; ".join(turn) if turn else "the verdict stays when any single weight is doubled or dropped")
    if gone := [f"{r[name]}: {c}" for r in rows for c, _, _ in want if val[(r[name], c)] is None]:
        print("unknown (no points for it): " + ", ".join(gone[:12]))


def catalog(path: str, out: str, o: dict) -> None:
    rows = read(path)
    cols = list(rows[0])
    pick = lambda *k: next((c for c in cols if c.lower().split(" (")[0] in k), None)  # noqa: E731
    m = {"name": cols[0], "pic": pick("picture", "image", "photo", "resim", "görsel"), "link": pick("link", "url"), "price": pick("price", "fiyat", "preis", "prix", "preço"), "group": pick("group", "category", "grup", "kategori", "kategorie")}
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web-design" / "kit"))
    from colours import palette
    b = o.get("brand", "#1f4e79")
    t = dict(zip(("search", "all", "sort", "none", "view", "results"), {"tr": ("Ara", "Hepsi", "Sırala", "Sonuç yok", "Ürüne git", "sonuç"), "de": ("Suchen", "Alle", "Sortieren", "Nichts gefunden", "Ansehen", "Treffer"), "fr": ("Rechercher", "Tous", "Trier", "Aucun résultat", "Voir", "résultats"), "pt": ("Procurar", "Todos", "Ordenar", "Sem resultados", "Ver", "resultados")}.get(o.get("lang", "en"), ("Search", "All", "Sort", "Nothing found", "View", "results"))))
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!DOCTYPE html>
<html lang="{o.get('lang', 'en')}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(o.get('title', Path(path).stem))}</title><meta name="description" content="{html.escape(o.get('title', Path(path).stem))}: {len(rows)} {t['results']}">
<style>:root{{color-scheme:light dark;{palette(b, None, False)}}}@media(prefers-color-scheme:dark){{:root{{{palette(b, None, True)}}}}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}}main{{max-width:1200px;margin:auto;padding:32px 20px 64px}}h1{{margin:0 0 20px;font-size:clamp(1.6rem,4vw,2.4rem);line-height:1.15}}
.bar{{position:sticky;top:0;display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:12px 0;background:var(--bg);z-index:1}}.bar input,.bar select{{min-height:44px;padding:0 14px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:inherit;font:inherit}}.bar input{{flex:1 1 220px}}.bar output{{color:var(--muted)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px;margin-top:12px}}article{{display:flex;flex-direction:column;overflow:hidden;border:1px solid var(--line);border-radius:14px;background:var(--card)}}article img{{width:100%;aspect-ratio:4/3;object-fit:cover}}article div{{display:grid;gap:6px;padding:16px;flex:1;align-content:start}}h2{{margin:0;font-size:1.1rem}}.price{{font-size:1.25rem;font-weight:700}}dl{{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:6px 0;font-size:.9rem}}dt{{color:var(--muted)}}dd{{margin:0;text-align:end}}article a{{display:grid;place-items:center;min-height:44px;margin-top:auto;border-radius:10px;background:var(--brand);color:var(--on-brand);text-decoration:none;font-weight:600}}:focus-visible{{outline:3px solid color-mix(in srgb,var(--brand) 45%,transparent);outline-offset:2px}}</style></head>
<body><main><h1>{html.escape(o.get('title', Path(path).stem))}</h1><div class="bar"><input type="search" id="q" aria-label="{t['search']}" placeholder="{t['search']}"><select id="g" aria-label="{t['all']}"></select><select id="s" aria-label="{t['sort']}"></select><output id="n"></output></div><div class="grid" id="list"></div></main>
<script>const R={data},M={json.dumps(m)},T={json.dumps(t, ensure_ascii=False)},$=i=>document.getElementById(i),el=(t,x,c)=>{{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e}},plain=s=>s.toLocaleLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").replaceAll("ı","i"),val=s=>{{let x=(String(s).match(/-?\\d[\\d.,]*/)||[""])[0];if(/^-?\\d{{1,3}}([.,]\\d{{3}})+$/.test(x))x=x.replace(/[.,]/g,"");else if(x.includes(",")&&x.includes("."))x=x.lastIndexOf(",")>x.lastIndexOf(".")?x.replaceAll(".","").replace(",","."):x.replaceAll(",","");return x?parseFloat(x.replace(",",".")):NaN}};
const cols=Object.keys(R[0]).filter(c=>!Object.values(M).includes(c));const opt=(s,v,t)=>s.append(Object.assign(el("option",t),{{value:v}}));opt($("g"),"",T.all);if(M.group)[...new Set(R.map(r=>r[M.group]))].filter(Boolean).sort().forEach(g=>opt($("g"),g,g));else $("g").hidden=true;opt($("s"),"",T.sort);[M.price,...cols].filter(c=>c&&R.some(r=>!isNaN(val(r[c])))).forEach(c=>{{opt($("s"),c+"|1",c+" ↑");opt($("s"),c+"|-1",c+" ↓")}});
const P=new URLSearchParams(location.search);["q","g","s"].forEach(i=>{{if(P.get(i))$(i).value=P.get(i)}});
function draw(){{const q=plain($("q").value),g=$("g").value,[c,d]=$("s").value.split("|");let L=R.filter(r=>(!g||r[M.group]===g)&&plain(Object.values(r).join(" ")).includes(q));if(c)L.sort((a,b)=>{{const x=val(a[c]),y=val(b[c]);return isNaN(x)?1:isNaN(y)?-1:(x-y)*d}});$("n").textContent=L.length?L.length+" "+T.results:T.none;$("list").replaceChildren(...L.map(r=>{{const a=el("article"),b=el("div");if(M.pic&&r[M.pic])a.append(Object.assign(el("img"),{{src:r[M.pic],alt:r[M.name],loading:"lazy"}}));b.append(el("h2",r[M.name]));if(M.price&&r[M.price])b.append(el("span",r[M.price],"price"));const l=el("dl");cols.filter(c=>r[c]).forEach(c=>l.append(el("dt",c),el("dd",r[c])));b.append(l);if(M.link&&/^https?:/.test(r[M.link]))b.append(Object.assign(el("a",T.view),{{href:r[M.link],rel:"noopener"}}));a.append(b);return a}}));const u=new URLSearchParams();["q","g","s"].forEach(i=>{{if($(i).value)u.set(i,$(i).value)}});try{{history.replaceState(null,"",u.size?"?"+u:location.pathname)}}catch{{}}}}
["q","g","s"].forEach(i=>$(i).addEventListener("input",draw));draw()</script></body></html>
"""
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(page, encoding="utf-8")
    print(f"written: {out}: {len(rows)} items; picture {m['pic'] or '-'}, price {m['price'] or '-'}, group {m['group'] or '-'}, link {m['link'] or '-'}")


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) >= 2 and plain[0] == "score":
        score(plain[1], o)
    elif len(plain) >= 3 and plain[0] == "catalog":
        catalog(plain[1], plain[2], o)
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
