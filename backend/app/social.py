"""The user's social accounts, signed in with the browser (Settings > Connections, 2026-12-28).

The user signs in on the site's own page in an ordinary window of the app's browser, which no program drives (signin()); the site's cookies stay in that browser's profile
(data/browser-profile) and every model works with them through the browser tools. Here only the state is kept: whether a
site's sign-in cookie is there, until when, and the account's name where a page shows it. Every change - a sign-in, a sign-out,
another account - reaches the open windows and the tasks at work at once (ON_CHANGE, 2026-12-29). No password and no cookie value
is ever read into the app's files or given to a model."""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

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
                "press": "button#avatar-btn", "who": """() => (document.querySelector('ytd-active-account-header-renderer #channel-handle')?.textContent || '').trim().replace('@', '')"""},
    "linkedin": {"name": "LinkedIn", "login": "https://www.linkedin.com/login", "home": "https://www.linkedin.com/feed/", "domain": "linkedin.com", "cookies": ("li_at",),
                 "me": "https://www.linkedin.com/in/me/", "who": """() => ((document.querySelector('.profile-card-name, .feed-identity-module__actor-meta a, a[href*="/in/"] h3') || {}).textContent || '').trim().slice(0, 60)"""},
    "x": {"name": "X (Twitter)", "login": "https://x.com/i/flow/login", "home": "https://x.com/home", "domain": "x.com", "cookies": ("auth_token",),
          "who": """() => (document.querySelector('a[data-testid="AppTabBar_Profile_Link"]')?.getAttribute('href') || '').replace('/', '')"""},
}


ON_CHANGE: list = []  # called with one sentence for the models when a sign-in came, went or belongs to another account now


def _tell(was: dict, now: dict) -> None:
    """was, now: status() before and after."""
    said = []
    for sid, x in now.items():
        old = was.get(sid) or {}
        if x["connected"] and (not old.get("connected") or x["account"] != old.get("account")):
            said.append(f"{x['name']} is signed in" + (f" as {x['account']}" if x["account"] else "") + ("" if old.get("connected") else " now"))
        elif old.get("connected") and not x["connected"]:
            said.append(f"{x['name']} is signed out")
    for tell in ON_CHANGE if said else ():
        try:
            tell("Social accounts changed: " + "; ".join(said) + ".")
        except Exception:  # noqa: BLE001 - telling somebody never stops a sign-in
            pass


SIGN: dict = {}  # the sign-in window that is open: {site, proc, task}


def _load() -> dict:
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(d: dict) -> None:
    was = status()
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    _tell(was, status())


def forget() -> None:
    """The browser's profile was deleted: every sign-in went with it."""
    was = status()
    FILE.unlink(missing_ok=True)
    _tell(was, status())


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


def signing() -> str:
    """The site whose sign-in window is open (or being looked at after it closed), else ''."""
    return SIGN.get("site", "")


async def _program() -> str:
    """The browser the models work with: the same program, because another one cannot read this profile's cookies."""
    from .config import load_settings
    name = str((load_settings().get("browser") or {}).get("channel") or "")
    if name in ("chrome", "msedge"):
        if sys.platform == "win32":
            rest = r"Google\Chrome\Application\chrome.exe" if name == "chrome" else r"Microsoft\Edge\Application\msedge.exe"
            found = [Path(b) / rest for b in (os.environ.get(k) for k in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)")) if b]
        elif sys.platform == "darwin":
            app = "Google Chrome" if name == "chrome" else "Microsoft Edge"
            found = [Path(f"/Applications/{app}.app/Contents/MacOS/{app}")]
        else:
            found = [Path("/opt/google/chrome/chrome" if name == "chrome" else "/opt/microsoft/msedge/msedge")]
        if hit := next((p for p in found if p.is_file()), None):
            return str(hit)
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        exe = pw.chromium.executable_path
    return exe if Path(exe).is_file() else ""


def _helper(sid: str) -> Path:
    """A tiny extension of our own for the sign-in window: when the site's sign-in cookie appears it closes the window, so
    the user need not. It may look at this one site only, sends nothing anywhere and is not kept in the profile. The
    user's own Chrome or Edge does not get it: there the user closes the window."""
    s, d = SITES[sid], DATA_DIR / "signin-helper"
    d.mkdir(parents=True, exist_ok=True)
    (d / "manifest.json").write_text(json.dumps({
        "manifest_version": 3, "name": "AI IQ 300 sign-in", "version": "1.0", "permissions": ["cookies"],
        "host_permissions": [f"*://{s['domain']}/*", f"*://*.{s['domain']}/*"], "background": {"service_worker": "main.js"}}), encoding="utf-8")
    (d / "main.js").write_text(
        f"const DOMAIN = {json.dumps(s['domain'])}, NAMES = {json.dumps(s['cookies'])};\n" + """let ending = false;
const mine = (c) => { const h = c.domain.replace(/^\\./, ""); return NAMES.includes(c.name) && !!c.value && (h === DOMAIN || h.endsWith("." + DOMAIN)); };
const signedIn = async () => (await chrome.cookies.getAll({ domain: DOMAIN })).some(mine);
const look = () => {
  if (ending) return;
  ending = true;
  setTimeout(async () => { // the page finishes its own steps first; a cookie that is taken back was no sign-in
    if (await signedIn()) for (const w of await chrome.windows.getAll()) chrome.windows.remove(w.id);
    ending = false;
  }, 4000);
};
chrome.cookies.onChanged.addListener((e) => { if (!e.removed && mine(e.cookie)) look(); });
signedIn().then((yes) => { if (yes) look(); });
""", encoding="utf-8")
    return d


async def signin(sid: str) -> bool:
    """Open the site's sign-in page in a normal window. A picture of the page inside the app stopped at robot checks and
    codes, and Google refused it (2026-12-28). False: no window can be shown here (no screen, no browser)."""
    from .tools.browser import AGENT, PROFILE_DIR, BrowserError, locale, no_password_warning
    if SIGN:
        await finish()
    if os.environ.get("AIIQ_BROWSER_HEADLESS") == "1" or (
            sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))):
        return False
    if AGENT.lock.locked():
        raise BrowserError("A model is using the browser right now; try again when its step is over.")
    exe = await _program()
    if not exe:
        return False
    SIGN["site"] = sid  # from here no task opens the browser: one profile, one window
    try:
        await AGENT.close()
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        no_password_warning(PROFILE_DIR)
        # The two last ones are what the models' browser starts with too: without them it could not read these cookies.
        args = [exe, f"--user-data-dir={PROFILE_DIR}", "--no-first-run", "--no-default-browser-check", "--disable-background-mode",
                f"--lang={locale()}", "--window-size=1100,860", "--password-store=basic", "--use-mock-keychain", "--new-window"]
        if "ms-playwright" in exe or "chromium" in exe.lower():  # our own Chromium; the user's Chrome or Edge keeps its rules
            args += [f"--load-extension={_helper(sid)}", "--disable-features=DisableLoadExtensionCommandLineSwitch",
                     "--disable-field-trial-config"]  # with its test build's experiments the first window of a profile stayed blank (measured)
        args.append(SITES[sid]["login"])
        proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        await asyncio.sleep(1.5)
        if proc.poll() is not None:  # it could not start on this computer
            SIGN.clear()
            return False
    except BaseException:
        SIGN.clear()
        raise
    SIGN.update(proc=proc, task=asyncio.create_task(_after(proc)))
    return True


