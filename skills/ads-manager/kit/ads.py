"""Ad work in numbers: texts measured against each platform's limits, tracked links, and a report from an exported CSV.
Usage: text <ads.txt> [--for google|meta|linkedin]   |   utm <url> --source google --medium cpc --campaign "spring sale" [--content a] [--term x]
       report <export.csv> [--by Campaign] [--out report.md]

text: one line per piece, "H: headline", "D: description", "P: primary text", "L: long headline"; Google RSA headlines 30, long
headlines 90, descriptions 90 (3-15 headlines, 2-4 descriptions); Meta primary text 125 shown, headline 40, description 30;
LinkedIn intro 150 shown, headline 70. Duplicates and pieces over the limit are listed.
utm: the link with utm_* added (spaces to -, lower case), the parts it already had kept.
report: reads a Meta / Google Ads / any export (column names in English or Turkish are matched: spend/cost/harcama, impressions/
gösterim, clicks/tıklama, conversions/results/dönüşüm, conversion value/revenue/değer), sums by --by and prints CTR, CPC, CPM,
CPA, conversion rate and ROAS per row, the best and the costliest rows, and rows that spent with no conversion.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

LIMITS = {"google": {"H": 30, "L": 90, "D": 90}, "meta": {"P": 125, "H": 40, "D": 30}, "linkedin": {"P": 150, "H": 70, "D": 100}}
NAMES = {"H": "headline", "L": "long headline", "D": "description", "P": "primary text"}


def text(argv: list[str]) -> None:
    p = Path(argv[0])
    lines = (p.read_text(encoding="utf-8") if p.is_file() else argv[0]).splitlines()
    plat = argv[argv.index("--for") + 1] if "--for" in argv else "google"
    lim = LIMITS.get(plat, LIMITS["google"])
    seen, counts, bad = set(), defaultdict(int), 0
    for raw in lines:
        m = re.match(r"\s*([HDPL])\s*:\s*(.+)", raw)
        if not m:
            continue
        k, t = m[1], m[2].strip()
        counts[k] += 1
        top = lim.get(k)
        mark = "" if top is None or len(t) <= top else f"  OVER by {len(t) - top}"
        if t.lower() in seen:
            mark += "  DUPLICATE"
        seen.add(t.lower())
        bad += bool(mark)
        print(f"{NAMES[k]:<14} {len(t):>3}/{top or '-'}  {t}{mark}")
    if plat == "google":
        if not 3 <= counts["H"] <= 15:
            print(f"Google needs 3-15 headlines, there are {counts['H']}")
        if not 2 <= counts["D"] <= 4:
            print(f"Google needs 2-4 descriptions, there are {counts['D']}")
    print(f"{sum(counts.values())} pieces, {bad} to fix")


def utm(argv: list[str]) -> None:
    url = argv[0]
    parts = urlsplit(url if "://" in url else "https://" + url)
    q = dict(parse_qsl(parts.query))
    for key in ("source", "medium", "campaign", "content", "term"):
        if f"--{key}" in argv:
            q[f"utm_{key}"] = re.sub(r"\s+", "-", argv[argv.index(f"--{key}") + 1].strip().lower())
    for need in ("utm_source", "utm_medium", "utm_campaign"):
        if need not in q:
            print(f"{need} is missing: analytics groups the visits under (not set)")
    print(urlunsplit(parts._replace(query=urlencode(q))))


COLS = {"spend": ("amount spent", "spend", "cost", "harcama", "harcanan tutar", "maliyet"), "impr": ("impressions", "gösterim", "gösterimler"),
        "clicks": ("link clicks", "clicks", "tıklama", "tıklamalar", "bağlantı tıklamaları"),
        "conv": ("conversions", "results", "purchases", "dönüşüm", "dönüşümler", "sonuçlar"),
        "value": ("conversion value", "purchase conversion value", "revenue", "conv. value", "dönüşüm değeri", "değer", "gelir")}


def decimal_mark(values) -> str:
    """"," when the file writes numbers the European way (1.250,50 / 48.200), else "."."""
    vals = [str(v) for v in values if v not in (None, "")]
    comma = sum(bool(re.search(r"\d,\d{1,2}$|\d\.\d{3}[.,]|^\d{1,3}(\.\d{3})+$", v.strip())) for v in vals)
    dot = sum(bool(re.search(r"\d\.\d{1,2}$|\d,\d{3}[.,]|^\d{1,3}(,\d{3})+$", v.strip())) for v in vals)
    return "," if comma > dot else "."


def num(v, dec: str = ".") -> float | None:
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[^\d,.\-]", "", str(v or ""))
    if not s.strip("-.,"):
        return None
    s = s.replace("." if dec == "," else ",", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def report(argv: list[str]) -> None:
    p = Path(argv[0])
    raw = p.read_text(encoding="utf-8-sig")
    lines = raw.splitlines()
    start = next((i for i, x in enumerate(lines) if len(re.split(r"[,;\t]", x)) > 3), 0)  # Google exports start with title lines
    dialect = csv.Sniffer().sniff(lines[start], delimiters=",;\t")
    rows = list(csv.DictReader(lines[start:], dialect=dialect))
    head = {re.sub(r"\s*\(.*?\)", "", h).lower().strip(): h for h in rows[0]} if rows else {}  # "Amount spent (TRY)" is "amount spent"
    col = {k: next((head[n] for n in names if n in head), None) for k, names in COLS.items()}
    by = argv[argv.index("--by") + 1] if "--by" in argv else next((head[n] for n in ("campaign name", "campaign", "kampanya adı", "kampanya") if n in head), None)
    if not by or not col["spend"]:
        raise SystemExit(f"columns not found; the file has: {', '.join(rows[0]) if rows else 'nothing'}")
    dec = decimal_mark([r.get(c) for r in rows for c in col.values() if c])
    sums = defaultdict(lambda: defaultdict(float))
    for r in rows:
        name = (r.get(by) or "").strip()
        if not name or name.lower().startswith(("total", "toplam")):
            continue
        for k, c in col.items():
            if c:
                sums[name][k] += num(r.get(c, ""), dec) or 0.0
    out = ["| " + by + " | Spend | Impr. | Clicks | CTR | CPC | CPM | Conv. | Conv. rate | CPA | ROAS |", "|" + "---|" * 11]
    tot = defaultdict(float)
    data = []
    for name, s in sorted(sums.items(), key=lambda x: -x[1]["spend"]):
        for k, v in s.items():
            tot[k] += v
        ctr = s["clicks"] / s["impr"] * 100 if s["impr"] else 0
        cpc = s["spend"] / s["clicks"] if s["clicks"] else 0
        cpm = s["spend"] / s["impr"] * 1000 if s["impr"] else 0
        cr = s["conv"] / s["clicks"] * 100 if s["clicks"] else 0
        cpa = s["spend"] / s["conv"] if s["conv"] else 0
        roas = s["value"] / s["spend"] if s["spend"] and col["value"] else 0
        data.append((name, s, cpa, roas))
        out.append(f"| {name} | {s['spend']:,.2f} | {s['impr']:,.0f} | {s['clicks']:,.0f} | {ctr:.2f}% | {cpc:.2f} | {cpm:.2f} | {s['conv']:,.0f} | "
                   f"{cr:.2f}% | {cpa:.2f} | {roas:.2f} |")
    t = tot
    out.append(f"| **Total** | {t['spend']:,.2f} | {t['impr']:,.0f} | {t['clicks']:,.0f} | {(t['clicks'] / t['impr'] * 100 if t['impr'] else 0):.2f}% | "
               f"{(t['spend'] / t['clicks'] if t['clicks'] else 0):.2f} | | {t['conv']:,.0f} | | {(t['spend'] / t['conv'] if t['conv'] else 0):.2f} | "
               f"{(t['value'] / t['spend'] if t['spend'] and col['value'] else 0):.2f} |")
    paid = [d for d in data if d[1]["conv"]]
    notes = []
    if len(paid) > 1:
        best = min(paid, key=lambda d: d[2])
        worst = max(paid, key=lambda d: d[2])
        notes.append(f"lowest cost per conversion: {best[0]} ({best[2]:.2f}); highest: {worst[0]} ({worst[2]:.2f})")
    dead = [d[0] for d in data if d[1]["spend"] > 0 and not d[1]["conv"]]
    if dead and col["conv"]:
        notes.append(f"spent with no conversion: {', '.join(dead)} ({sum(sums[n]['spend'] for n in dead):,.2f} in all)")
    if not col["conv"]:
        notes.append("the file has no conversions column: CPA and ROAS cannot be worked out")
    text_out = "\n".join(out + [""] + [f"- {n}" for n in notes])
    print(text_out)
    if "--out" in argv:
        Path(argv[argv.index("--out") + 1]).write_text(text_out + "\n", encoding="utf-8")


def main(argv: list[str]) -> None:
    cmds = {"text": text, "utm": utm, "report": report}
    if len(argv) < 2 or argv[0] not in cmds:
        print(__doc__)
        raise SystemExit(2)
    cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
