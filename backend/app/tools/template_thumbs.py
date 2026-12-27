"""Gallery thumbnails of spreadsheet and slide templates: each layout drawn as what it really makes (a dashboard with
KPI cards and a chart, a budget with a total row, a year calendar, a Gantt plan, a pipeline; title slides in their
own look), in the template's colours. PDF / Word thumbnails are real pages (doc_templates._real_page)."""
from __future__ import annotations

from ..i18n import say
import html


def _head(font: str) -> str:
    return ("<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;height:100%;overflow:hidden;"
            f"font-family:{font};-webkit-font-smoothing:antialiased;background:#e9ebef}}*{{box-sizing:border-box}}"
            ".sheet{position:absolute;left:7%;right:7%;top:9%;bottom:0;background:#fff;box-shadow:0 6px 18px #0002;"
            "border-radius:4px 4px 0 0;overflow:hidden;font-size:7px;color:#1f2933}"
            ".band{padding:6px 8px;font-weight:700;font-size:11px;color:#fff}.sub{padding:2px 8px 4px;color:#64748b;font-size:6px}"
            "table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #eef1f5;padding:2px 4px;text-align:left;"
            "white-space:nowrap;overflow:hidden}th{font-weight:700}")


def xlsx_thumb(t: dict, name: str, lang: str) -> str:
    from .xlsx_design import LAYOUT_OF, _lbl
    months_of = _lbl("months", lang).split(",")
    a, d, tint = t["colors"]
    lay = t.get("xlsx_layout") or LAYOUT_OF.get(t["id"], "dashboard")
    dark = t.get("cover") == "dark"
    band = "#0b1220" if dark else d
    bg, fg = ("#0b1220", "#e2e8f0") if dark else ("#fff", "#1f2933")
    nm = html.escape(name)
    L = say(lang)
    th = (f"background:#fff;color:{d};border-bottom:2px solid {d}" if t.get("table") == "lines" else
          f"background:{tint};color:{d}" if t.get("table") == "soft" else f"background:{band if dark else a};color:#fff")
    css = _head('"Segoe UI",Arial,sans-serif') + (
        f".sheet{{background:{bg};color:{fg}}}.band{{background:{band}}}th{{{th}}}"
        f".kp{{display:flex;gap:5px;padding:5px 8px}}.k{{flex:1;border:1px solid {'#1e293b' if dark else '#e2e8f0'};"
        f"border-top:2px solid {a};border-radius:3px;padding:3px 5px;background:{'#111a2e' if dark else tint}}}"
        f".k span{{display:block;font-size:5.5px;opacity:.7;text-transform:uppercase}}.k b{{font-size:12px;color:{'#fff' if dark else a}}}"
        f".chip{{display:inline-block;padding:0 4px;border-radius:6px;font-size:6px}}</style></head><body><div class='sheet'>")
    end = "</div></body></html>"
    if lay == "dashboard":
        pts = "0,30 20,26 40,20 60,23 80,12 100,8 120,4"
        rows = "".join(f"<tr><td>{m}</td><td>{v:,}</td><td>{v // 7:,}</td></tr>" for m, v in
                       zip(months_of[:6], [3100, 3500, 4200, 3900, 4800, 5300]))
        return (css + f"<div class='band'>{nm}</div><div class='kp'><div class='k'><span>{L('ai_tpl_visitors')}</span>"
                f"<b>31,500</b></div><div class='k'><span>{L('ai_tpl_sign_ups')}</span><b>4,480</b></div>"
                f"<div class='k'><span>{L('ai_tpl_income')}</span><b>$403,700</b></div></div>"
                f"<svg viewBox='0 0 120 34' style='width:92%;margin:0 4%;height:38px'><polyline points='{pts}' fill='none' "
                f"stroke='{a}' stroke-width='2'/><polygon points='{pts} 120,34 0,34' fill='{a}' opacity='.15'/></svg>"
                f"<table><tr><th>{L('ai_tpl_month')}</th><th>{L('ai_tpl_visitors')}</th><th>{L('ai_tpl_sign_ups')}</th></tr>{rows}</table>" + end)
    if lay == "budget":
        rows = "".join(f"<tr><td>{k}</td><td>{x:,}</td><td>{y:,}</td><td>{z:,}</td></tr>" for k, x, y, z in
                       [(L("ai_tpl_income"), 120000, 128000, 135000), (L("ai_tpl_payroll"), -60000, -60000, -62000),
                        (L("ai_tpl_marketing"), -15000, -18000, -14000), (L("ai_tpl_rent"), -12000, -12000, -12000)])
        bars = "".join(f"<i style='display:inline-block;width:9px;margin:0 3px;height:{h}px;background:{a}'></i>" for h in (18, 24, 30, 22, 34, 28))
        return (css + f"<div class='band'>{nm}</div><div class='sub'>{L('ai_tpl_summary')}</div>"
                f"<div class='kp'><div class='k'><span>{L('ai_tpl_net')}</span><b>$26,114</b></div>"
                f"<div class='k'><span>FY</span><b>$21,500</b></div></div><table><tr><th>{L('ai_tpl_line_item')}</th>"
                f"<th>Q1</th><th>Q2</th><th>Q3</th></tr>{rows}<tr><td><b>{L('ai_tpl_total')}</b></td><td><b>33,000</b></td>"
                f"<td><b>38,000</b></td><td><b>47,000</b></td></tr></table><div style='padding:6px 8px;display:flex;align-items:flex-end;"
                f"height:42px'>{bars}</div>" + end)
    if lay == "calendar":
        months = months_of
        cal = ""
        for m in range(6):
            cells = "".join(f"<td style='{'background:' + a + ';color:#fff' if (m * 7 + i) % 9 == 3 else ''}'>{i + 1}</td>"
                            + ("</tr><tr>" if (i + 1) % 7 == 0 else "") for i in range(28))
            cal += (f"<div style='width:31%;display:inline-block;margin:0 1% 5px;vertical-align:top'><div style='background:{d};"
                    f"color:#fff;font-weight:700;text-align:center;font-size:7px;padding:1px'>{months[m]}</div>"
                    f"<table style='font-size:5.5px'><tr>{cells}</tr></table></div>")
        return css + f"<div class='band' style='background:{a}'>{nm}</div><div style='padding:5px 4px'>{cal}</div>" + end
    if lay == "tracker":
        tasks = [(L("ai_tpl_discovery"), 0, 3, "#16a34a"), (L("ai_tpl_design"), 2, 5, "#f59e0b"),
                 (L("ai_tpl_build"), 4, 9, "#f59e0b"), ("Test", 8, 11, "#dc2626"), (L("ai_tpl_launch"), 10, 12, "#64748b")]
        rows = "".join(f"<tr><td>{n}</td><td><span class='chip' style='background:{c}22;color:{c}'>●</span></td>"
                       + "".join(f"<td style='padding:0;width:6px;background:{a if s <= w < e else 'transparent'}'></td>" for w in range(12))
                       + "</tr>" for n, s, e, c in tasks)
        return (css + f"<div class='band'>{nm}</div><div class='sub'>{L('ai_tpl_weekly_plan')}</div>"
                f"<table><tr><th>{L('ai_tpl_task')}</th><th></th>" + "".join("<th style='padding:0'></th>" for _ in range(12))
                + f"</tr>{rows}</table>" + end)
    if lay == "pipeline":
        rows = "".join(f"<tr><td>{c}</td><td><span class='chip' style='background:{col}22;color:{col}'>{s}</span></td><td>${v:,}</td></tr>"
                       for c, s, v, col in [("Acme", L("ai_tpl_proposal"), 120000, "#f59e0b"), ("Beta", L("ai_tpl_won"), 80000, "#16a34a"),
                                            ("Gama", L("ai_tpl_meeting"), 45000, "#2563eb"), ("Delta", L("ai_tpl_lost"), 30000, "#dc2626")])
        return (css + f"<div class='band'>{nm}</div><div class='kp'><div class='k' style='text-align:center'><span>"
                f"{L('ai_tpl_total_pipeline')}</span><b style='font-size:15px'>$11,850,000</b></div><div class='k' "
                f"style='text-align:center'><span>{L('ai_tpl_win_rate')}</span><b style='font-size:15px'>67%</b></div></div>"
                f"<table><tr><th>{L('ai_tpl_company')}</th><th>{L('ai_tpl_stage')}</th><th>{L('ai_tpl_value')}</th></tr>{rows}</table>" + end)
    if lay == "scorecard":
        rows = "".join(f"<tr><td>{g}</td><td>{h}</td><td>{v}</td><td><span style='color:{c};font-size:10px'>●</span></td></tr>"
                       for g, h, v, c in [(L("ai_tpl_revenue"), "1.000", "1.080", "#16a34a"), ("NPS", "60", "57", "#f59e0b"),
                                          (L("ai_tpl_on_time"), "95%", "80%", "#dc2626"), (L("ai_tpl_cost"), "500", "470", "#16a34a")])
        return (css + f"<div class='band'>{nm}</div><div class='sub'>{L('ai_tpl_target_actual')}</div>"
                f"<table><tr><th>{L('ai_tpl_metric')}</th><th>{L('ai_tpl_target')}</th><th>{L('ai_tpl_actual')}</th><th></th></tr>{rows}</table>" + end)
    rows = "".join(f"<tr style='{'background:#fee2e2;color:#991b1b;font-weight:700' if low else ''}'><td>{u}</td><td>{s}</td><td>{k}</td></tr>"
                   for u, s, k, low in [(L("ai_tpl_cable"), 120, 50, False), (L("ai_tpl_adapter"), 12, 20, True),
                                        ("Mouse", 40, 15, False), (L("ai_tpl_keyboard"), 8, 10, True), (L("ai_tpl_monitor"), 25, 5, False)])
    return (css + f"<div class='band'>{nm}</div><div class='sub'>{L('ai_tpl_below_reorder_level_in_red')}</div>"
            f"<table><tr><th>{L('ai_tpl_product')}</th><th>{L('ai_tpl_stock')}</th><th>{L('ai_tpl_reorder')}</th></tr>{rows}</table>" + end)


