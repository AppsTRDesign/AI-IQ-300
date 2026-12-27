"""A clean chart picture for a document or a page, from a CSV / JSON file or numbers written inline, in one step.
Usage: <bar|barh|line|area|pie|donut|stacked> <data.csv | data.json | "Ocak=12,Şubat=18"> <out.png|out.svg> [--title "..."] [--colour "#1F4E79"] [--unit "TL"] [--width 16] [--height 9]

CSV / JSON: the first column (key) gives the labels, every other numeric column is a series (several series: grouped bars, several
lines, stacked with "stacked"). Numbers are written with the user's thousands mark when --lang tr|de|fr|pt is given. The picture is
sized in cm for the document (16 x 9 by default), 200 dpi for PNG; values stand on the bars, the grid is light, no chart junk.
Put it in a document with ![caption](out.png) or <img src="out.svg">.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

PALETTE = ["#1F4E79", "#E07A1F", "#2A9D8F", "#C0392B", "#7B5EA7", "#8C6D46", "#4C9BE8", "#9AA5B1"]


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


def load(src: str) -> tuple[list[str], dict[str, list[float]]]:
    p = Path(src)
    if p.suffix.lower() == ".json" and p.is_file():
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = [{"label": k, "value": v} for k, v in data.items()]
        rows = [list(d.values()) for d in data]
        head = list(data[0].keys())
    elif p.suffix.lower() in (".csv", ".tsv", ".txt") and p.is_file():
        text = p.read_text(encoding="utf-8-sig")
        dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=",;\t")
        allrows = [r for r in csv.reader(text.splitlines(), dialect) if r]
        head, rows = allrows[0], allrows[1:]
    else:  # inline: "A=1,B=2"
        pairs = [x.split("=", 1) for x in re.split(r"[,;]\s*", src) if "=" in x]
        if not pairs:
            raise SystemExit(f"no data in {src!r}: give a .csv, a .json or label=value pairs")
        head, rows = ["label", "value"], pairs

    dec = decimal_mark([c for r in rows for c in r[1:]])
    labels = [str(r[0]) for r in rows]
    series = {}
    for i, name in enumerate(head[1:], 1):
        vals = [num(r[i], dec) if i < len(r) else None for r in rows]
        if any(v is not None for v in vals):
            series[name] = [v or 0.0 for v in vals]
    if not series:
        raise SystemExit("no numeric column found")
    return labels, series


def fmt(v: float, lang: str, unit: str) -> str:
    s = f"{v:,.0f}" if abs(v) >= 100 or float(v).is_integer() else f"{v:,.1f}"
    if lang in ("tr", "de", "pt", "fr"):
        s = s.replace(",", "\0").replace(".", ",").replace("\0", "." if lang != "fr" else "\u202f")
    return f"{s} {unit}".strip()


def main(argv: list[str]) -> None:
    if len(argv) < 3:
        print(__doc__)
        raise SystemExit(2)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def opt(k, d=""):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    kind, src, out = argv[0], argv[1], Path(argv[2])
    title, unit, lang = opt("--title"), opt("--unit"), opt("--lang", "tr")
    colours = [opt("--colour")] + PALETTE if opt("--colour") else PALETTE
    labels, series = load(src)
    w, h = float(opt("--width", "16")) / 2.54, float(opt("--height", "9")) / 2.54
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": "#C9CED6", "axes.labelcolor": "#334155",
                         "xtick.color": "#475569", "ytick.color": "#475569", "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(w, h))
    names = list(series)
    if kind in ("pie", "donut"):
        vals = series[names[0]]
        wedges, _, autot = ax.pie(vals, labels=labels, colors=colours[:len(vals)], startangle=90, counterclock=False,
                                  autopct=lambda p: f"%{p:.0f}" if lang == "tr" else f"{p:.0f}%", pctdistance=0.78 if kind == "donut" else 0.62,
                                  wedgeprops={"width": 0.42 if kind == "donut" else 1, "edgecolor": "white", "linewidth": 1.5})
        for t in autot:
            t.set_color("white")
            t.set_fontweight("bold")
        ax.axis("equal")
    else:
        import numpy as np
        x = np.arange(len(labels))
        n = len(names)
        if kind in ("bar", "barh"):
            width = 0.8 / n
            for i, name in enumerate(names):
                pos = x - 0.4 + width * (i + 0.5)
                bars = (ax.barh if kind == "barh" else ax.bar)(pos, series[name], width * 0.92, label=name, color=colours[i % len(colours)])
                ax.bar_label(bars, labels=[fmt(v, lang, unit) for v in series[name]], padding=3, fontsize=8.5, color="#334155")
            (ax.set_yticks if kind == "barh" else ax.set_xticks)(x, labels)
            if kind == "barh":
                ax.invert_yaxis()
        elif kind == "stacked":
            base = np.zeros(len(labels))
            for i, name in enumerate(names):
                ax.bar(x, series[name], 0.62, bottom=base, label=name, color=colours[i % len(colours)])
                base += np.array(series[name])
            ax.bar_label(ax.containers[-1], labels=[fmt(v, lang, unit) for v in base], padding=3, fontsize=8.5)
            ax.set_xticks(x, labels)
        else:  # line, area
            for i, name in enumerate(names):
                c = colours[i % len(colours)]
                ax.plot(x, series[name], marker="o", lw=2.2, ms=4, color=c, label=name)
                if kind == "area":
                    ax.fill_between(x, series[name], alpha=0.12, color=c)
                ax.annotate(fmt(series[name][-1], lang, unit), (x[-1], series[name][-1]), textcoords="offset points", xytext=(6, 0), va="center", fontsize=8.5, color=c)
            ax.set_xticks(x, labels)
        ax.grid(axis="x" if kind == "barh" else "y", color="#E5E7EB", lw=0.8)
        ax.set_axisbelow(True)
        if len(labels) > 6 and kind != "barh":
            plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        if n > 1 or kind == "stacked":
            ax.legend(frameon=False, ncols=min(n, 4), loc="upper left", bbox_to_anchor=(0, 1.12) if title else (0, 1.02))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fmt(v, lang, "")))
    if title:
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#1E293B", pad=22 if len(names) > 1 else 10)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, transparent=False, facecolor="white")
    print(f"wrote {out} ({kind}, {len(labels)} labels, series: {', '.join(names)})")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