async def _after(proc) -> None:
    """The window was closed: look whether the site let the user in."""
    from .tools.browser import AGENT
    try:
        while proc.poll() is None:
            await asyncio.sleep(0.5)
        SIGN["over"] = True
        await AGENT.ensure(quiet=True)
        if (await refresh()).get(SIGN.get("site"), {}).get("connected"):
            await name_of(SIGN["site"])
        await AGENT.close()
    except Exception:  # noqa: BLE001 - what was known before stays
        pass
    finally:
        SIGN.clear()


async def finish(look: bool = True) -> dict:
    """Close the sign-in window the way its X does (the cookies are written first) and look at the result. look False: the app ends."""
    proc, task = SIGN.get("proc"), SIGN.get("task")
    if task is not None and not look:
        task.cancel()
    if proc is not None and proc.poll() is None:
        if sys.platform == "win32":
            await asyncio.to_thread(subprocess.run, ["taskkill", "/PID", str(proc.pid)], capture_output=True, creationflags=0x08000000)
        else:
            proc.terminate()
        for _ in range(16):
            if proc.poll() is not None:
                break
            await asyncio.sleep(0.5)
        else:
            proc.kill()  # the window we opened ourselves; a page's own "leave?" question held it
    if task is not None:
        await asyncio.wait([task], timeout=40)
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


async def name_of(sid: str) -> str:
    """Whose account it is, read on the site itself after a sign-in: another account may be there than the time before."""
    from .tools.browser import AGENT
    s, name = SITES[sid], ""
    page = await AGENT.context.new_page()
    try:
        await page.goto(s.get("me") or s["home"], wait_until="domcontentloaded", timeout=30000)
        for i in range(12):
            if s.get("me") and (m := re.search(r"/in/([^/?#]+)", page.url)) and m.group(1) != "me":
                name = unquote(m.group(1))
            else:
                if s.get("press") and i in (1, 5):
                    await page.click(s["press"], timeout=2000)
                name = str(await page.evaluate(s["who"]) or "").strip()[:80]
            if name:
                break
            await asyncio.sleep(1)
    except Exception:  # noqa: BLE001 - signed in without a name is still signed in
        pass
    finally:
        await page.close()
    d = _load()
    if sid in d and d[sid].get("account") != name:
        d[sid]["account"] = name
        _save(d)
    return name


def note() -> str:
    """For every model - cloud, local, coding agent, member, MCP program: which accounts are signed in and how to use them. Worded as
    a connected server is: a model that read "Instagram is signed in" said it could not know whether it was (2026-12-29)."""
    st = status()
    have = [f"{x['name']}" + (f" (account {x['account']})" if x["account"] else "") for x in st.values() if x["connected"]]
    off = [x["name"] for x in st.values() if not x["connected"]]
    out = "Social media (tool `social`): "
    if have:
        out += ("SIGNED IN and ready to use: " + ", ".join(have) + ". The app reads this from its own browser and tells you when it changes: take it as fact, "
                "like a connected server; do not ask the user whether it is so. ")
    out += (("Not signed in: " + ", ".join(off) + ". ") if off else "") + (
        "action=connect opens a site's sign-in window, the user signs in there and you go on with the work. " if off else "")
    return out + ("profile, posts, compare and search read any public account, analytics and read the user's own pages, publish posts or uploads a file. "
                  "Never ask for a password. Publish, reply, message, follow or delete only with the user's OK for exactly that content.")