def pptx_thumb(t: dict, name: str, outline: list[str], lang: str) -> str:
    """A title slide in the template's own look, two slides stacked behind it (like a deck)."""
    a, d, tint = t["colors"]
    look = t.get("cover") or "dark"
    nm = html.escape(name)
    sub = html.escape(" · ".join(outline[1:4]))
    if look in ("split",):
        inner = (f"<div style='position:absolute;left:0;top:0;bottom:0;width:36%;background:{a}'></div>"
                 f"<div style='position:absolute;left:36%;top:0;bottom:0;width:1.2%;background:{d}'></div>"
                 f"<div style='position:absolute;left:43%;right:6%;top:30%;color:{d}'><div style='font-size:15px;font-weight:700;"
                 f"line-height:1.1'>{nm}</div><div style='font-size:7px;color:#64748b;margin-top:5px'>{sub}</div></div>")
        bg = "#fff"
    elif look in ("minimal", "editorial"):
        inner = (f"<div style='position:absolute;left:8%;top:22%;width:16%;height:3px;background:{a}'></div>"
                 f"<div style='position:absolute;left:8%;right:8%;top:30%;color:#0f172a'><div style='font-size:16px;"
                 f"font-weight:{300 if look == 'minimal' else 700};line-height:1.1'>{nm}</div><div style='font-size:7px;color:#64748b;"
                 f"margin-top:6px'>{sub}</div></div>")
        bg = "#fff"
    elif look == "corner":
        inner = (f"<div style='position:absolute;right:0;top:0;width:30%;height:52%;background:linear-gradient(225deg,{d} 0 50%,"
                 f"transparent 50%)'></div><div style='position:absolute;left:8%;bottom:16%;width:14%;height:3px;background:{a}'></div>"
                 f"<div style='position:absolute;left:8%;right:30%;top:34%;color:{d}'><div style='font-size:15px;"
                 f"font-weight:700;line-height:1.1'>{nm}</div><div style='font-size:7px;color:#64748b;margin-top:5px'>{sub}</div></div>")
        bg = "#fff"
    else:
        bg = (f"linear-gradient(135deg,{d},{a})" if look == "hero" else "#0b1220" if look == "dark" else d)
        inner = (f"<div style='position:absolute;right:-12%;top:-30%;width:58%;height:110%;border-radius:50%;background:{a};opacity:.35'></div>"
                 if look not in ("hero",) else "") + (
            f"<div style='position:absolute;left:8%;bottom:16%;width:14%;height:3px;background:{a if look != 'hero' else '#fff'}'></div>"
            f"<div style='position:absolute;left:8%;right:10%;top:28%;color:#fff'><div style='font-size:7px;opacity:.8;letter-spacing:.1em'>2026</div>"
            f"<div style='font-size:16px;font-weight:700;line-height:1.1;margin-top:3px'>{nm}</div><div style='font-size:7px;"
            f"opacity:.75;margin-top:5px'>{sub}</div></div>")
    return ("<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;height:100%;overflow:hidden;"
            "font-family:'Segoe UI',Arial,sans-serif;background:#e9ebef}.s{position:absolute;left:10%;right:10%;aspect-ratio:16/9;"
            "border-radius:6px}</style></head><body>"
            "<div class='s' style='top:8%;background:#bfc3c9;transform:scale(.86)'></div>"
            "<div class='s' style='top:13%;background:#9ea3aa;transform:scale(.93)'></div>"
            f"<div class='s' style='top:19%;background:{bg};box-shadow:0 8px 22px #0003;overflow:hidden'>{inner}</div></body></html>")
