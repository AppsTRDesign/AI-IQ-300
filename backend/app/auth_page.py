"""The page a browser shows when a sign-in comes back to this app (Google Workspace, MCP OAuth): one professional
layout in the user's language (languages/*.json auth_* keys, English fallback), light and dark, that closes itself
after a success and keeps an error on screen with its details.

Antigravity CLI's own "Sign-in complete" page (localhost:9951) is served by that program, not by this app: its look
cannot be changed without taking over its OAuth redirect, which this app never does. The app shows its own
confirmation (a notification and the Providers card) when such a sign-in ends."""
from __future__ import annotations

import json
from html import escape

from .config import LANG_DIR, load_settings

_KEYS = ("auth_ok_title", "auth_fail_title", "auth_close_in", "auth_close", "auth_close_self", "auth_details", "auth_footer")


def _texts(lang: str) -> dict:
    out: dict = {}
    for code in ("en", lang):
        try:
            data = json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.update({k: data[k] for k in _KEYS if data.get(k)})
    return out


def render(ok: bool, service: str, message: str, detail: str = "") -> str:
    """service: the name shown in the header (e.g. "Google Workspace"); message: one sentence in the user's language;
    detail: the error text (shown in a box only when the sign-in failed)."""
    lang = (load_settings().get("language") or "tr").split("-")[0]
    t = _texts(lang)
    title = t.get("auth_ok_title" if ok else "auth_fail_title", "")
    seconds = 4 if ok else 0
    icon = ('<path d="M7 12.5l3.2 3.2L17 9" />' if ok else '<path d="M8 8l8 8M16 8l-8 8" />')
    box = (f'<details open><summary>{escape(t.get("auth_details", ""))}</summary><pre>{escape(detail)}</pre></details>'
           if detail and not ok else "")
    timer = (f'<p class="timer" id="timer" data-s="{seconds}">{escape(t.get("auth_close_in", "")).replace("{s}", f"<b>{seconds}</b>")}</p>'
             if ok else "")
    return f"""<!doctype html>
<html lang="{escape(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI IQ 300 · {escape(service)}</title><link rel="icon" href="/favicon.svg">
<style>
:root{{--bg:#f4f5f8;--card:#fff;--ink:#14161c;--ink2:#5b6170;--line:#e4e6ec;--ok:#16a34a;--bad:#dc2626;--accent:#5b5bf0}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0d0f14;--card:#161922;--ink:#eef0f5;--ink2:#9aa1b2;--line:#262b38}}}}
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg);color:var(--ink);
font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding:24px}}
.card{{width:100%;max-width:440px;background:var(--card);border:1px solid var(--line);border-radius:18px;
box-shadow:0 12px 40px #0000001a;overflow:hidden}}
.head{{display:flex;align-items:center;gap:10px;padding:14px 20px;border-bottom:1px solid var(--line);font-weight:600;font-size:13px}}
.logo{{width:26px;height:26px;border-radius:8px;background:linear-gradient(135deg,#6d5df6,#2e8cf0);color:#fff;display:grid;
place-items:center;font-size:10px;font-weight:800;letter-spacing:-.3px}}.svc{{color:var(--ink2);font-weight:500;margin-left:auto}}
.body{{padding:30px 26px 24px;text-align:center}}
.mark{{width:64px;height:64px;margin:0 auto 16px;border-radius:50%;display:grid;place-items:center;
background:color-mix(in srgb,var(--c) 14%,transparent)}}.mark svg{{width:34px;height:34px;stroke:var(--c);stroke-width:2.4;
fill:none;stroke-linecap:round;stroke-linejoin:round}}
h1{{font-size:20px;margin:0 0 6px}}p{{margin:0;color:var(--ink2)}}.timer{{margin-top:14px;font-size:13px}}
details{{margin-top:16px;text-align:left;border:1px solid var(--line);border-radius:10px;padding:8px 12px}}
summary{{cursor:pointer;font-size:13px;color:var(--ink2)}}pre{{white-space:pre-wrap;word-break:break-word;font:12px/1.5 ui-monospace,Consolas,monospace;margin:8px 0 0}}
.acts{{display:flex;gap:10px;justify-content:center;margin-top:22px}}
a,button{{font:inherit;font-size:14px;border-radius:10px;padding:9px 16px;cursor:pointer;text-decoration:none;border:1px solid var(--line);
background:transparent;color:var(--ink)}}.primary{{background:var(--accent);border-color:var(--accent);color:#fff}}
.foot{{padding:12px 20px;border-top:1px solid var(--line);font-size:12px;color:var(--ink2);text-align:center}}
</style></head>
<body><main class="card" style="--c:var(--{'ok' if ok else 'bad'})">
<div class="head"><span class="logo">IQ</span>AI IQ 300<span class="svc">{escape(service)}</span></div>
<div class="body"><div class="mark"><svg viewBox="0 0 24 24">{icon}</svg></div>
<h1>{escape(title)}</h1><p>{escape(message)}</p>{timer}{box}
<div class="acts"><button type="button" class="primary" onclick="shut()">{escape(t.get("auth_close", ""))}</button></div>
<p class="timer" id="self" hidden>{escape(t.get("auth_close_self", ""))}</p></div>
<div class="foot">{escape(t.get("auth_footer", ""))}</div></main>
<script>/* a browser closes only tabs a page opened: where it refuses, the page says so instead of doing nothing */
function shut(){{window.close();setTimeout(()=>{{const t=document.getElementById("timer");if(t)t.hidden=true;
document.getElementById("self").hidden=false;}},400);}}
const e=document.getElementById("timer");if(e){{let s=+e.dataset.s;const b=e.querySelector("b");
const i=setInterval(()=>{{s--;if(b)b.textContent=s;if(s<=0){{clearInterval(i);shut();}}}},1000);}}</script>
</body></html>"""
