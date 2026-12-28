"""The user's social accounts, signed in with the browser (Settings > Connections, 2026-12-28).

The user signs in on the site's own page in the app's browser; the site's cookies stay in that browser's profile
(data/browser-profile) and every model works with them through the browser tools. Here only the state is kept: whether a
site's sign-in cookie is there, until when, and the account's name where a page shows it. No password and no cookie value
is ever read into the app's files or given to a model."""
from __future__ import annotations

import json
import re
import time

from .config import DATA_DIR

FILE = DATA_DIR / "social.json"
# login: the page the user signs in on; cookies: any of them means "signed in"; name: where a page of the site shows the account
SITES = {
    "instagram": {"name": "Instagram", "login": "https://www.instagram.com/accounts/login/", "home": "https://www.instagram.com/", "domain": "instagram.com", "cookies": ("sessionid",),
                  "who": r"""() => (document.documentElement.innerHTML.match(/"viewer":\{[^{}]*?"username":"([\w.]+)"/) || [])[1] || ''"""},
    "tiktok": {"name": "TikTok", "login": "https://www.tiktok.com/login", "home": "https://www.tiktok.com/", "domain": "tiktok.com", "cookies": ("sessionid",),
               "who": """() => (document.querySelector('a[data-e2e="nav-profile"]')?.getAttribute('href') || '').split('@')[1] || ''"""},
    "youtube": {"name": "YouTube", "login": "https://accounts.google.com/ServiceLogin?service=youtube&continue=https%3A%2F%2Fwww.youtube.com%2Fsignin%3Faction_handle_signin%3Dtrue%26next%3D%252F", "home": "https://www.youtube.com/",
                "domain": "youtube.com", "cookies": ("LOGIN_INFO",),
                "who": """() => (document.querySelector('ytd-active-account-header-renderer #channel-handle')?.textContent || '').trim().replace('@', '')"""},
    "linkedin": {"name": "LinkedIn", "login": "https://www.linkedin.com/login", "home": "https://www.linkedin.com/feed/", "domain": "linkedin.com", "cookies": ("li_at",),
                 "who": """() => ((document.querySelector('.profile-card-name, .feed-identity-module__actor-meta a, a[href*="/in/"] h3') || {}).textContent || '').trim().slice(0, 60)"""},
    "x": {"name": "X (Twitter)", "login": "https://x.com/i/flow/login", "home": "https://x.com/home", "domain": "x.com", "cookies": ("auth_token",),
          "who": """() => (document.querySelector('a[data-testid="AppTabBar_Profile_Link"]')?.getAttribute('href') || '').replace('/', '')"""},
}


def _load() -> dict:
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(d: dict) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def forget() -> None:
    """The browser's profile was deleted: every sign-in went with it."""
    FILE.unlink(missing_ok=True)


def on(host: str, domain: str) -> bool:
    host = host.lstrip(".").lower()
    return host == domain or host.endswith("." + domain)


def status() -> dict:
    """{site: {name, connected, account, since}} as last seen in the browser; a sign-in whose cookie ran out is over."""
    d, now = _load(), time.time()
    out = {}
    for sid, s in SITES.items():
        r = d.get(sid) or {}
        ok = bool(r.get("since")) and not (0 < (r.get("until") or 0) < now)
        out[sid] = {"name": s["name"], "login": s["login"], "home": s["home"], "connected": ok, "ended": bool(r.get("since")) and not ok,
                    "account": r.get("account") or "" if ok else "", "since": r.get("since") if ok else None}
    return out


async def refresh() -> dict:
    """Look at the browser's cookies, when it is open. A closed browser keeps what it had."""
    from .tools.browser import AGENT
    ctx = AGENT.context
    if ctx is None:
        return status()
    try:
        cookies = await ctx.cookies()
    except Exception:  # noqa: BLE001 - it is closing
        return status()
    was = _load()
    now, new = time.time(), {}
    for sid, s in SITES.items():
        hit = next((c for c in cookies if c["name"] in s["cookies"] and c.get("value") and on(c.get("domain", ""), s["domain"])
                    and not 0 < c.get("expires", -1) < now), None)
        if not hit:
            continue
        old = was.get(sid) or {}
        r = {"since": old.get("since") or int(now), "until": int(max(0, hit.get("expires", 0))), "account": old.get("account") or ""}
        for page in list(AGENT.pages):  # only a page that is open anyway is asked for the name
            if re.match(rf"https://([\w-]+\.)*{re.escape(s['domain'])}/", page.url or ""):
                try:
                    if name := str(await page.evaluate(s["who"]) or "").strip()[:80]:
                        r["account"] = name
                        break
                except Exception:  # noqa: BLE001 - a page that is changing
                    pass
        new[sid] = r
    if new != was:
        _save(new)
    return status()


async def disconnect(sid: str) -> dict:
    """Sign out of one site: its cookies leave the browser, those of every other site stay."""
    from .tools.browser import AGENT
    s = SITES[sid]
    await AGENT.ensure(quiet=True)
    await AGENT.context.clear_cookies(domain=re.compile(rf"(^|\.){re.escape(s['domain'])}$"))
    d = _load()
    d.pop(sid, None)
    _save(d)
    return await refresh()


def note() -> str:
    """For every model: which accounts it can work with, and how. Empty when none is connected (the social-media skill
    says where the user signs in)."""
    st = status()
    have = [f"{x['name']}{' (' + x['account'] + ')' if x['account'] else ''}" for x in st.values() if x["connected"]]
    if not have:
        return ""
    off = [x["name"] for x in st.values() if not x["connected"]]
    return ("Social accounts the user signed in to in the app's browser: " + ", ".join(have) + ". Work on them with the browser_* tools (the sign-in is there; "
            "use_skill social-media says how); never ask for a password or a token for them. Publish, reply, message, follow or delete only with the user's OK for exactly that content."
            + (f" Not signed in: {', '.join(off)}; the user connects them in Settings > Connections." if off else ""))
