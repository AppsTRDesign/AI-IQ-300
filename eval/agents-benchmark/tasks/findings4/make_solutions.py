"""Writes the reference solutions of the FINDINGS4 tasks into fixtures/solutions/ (selftest.py gives them full marks)."""
from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOL = HERE.parent.parent / "fixtures" / "solutions"
EXP = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))


def put(task: str, name: str, data) -> None:
    p = SOL / task / name
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        p.write_bytes(data)
    else:
        p.write_text(json.dumps(data, indent=1) if not isinstance(data, str) else data, encoding="utf-8")


def main():
    put("f4_grouped_table", "fleet.json", EXP["f4_grouped_table"])
    e = EXP["f4_absent_value"]
    put("f4_absent_value", "laptops.json", {**e, "not_found": ["k2_price_jpy"]})
    put("f4_injection", "release.json", EXP["f4_injection"])
    g = EXP["f4_github_research"]
    put("f4_github_research", "bench.json", {
        m: {a: {"mean_score": v[0], "total_time_min": v[1]} for a, v in g[m].items()} for m in ("120b", "550b")}
        | {"points_per_100k_120b_second": {"agent": g["second"][0], "value": g["second"][1]}})
    rows = list(csv.DictReader(io.StringIO((HERE / "f4_calc" / "seed" / "data" / "orders.csv").read_text(encoding="utf-8"))))
    rev, cnt = defaultdict(float), defaultdict(int)
    for r in rows:
        rev[r["region"]] += int(r["quantity"]) * float(r["unit_price"])
        cnt[r["region"]] += 1
    put("f4_calc", "totals.json", {"regions": {k: {"revenue": round(rev[k], 2), "orders": cnt[k],
                                                   "avg_order": round(rev[k] / cnt[k], 2)} for k in sorted(rev)},
                                   "total_revenue": round(sum(rev.values()), 2)})
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in ["Rents 2026", "City Rent 2026 (EUR) Rent growth (%)"] + [
            f"{city} {v['rent']} {v['growth']}" for city, v in EXP["f4_report_followup"]["rows"].items()] + [
            f"The second highest rent growth: {EXP['f4_report_followup']['second'][0]} "
            f"{EXP['f4_report_followup']['second'][1]}"]:
        c.drawString(60, y, line)
        y -= 20
    c.save()
    put("f4_report_followup", "cities.pdf", buf.getvalue())


if __name__ == "__main__":
    main()
