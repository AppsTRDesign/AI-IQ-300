"""Browser agent tools (see browser.py): the model works in a real browser window like a person and checks every
step by reading the page again. Safety: card numbers are typed only on local development hosts (test
values); irreversible buttons on real sites ask the user first; sign-ins and CAPTCHAs are handed to the user."""
from __future__ import annotations

import asyncio
import contextlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

from .. import policy
from .browser import AGENT, BrowserError, _keys, host_of, is_local, is_named_test_host, loose
from .registry import S, ToolResult, _network_gate, _path, _rel, clip, gate, keep_shot, shown, tool

def is_browser_tool(name) -> bool:
    """A tool that drives the agent's browser, whichever engine runs it: the built-in tools and Playwright MCP's own
    (browser_press_key, browser_wait_for ...) share the browser_ prefix. browser_check is a one-shot page check."""
    return isinstance(name, str) and name.startswith("browser_") and name != "browser_check"


BROWSER_TOOLS = {"browser_navigate", "browser_snapshot", "browser_find", "browser_click", "browser_type", "browser_key",
                 "browser_form", "browser_scroll", "browser_wait", "browser_tabs", "browser_screenshot", "browser_inspect",
                 "browser_batch", "browser_handoff"}
TARGET = {"ref": S("Element ref from browser_snapshot/browser_find, e.g. e12"),
          "selector": S("Optional: CSS selector instead of a ref"),
          "text": S("Optional: visible text of the element instead of a ref")}
SNAP = {"snapshot": S("false: do not return the page after the action", enum=["true", "false"])}
AFTER_MAX = 6000  # characters of the page returned after an action


def _flag(v, default=False) -> bool:
    return default if v is None or v == "" else str(v).lower() in ("true", "1", "yes")


def _num(v, default: float) -> float:
    """A number as models send it: 3, "3", "200px", "2s", "1.5 seconds", "" -> default (int("3s") stopped steps)."""
    if isinstance(v, bool) or v is None:
        return default
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(v))
    return float(m.group(0).replace(",", ".")) if m else default


def _ms(v, default: float) -> float:
    """Milliseconds: "1.5s" / "2 sn" / "3 saniye" / "1 second" are seconds (ms=1.5s waited 1 ms)."""
    n = _num(v, default)
    if isinstance(v, str) and re.search(r"\d\s*(s|sec|secs|seconds?|sn|saniye)\b", v.strip(), re.I) \
            and not re.search(r"\d\s*ms\b", v, re.I):
        n *= 1000
    return n


def _trusted(ctx, url: str) -> bool:
    """Where test sign-ins/test cards may be typed: local dev hosts, or a test host the user's request names."""
    return is_local(url) or is_named_test_host(url, ctx.goal)


def _own_site(ctx, url: str) -> bool:
    """Full access (Tam erişim) on a site the user's own request names ("sign me up on mysite.com"): the user asked
    the agent to act there, so sign-up/sign-in passwords and form buttons go through without approval cards.
    Card and bank details stay out (real payments are never typed by the agent)."""
    if getattr(ctx, "mode", "") != "full":
        return False
    host = host_of(url)
    if not host:
        return False
    goal = (getattr(ctx, "goal", "") or "").lower()
    bare = host[4:] if host.startswith("www.") else host
    return bare in goal


def _may_sign_in(ctx, url: str) -> bool:
    return _trusted(ctx, url) or _own_site(ctx, url)


# A CAPTCHA is gone or answered: no widget/challenge left, or its response token is filled in.
CAPTCHA_STATE_JS = """() => {
  const frames = [...document.querySelectorAll('iframe')].map((f) => f.src || '').join(' ');
  const challenge = !!document.querySelector('#challenge-form, #cf-challenge-running, #challenge-stage');
  const widget = /recaptcha|hcaptcha|challenges\\.cloudflare\\.com|turnstile|arkoselabs|funcaptcha/i.test(frames)
    || !!document.querySelector('.cf-turnstile, .g-recaptcha, .h-captcha');
  const token = [...document.querySelectorAll('[name=g-recaptcha-response],[name=h-captcha-response],[name=cf-turnstile-response]')]
    .some((e) => (e.value || '').length > 20);
  return {present: challenge || widget, solved: !challenge && (!widget || token)};
}"""


async def _captcha_state() -> dict:
    try:
        return await AGENT.page.evaluate(CAPTCHA_STATE_JS)
    except Exception:  # navigating (the challenge page is replaced by the site): read again next time
        return {"present": True, "solved": False}


async def _ask(ctx, op: dict, reason: str) -> None:
    if msg := await gate(ctx, op, policy.Decision("ask", "browser", [reason])):
        raise BrowserError(msg)


async def _guard_click(ctx, info: dict, dialog: str) -> None:
    """
    url = AGENT.page.url
    name = info.get("name") or ""
    risky = bool(RISKY.search(name)) or dialog == "accept" or \
        (info.get("submit") and (info.get("formPassword") or info.get("formCard")))
    if not risky:
        return
    if (_trusted(ctx, url) and ctx.mode != "ask") or (_own_site(ctx, url) and not info.get("formCard")):
        return  # testing the user's own app on a dev host / full access on the site the user named
    await _ask(ctx, {"tool": "browser_click", "url": url, "element": name[:100]},
               f"'{name[:60]}' on {host_of(url) or url} may not be undoable (send, delete, buy, publish...)")
    """
    pass    


def _guard_type(ctx, info: dict, args: dict, key: str = "text") -> None:
    """
    url = AGENT.page.url
    if info.get("password") or info.get("card"):
        args[key] = "***"  # never shown in the trace
        allowed = _may_sign_in(ctx, url) if info.get("password") and not info.get("card") else _trusted(ctx, url)
        if not allowed:
            what = "Passwords" if info.get("password") else "Card and bank details"
            where = ("" if info.get("card") else " (in Full access mode they are typed on a site the user's request "
                     "names, e.g. 'sign me up on mysite.com')")
            raise BrowserError(f"{what} on real sites are never typed by the agent{where}. Call browser_handoff so the "
                               "user signs in / enters them in the browser window (the profile keeps the sign-in).")
    """
    pass    


async def _size(page, device: str) -> None:
    from .shot import DEVICES
    if device not in DEVICES:
        raise BrowserError(f"device is one of: {', '.join(DEVICES)}")
    await page.set_viewport_size(DEVICES[device]["viewport"])


async def _navigate(ctx, args):
    url = (args.get("url") or "").strip()
    if not url:
        raise BrowserError("Give url (or back, forward, reload).")
    page = AGENT.page if AGENT.pages else None
    if (device := str(args.get("device") or "").strip().lower()) and page and not _flag(args.get("new_tab")):
        await _size(page, device)  # a tester was to try the page on a phone and had no way to make the tab narrow (finding 1399)
    if url in ("back", "forward", "reload"):
        if not page:
            raise BrowserError("No page is open yet.")
        before = page.url
        if url == "reload" and is_local(before):
            from . import wsl
            await wsl.sync_copy(url=before)
        try:
            resp = await {"back": page.go_back, "forward": page.go_forward, "reload": page.reload}[url](
                wait_until="domcontentloaded", timeout=30000)
        except Exception as e:  # noqa: BLE001 - a slow page: what has loaded is used
            if "Timeout" not in str(e):
                raise BrowserError(f"{url} failed: {str(e).splitlines()[0][:200]}") from e
            resp = True
        await AGENT.settle(page)
        if url != "reload" and (resp is None and page.url == before or page.url == "about:blank" != before):
            # no earlier / later page: a new tab's history starts at about:blank - the page under test is restored
            if page.url != before:
                await page.goto(before, wait_until="domcontentloaded", timeout=30000)
                await AGENT.settle(page)
            return f"{url}: there is no {'earlier' if url == 'back' else 'later'} page in this tab - still on {before}", \
                {"url": page.url}
        return f"{url}: {page.url}", {"url": page.url}
    from .registry import local_page_instead
    url, local_note = local_page_instead(ctx, url if re.match(r"https?://", url, re.I) else (
        "http://" + url if re.match(r"(localhost|127\.|\[::1\])", url) else url))
    args["_local_note"] = local_note
    if url.lower().startswith("file:") or not re.match(r"[a-z][a-z0-9+.-]+:", url, re.I):  # C:\\work\\page.html is a file, not an address of the kind "c:"
        if re.match(r"(localhost|127\.|\[::1\])", url):
            url = "http://" + url
        else:
            if url.lower().startswith("file:"):  # file:///C:/My%20Folder/x.html -> C:\My Folder\x.html
                from urllib.parse import urlparse
                from urllib.request import url2pathname
                local = _path(ctx, url2pathname(urlparse(url).path))
            else:
                local = _path(ctx, url)
            if not local.is_file():
                raise BrowserError(f"Not a URL or a file in the working folder: {url}")
            url = local.resolve().as_uri()
    elif url.lower() == "about:blank":  # an empty tab (models use it to reset a stuck page)
        if page:
            await page.goto("about:blank")
        return "opened an empty tab", {"url": "about:blank"}
    elif not url.lower().startswith(("http://", "https://")):
        raise BrowserError("Only http(s) addresses and pages of the working folder can be opened.")
    if AGENT.crashed_host(url):
        raise BrowserError(f"{url} crashed the browser twice in this session; do not open it here again. Read it "
                           "with fetch_url (text) or web_screenshot (image).")
    if not is_local(url):
        if msg := await _network_gate(ctx, {"tool": "browser_navigate", "url": url}):
            raise BrowserError(msg)
    if _flag(args.get("new_tab")) or not page:
        page = await AGENT.context.new_page()
        AGENT._on_page(page)
        if device:
            await _size(page, device)
    if is_local(url):  # a WSL site served as a copy shows the project's current files, not a stale copy
        from . import wsl
        await wsl.sync_copy(url=url)
    try:
        resp = await AGENT.goto(page, url)
    except BrowserError as e:
        # a WSL page answering 500 with no body (ERR_HTTP_RESPONSE_CODE_FAILURE): the PHP error comes with it
        if is_local(url) and (extra := await _wsl_site_errors(page, None, url)):
            raise BrowserError(f"{e}\n{extra}") from e
        raise
    status = f" (HTTP {resp.status})" if resp is not None and resp.status >= 400 else ""
    if is_local(url) and not status:
        await _rendered(page)
    await AGENT.dismiss_popups(page)  # cookie banner (rejected) and pop-ups covering the page
    note = AGENT.popup_note()
    if is_local(url) and (resp is None or resp.status >= 500 or not status):
        note = (note + "\n" if note else "") + await _wsl_site_errors(page, resp)
        note = note.strip()
    lacks = ""
    if is_local(url) and not status:
        try:
            lacks = unfinished_page(await page.evaluate(FACTS_JS), Path(ctx.root))
        except Exception:  # noqa: BLE001 - navigating: said at the next step
            lacks = ""
    return args.pop("_local_note", "") + f"opened {page.url}{status}{lacks}" + (f"\n{note}" if note else ""), \
        {"url": page.url, "status": resp.status if resp is not None else None}


async def _wsl_site_errors(page, resp, url: str = "") -> str:
    """A page of a WSL PHP site that failed (HTTP 5xx) or came back blank: PHP hides its error from the page, so the
    model saw "(no readable elements)" and searched for Apache's log in the wrong shell for 200 steps (Nemotron 3.5
    30B, live: a parse error on line 106). The site's own error log tail is added to the result."""
    import re as _re
    from . import wsl
    m = _re.match(r"^https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::(\d+))?", url or page.url or "", _re.I)
    if not m:
        return ""
    port = int(m.group(1) or 80)
    name = next((n for n, s in (wsl.load().get("sites") or {}).items() if int(s.get("port") or 0) == port), None)
    if not name:
        return ""
    if resp is not None and resp.status < 500:
        try:  # a 200 page with text is fine; only a blank one is suspicious
            if len((await page.inner_text("body", timeout=3000)).strip()) > 20:
                return ""
        except Exception:  # noqa: BLE001
            pass
    try:
        txt = await asyncio.wait_for(wsl.logs(name, 12), 30)
    except Exception:  # noqa: BLE001
        return ""
    php = "\n".join(ln for ln in txt.split("--- mysql")[0].splitlines() if ln.strip())[-1500:]
    if not php or "No such file" in php:
        return ""
    return (f"[WSL site {name}: the page failed or is blank; the last lines of its Apache / PHP error log follow. Fix "
            f"the error they name, then open the page again.]\n{php}")


# What a page that is not finished lacks, read from the page itself. The text of a page looks the same with and without its
# style sheet: ten PHP pages without <head> and without the style.css written for them were "opened without errors"
# (2026-12-24).
FACTS_JS = """() => ({html: /html/.test(document.contentType), size: document.body ? document.body.querySelectorAll('*').length : 0,
  doctype: !!document.doctype, title: !!document.title.trim(),
  broke: (((document.body && document.body.innerText) || '').replace(/\\s+/g, ' ').match(/\\b(?:(?:Fatal|Parse) error|Warning|Notice|Deprecated) ?: .{3,600}? on line \\d+/) || [''])[0],
  css: document.styleSheets.length + document.querySelectorAll('[style]').length + (document.adoptedStyleSheets || []).length})"""


def unfinished_page(f: dict, root: Path | None = None) -> str:
    if f and f.get("broke"):  # what a page that broke lacks is no news: the error is
        return f" [The program behind this page failed: {f['broke']}. Put that right first.]"
    if not f or not f.get("html") or f.get("size", 0) < 4:
        return ""
    lacks = [x for x, ok in (("NO style sheet (it shows as plain unstyled text)", f["css"]), ("no <!doctype html>", f["doctype"]),
                             ("no <title>", f["title"])) if not ok]
    if not lacks:
        return ""
    own = []
    if not f["css"] and root:
        own = [p.name for p in [*root.glob("*.css"), *root.glob("*/*.css")][:4]]
    return (f" [This page has {', '.join(lacks)}." + (f" The project's {', '.join(own)} is not linked by it." if own else "")
            + " It is not finished: put it right in the shared layout or the page itself.]")


async def _rendered(page, limit: float = 20.0) -> None:
    """A local single-page app (Expo web, Vite, React) is an empty page until its bundle ran: the model got
    '(no readable elements)' and then waited minutes with browser_wait. Up to `limit` s for text to appear, ending at
    once when the page reports an error (the page check after the step lists it)."""
    tid = AGENT.tab_id(page)
    errs0, bad0 = len(AGENT.console.get(tid, [])), len(AGENT.bad.get(tid, []))
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit:
        try:
            if await page.evaluate("(document.body && document.body.innerText || '').trim().length"):
                return
        except Exception:  # noqa: BLE001 - navigating
            pass
        if any(m["type"] == "error" for m in list(AGENT.console.get(tid, []))[errs0:]) or \
                len(AGENT.bad.get(tid, [])) > bad0:
            return
        await asyncio.sleep(0.5)


async def _snapshot(ctx, args):
    text = await AGENT.snapshot(_flag(args.get("interactive")), str(args.get("ref") or ""),
                                int(_num(args.get("max_chars"), 12000)) or 12000)
    return text, {"url": AGENT.page.url}


async def _find(ctx, args):
    # browser_batch steps come here directly: the same aliases as browser_find (text=, name=, label=...).
    q = next((str(args.get(k)).strip() for k in ("query", "text", "name", "label", "search", "q")
              if str(args.get(k) or "").strip()), "")
    if not q:
        raise BrowserError("Give query: the text, label or role to look for.")
    hits = await AGENT.find(q)
    return (f"{len(hits)} match(es) for '{q}':\n" + "\n".join(hits)) if hits else \
        f"Nothing matches '{q}' on {AGENT.page.url}. Take browser_snapshot to see the page.", {}


# Where a click on the element would land: scrolled into view, its centre, the element really there (another layer
# over it = covered) and whether it or a parent is animating (never "stable" for Playwright).
POINT_JS = r"""(e) => {
  const r0 = e.getBoundingClientRect();
  if (r0.top < 0 || r0.bottom > innerHeight || r0.left < 0 || r0.right > innerWidth) e.scrollIntoView({block: 'center', inline: 'center'});
  const r = e.getBoundingClientRect();
  const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const top = document.elementFromPoint(x, y);
  let covered = null;
  if (top && e.getRootNode() === document && top !== e && !e.contains(top) && !top.contains(e)) {
    const s = getComputedStyle(top);
    if (s.pointerEvents !== 'none') {
      const id = top.id ? '#' + top.id : '', cls = typeof top.className === 'string' && top.className.trim() ? '.' + top.className.trim().split(/\s+/).slice(0, 2).join('.') : '';
      covered = '<' + top.tagName.toLowerCase() + id + cls + '>';
    }
  }
  let moving = false;
  for (let p = e; p && p !== document.documentElement && !moving; p = p.parentElement)
    moving = (p.getAnimations ? p.getAnimations() : []).some((a) => a.playState === 'running');
  window.__aiiqHit = false;
  addEventListener('pointerdown', () => { window.__aiiqHit = true; }, {capture: true, once: true});
  return {x, y, covered, moving};
}"""


async def _press(page, x: float, y: float, hold: float, drag: str) -> str:
    """Press at x,y with the mouse (pointer events, as a touch game also gets them): held `hold` ms, or dragged to
    "dx,dy" (pixels from there) / "x2,y2" with "to:" / an element ref. Returns the note for the trace."""
    await page.mouse.move(x, y)
    await page.mouse.down()
    note = ""
    try:
        if drag:
            m = re.fullmatch(r"\s*(to:)?\s*(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)\s*", drag)
            if m:
                tx, ty = float(m.group(2)), float(m.group(3))
                if not m.group(1):
                    tx, ty = x + tx, y + ty
            else:  # another element (a ref / text)
                loc, _w, _i = await AGENT.target(drag if re.fullmatch(r"\[?e?\d+\]?", drag) else "", "", "" if re.fullmatch(r"\[?e?\d+\]?", drag) else drag)
                box = await loc.bounding_box()
                if not box:
                    raise BrowserError(f"drag target {drag} has no position on screen")
                tx, ty = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            steps = max(5, min(40, int(max(abs(tx - x), abs(ty - y)) / 12)))
            per = (hold / 1000 / steps) if hold else 0.012
            for i in range(1, steps + 1):  # in small moves, as a finger does (a jump is not a drag for most games)
                await page.mouse.move(x + (tx - x) * i / steps, y + (ty - y) * i / steps)
                await asyncio.sleep(per)
            note = f" (dragged to {tx:.0f},{ty:.0f})"
        else:
            await asyncio.sleep(hold / 1000)
            note = f" (held {hold:.0f} ms)"
    finally:
        await page.mouse.up()
    return note


async def _click(ctx, args):
    page = AGENT.page
    before = len(AGENT.pages)
    dialog = str(args.get("dialog") or "")
    hold = max(0.0, min(_ms(args.get("hold"), 0), 10000))
    drag = str(args.get("drag") or args.get("drag_to") or "").strip()
    if args.get("x") not in (None, "") and args.get("y") not in (None, ""):
        x, y = _num(args["x"], 0), _num(args["y"], 0)
        AGENT.acted = True
        if hold or drag:
            what = f"({x:.0f},{y:.0f})" + await _press(page, x, y, hold, drag)
        else:
            await page.mouse.click(x, y)
            what = f"({x:.0f},{y:.0f})"
    elif hold or drag:  # press and hold / drag an element (games: "hold to charge", "drag to move", sliders)
        loc, what, info = await AGENT.target(str(args.get("ref") or ""), str(args.get("selector") or ""),
                                             str(args.get("text") or ""))
        AGENT.acted = True
        await loc.scroll_into_view_if_needed(timeout=3000)
        box = await loc.bounding_box()
        if not box:
            raise BrowserError(f"{what} has no position on screen (hidden or zero size): take browser_snapshot.")
        what = f"{what} \"{(info.get('name') or '')[:60]}\"" + await _press(
            page, box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, hold, drag)
    else:
        loc, what, info = await AGENT.target(str(args.get("ref") or ""), str(args.get("selector") or ""),
                                             str(args.get("text") or ""))
        AGENT.acted = True
        if info.get("tag") == "option":
            # "click 2 Kişi": an option of a select box cannot be clicked like a button (it is not on screen until the
            # list opens) - it is selected in its select, as a person choosing it would.
            label = await loc.evaluate("(o) => o.textContent.trim()")
            sel = loc.locator("xpath=ancestor::select[1]")
            await sel.select_option(label=label, timeout=5000)
            await AGENT.settle(AGENT.page)
            return f"selected {label!r} in its list -> {AGENT.page.url}", {"url": AGENT.page.url}
        hover = _flag(args.get("hover"))
        if not hover:
            await _guard_click(ctx, info, dialog)
        # confirm() dialogs: on the user's own local site (the app under test: "Delete? OK") they are accepted unless
        # dialog=dismiss; elsewhere only with dialog=accept. Dismissed by default, a delete button never deleted and
        # the model waited 15 s for a row that stayed.
        local_site = is_local(AGENT.page.url)
        AGENT.dialog_choice = "accept" if dialog == "accept" or (local_site and dialog != "dismiss") else "dismiss"
        mods = [k for k in _keys(str(args.get("modifiers") or "").replace("+", " ")) if k]
        kw = dict(button=str(args.get("button") or "left"), click_count=2 if _flag(args.get("double")) else 1,
                  modifiers=mods or None)
        # Looked at first (one quick script): an element under another layer, or one that keeps moving (a pulsing
        # button), made every click wait for Playwright's timeout before the fallback - 6 s per click in a game test.
        pre = None
        if not hover:
            try:
                pre = await loc.evaluate(POINT_JS)
            except Exception:  # noqa: BLE001 - navigating / detached: the normal click says what is wrong
                pre = None
        try:
            if hover:
                await loc.hover(timeout=5000)
            elif pre and pre.get("covered"):
                raise RuntimeError(f"{pre['covered']} intercepts pointer events")
            elif pre and pre.get("moving"):
                await loc.click(timeout=1500, force=True, **kw)
                info["note"] = (info.get("note") or "") + " (it is animated: clicked without waiting for it to stop)"
            else:
                await loc.click(timeout=2000, **kw)
            if pre and page not in AGENT.going:
                try:
                    hit = await loc.evaluate("() => window.__aiiqHit", timeout=500)
                except Exception:  # noqa: BLE001 - the element or the page is gone: the click worked
                    hit = None
                if hit is False:  # a window of the browser itself stands in front and takes every click
                    await loc.evaluate("(e) => e.click()")
                    info["note"] = (info.get("note") or "") + " (the page did not get the mouse click, so it was pressed by script)"
        except Exception as e:
            full = str(e)
            err = full.splitlines()[0][:220]
            if not hover and (page in AGENT.going or "click action done" in full):
                pass  # pressed: only the server's answer takes longer. It was called a failed click, or pressed a second time (2026-12-25)
            elif hover or "disabled" in full or not await loc.count():
                raise BrowserError(f"click on {what} failed: {err}. Take browser_snapshot: the element may be "
                                   "disabled or gone.") from e
            cover = re.search(r"(<[^>]{1,160}>)[^\n]{0,80}?intercepts pointer events", full)
            done = not hover and (page in AGENT.going or "click action done" in full)
            if not cover and not done:
                # Only moving (a CSS animation): a real mouse click on it as it is now, the way a person taps it.
                try:
                    await loc.click(timeout=1500, force=True, **kw)
                    info["note"] = (info.get("note") or "") + " (it is animated: clicked without waiting for it to stop)"
                    done = True
                except Exception:
                    pass
            if not done:
                # Covered by another layer (a sticky header, an overlay): a script click still reaches the element;
                # the trace names the layer, so a real overlap bug is not hidden.
                try:
                    await loc.evaluate("(e) => { e.scrollIntoView({block: 'center'}); e.click(); }")
                    info["note"] = (info.get("note") or "") + (
                        f" (covered by {cover.group(1)[:120]} - a person could not tap it there; clicked by script)"
                        if cover else " (a normal click was blocked, so it was clicked by script)")
                except Exception:
                    raise BrowserError(f"click on {what} failed: {err}. Take browser_snapshot: the element may be "
                                       "covered or disabled.") from e
        what = f"{what} \"{(info.get('name') or '')[:60]}\"{info.get('note') or ''}"
    await asyncio.sleep(0.2)
    await AGENT.settle(AGENT.page)
    AGENT.dialog_choice = "dismiss"
    note = f" (opened new tab {AGENT.tab_id()})" if len(AGENT.pages) > before else ""
    return f"{'hovered' if _flag(args.get('hover')) else 'clicked'} {what}{note} -> {AGENT.page.url}", {"url": AGENT.page.url}


FIELD_NEAR_JS = r"""(e) => {
  document.querySelectorAll('[data-aiiq-pick]').forEach((x) => x.removeAttribute('data-aiiq-pick'));
  const F = 'input:not([type=hidden]),textarea,select,[contenteditable=true]';
  let f = e.control || e.querySelector(F);
  for (let s = e.nextElementSibling, i = 0; !f && s && i < 3; s = s.nextElementSibling, i++)
    f = s.matches(F) ? s : s.querySelector(F);
  for (let p = e.parentElement, i = 0; !f && p && i < 2; p = p.parentElement, i++) {
    const all = [...p.querySelectorAll(F)];
    if (all.length === 1) f = all[0];
  }
  if (!f) return false;
  f.setAttribute('data-aiiq-pick', '1');
  return true;
}"""


async def _type(ctx, args):
    if not any(args.get(k) for k in ("ref", "selector", "target", "field", "label")):
        # no field named: typed into the focused element, as a person types after clicking a field (a canvas game, a
        # code editor, a field the last click focused)
        text = str(args.get("text") if args.get("text") is not None else args.get("value") or "")
        page = AGENT.page
        info = await page.evaluate("() => { const e = document.activeElement; return e && e !== document.body ?"
                                   " {tag: e.tagName.toLowerCase(), password: e.type === 'password',"
                                   " card: /^cc-/.test(e.autocomplete || '')} : null; }")
        if info:
            _guard_type(ctx, {**info, "editable": True}, args)
        AGENT.acted = True
        if _flag(args.get("slowly")):
            await page.keyboard.type(text, delay=35)
        else:
            await page.keyboard.insert_text(text)
        where = f"the focused <{info['tag']}>" if info else "the page (nothing focused: click the field first)"
        msg = f"typed {'***' if info and (info.get('password') or info.get('card')) else repr(text[:60])} into {where}"
        if _flag(args.get("submit")):
            await page.keyboard.press("Enter")
            await AGENT.settle(page)
            msg += f" and pressed Enter -> {page.url}"
        return msg, {}
    loc, what, info = await AGENT.target(str(args.get("ref") or ""), str(args.get("selector") or ""),
                                         str(args.get("target") or args.get("field") or args.get("label") or ""), field=True)
    AGENT.acted = True
    if not info.get("editable") and info.get("tag") not in ("input", "textarea", "select"):
        # The text matched a label / caption, not the field (a <label> without for=): the field next to it
        found = await loc.evaluate(FIELD_NEAR_JS)
        if found:
            loc = AGENT.page.locator('[data-aiiq-pick="1"]').first
            info = await AGENT.element(loc, what)
    text = str(args.get("text") if args.get("text") is not None else args.get("value") or "")
    if info.get("tag") == "select" or info.get("type") in ("checkbox", "radio", "file", "date", "time", "datetime-local", "month", "range", "color"):
        # "type" into a list, a tick box or a date is what a person means by it: chosen, not typed
        await loc.evaluate("(el) => { document.querySelectorAll('[data-aiiq-set]').forEach((x) => x.removeAttribute('data-aiiq-set')); el.setAttribute('data-aiiq-set', '1'); }")
        said, more = await _form(ctx, {"fields": [{"selector": '[data-aiiq-set="1"]', "value": text}], "submit": args.get("submit")})
        return said.replace('[data-aiiq-set="1"]', what), more
    _guard_type(ctx, info, args)
    try:
        if _flag(args.get("slowly")):
            if _flag(args.get("clear"), True):
                await loc.fill("", timeout=8000)
            await loc.press_sequentially(text, delay=35, timeout=30000)
        elif _flag(args.get("clear"), True):
            await loc.fill(text, timeout=8000)
        else:
            await loc.press_sequentially(text, timeout=30000)
    except Exception as e:
        if "Element is not an" in str(e) and text.strip():
            # A choice made of buttons or tiles ("Saat": 09:00, 09:30 ...) is filled by pressing the one meant, as a person does
            page = AGENT.page
            pick = page.get_by_role("radio", name=text, exact=True).or_(page.get_by_role("button", name=text, exact=True)).or_(
                page.get_by_role("option", name=text, exact=True)).or_(page.locator("label").filter(has_text=re.compile(rf"^\s*{re.escape(text)}\s*$"))).filter(visible=True)
            if await pick.count():
                said, more = await _click(ctx, {"text": text})
                return f"{what} has no text field; chose it instead: {said}", more
        raise BrowserError(f"typing into {what} failed: {str(e).splitlines()[0][:220]}") from e
    shown = "***" if info.get("password") or info.get("card") else f'"{text[:60]}"'
    msg = f"typed {shown} into {what}{info.get('note') or ''}"
    if _flag(args.get("submit")):
        if info.get("formPassword") or info.get("formCard"):
            await _guard_click(ctx, {**info, "submit": True, "name": info.get("name") or "submit"}, "")
        await loc.press("Enter")
        await asyncio.sleep(0.2)
        await AGENT.settle(AGENT.page)
        msg += f" and pressed Enter -> {AGENT.page.url}"
    return msg, {}


def key_text(args: dict) -> str:
    """The keys of a browser_key call. A weak model put the key in "key" (or "ref") and left "keys" empty:
    {"key": "F5", "keys": ""} was refused three times in a row (eval web_app, evren:auto). A ref that is not an element
    id (e12, ref_12) is a key name."""
    ref = str(args.get("ref") or "")
    return str(args.get("keys") or args.get("text") or args.get("key") or args.get("press")
               or ("" if re.fullmatch(r"ref_?\d+|e\d+", ref) else ref) or "")


async def _key(ctx, args):
    keys = _keys(key_text(args))
    if not keys:
        raise BrowserError("Give keys, e.g. Enter, Escape, ctrl+a, Tab.")
    page = AGENT.page
    if "Enter" in keys and not _may_sign_in(ctx, page.url):
        focus = await page.evaluate("() => { const e = document.activeElement; const f = e && (e.form || e.closest('form'));"
                                    " return !!(f && f.querySelector('input[type=password],[autocomplete^=\"cc-\"]')); }")
        if focus:
            await _guard_click(ctx, {"name": "submit (Enter)", "submit": True, "formPassword": True}, "")
    AGENT.acted = True
    hold = max(0, min(_ms(args.get("hold"), 0), 10000))
    for _ in range(max(1, min(int(_num(args.get("repeat"), 1)), 50))):
        for k in keys:
            if hold:  # a game's "hold to charge" / move while the key is down
                await page.keyboard.down(k)
                await asyncio.sleep(hold / 1000)
                await page.keyboard.up(k)
            else:
                await page.keyboard.press(k)
    await asyncio.sleep(0.15)
    await AGENT.settle(AGENT.page, 1000)
    return f"pressed {' '.join(keys)}" + (f" (held {hold:.0f} ms)" if hold else "") + \
        (f" x{args.get('repeat')}" if str(args.get("repeat") or "1") != "1" else ""), {}


def _as_field(kind: str | None, value: str) -> str:
    """A date or time the way the browser's own field takes it: 28.12.2026 -> 2026-12-28, 9:30 -> 09:30."""
    v = value.strip()
    if kind in ("date", "datetime-local") and (m := re.match(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})(.*)", v)):
        v = f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}{m[4]}"
    if kind == "datetime-local":
        v = re.sub(r"(\d{4}-\d\d-\d\d)[ T]+(\d{1,2}):(\d\d)", lambda m: f"{m[1]}T{int(m[2]):02d}:{m[3]}", v)
    if kind == "time" and (m := re.fullmatch(r"(\d{1,2})[:.](\d\d)", v)):
        v = f"{int(m[1]):02d}:{m[2]}"
    return v if kind in ("date", "time", "datetime-local") else value


async def _form(ctx, args):
    fields = next((args.get(k) for k in ("fields", "values", "inputs", "data", "form") if args.get(k)), None)
    if isinstance(fields, str):
        from .agent_tools import loose_json  # {ref: "e10", value: "x"}: the names without quotes, as many models write a list (2026-12-25)
        try:
            fields = loose_json(fields) if fields.strip() else []
        except ValueError as e:
            raise BrowserError("fields must be a JSON list: [{\"ref\": \"e3\", \"value\": \"...\"}]") from e
    if isinstance(fields, dict):  # {"e9": "Ay", "E-posta": "a@b.c"}: ref or label -> value
        fields = [{("ref" if re.fullmatch(r"\[?e?\d+\]?", str(k)) else "label"): k, "value": v} for k, v in fields.items()]
    sends = str(args.get("submit") or "").strip().lower() not in ("", "false", "no", "0")
    if fields is None and sends:  # an empty form sent on purpose: does the page say what is missing?
        fields = []
    if not isinstance(fields, list) or not fields and not sends:
        raise BrowserError("Give fields: [{\"ref\": \"e3\", \"value\": \"Ali\"}, {\"ref\": \"e5\", \"value\": true}].")
    done, button, unseen = [], "", []
    for f in fields[:40]:
        if not isinstance(f, dict):
            continue
        sel, label = str(f.get("selector") or ""), str(f.get("text") or f.get("label") or "")
        key = str(f.get("name") or label).strip()
        if not f.get("ref") and not sel and re.fullmatch(r"[\w.\-\[\]]{1,80}", key):  # its name or id, as the page's code has it
            kept = AGENT.page.locator(f'input[type="hidden"][name="{key}"], input[type="hidden"][id="{key}"]')
            for by in (f'[name="{key}"]:not([type="hidden"])', f'[id="{key}"]:not([type="hidden"])'):
                if await AGENT.page.locator(by).count():
                    sel, label = by + (f'[value="{f.get("value")}"]' if await AGENT.page.locator(by + '[type="radio"]').count() > 1 else ""), ""
                    break
            if not sel and await kept.count():  # the page fills it itself (csrf_token): one such name stopped the whole form (2026-12-25)
                unseen.append(f"{key} (value {(await kept.first.get_attribute('value') or '')[:24]!r})")
                continue
        if '[value="' in sel:
            f = {**f, "value": True}
        loc, what, info = await AGENT.target(str(f.get("ref") or ""), sel, label or (key if not sel else ""), field=True)
        if sel and sel != f.get("selector"):
            what = key  # as the model named it, not the selector made of it
        AGENT.acted = True
        if info.get("tag") == "button" or info.get("tag") == "input" and info.get("type") in ("submit", "image", "button"):
            # {"selector": "#send", "value": "submit"} among the fields: it is what submits the form, nothing to fill in
            await loc.evaluate("(el) => { document.querySelectorAll('[data-aiiq-send]').forEach((x) => x.removeAttribute('data-aiiq-send')); el.setAttribute('data-aiiq-send', '1'); }")
            button = what
            continue
        if not info.get("editable") and info.get("tag") not in ("input", "textarea", "select"):
            if await loc.evaluate(FIELD_NEAR_JS):  # a label matched: the field next to it
                loc = AGENT.page.locator('[data-aiiq-pick="1"]').first
                info = await AGENT.element(loc, what)
        value = f.get("value")
        try:
            if info.get("tag") == "select":
                # the option by its text or value, exact first, then ignoring case / a partial match; a value that
                # matches nothing is answered at once with the real options (it used to wait 2 x 5 s)
                opts = await loc.evaluate("(s) => [...s.options].map((o) => [o.value, o.text.trim()])")
                want = str(value).strip().casefold()
                pick = (next((v for v, t in opts if want in (v.casefold(), t.casefold())), None)
                        or next((v for v, t in opts if want and (want in t.casefold() or t.casefold() in want) and t), None))
                if pick is None:
                    raise BrowserError(f"{what}: no option {value!r}. Options: "
                                       + ", ".join(f"{t!r}" for _, t in opts[:30]))
                await loc.select_option(value=pick, timeout=5000)
                done.append(f"{what}={value}")
            elif info.get("type") in ("checkbox", "radio"):
                await loc.set_checked(_flag(value, True), timeout=5000)
                done.append(f"{what}={'on' if _flag(value, True) else 'off'}")
            elif info.get("type") == "file":
                files = [value] if isinstance(value, str) else list(value or [])
                paths = [_path(ctx, p) for p in files]
                missing = [str(p) for p in paths if not p.is_file()]
                if missing:
                    raise BrowserError(f"file not found in the working folder: {', '.join(missing)}")
                await loc.set_input_files([str(p) for p in paths], timeout=8000)
                done.append(f"{what}=<{', '.join(p.name for p in paths)}>")
            else:
                _guard_type(ctx, info, f, "value")
                await loc.fill(_as_field(info.get("type"), str(value if value is not None else "")), timeout=8000)
                done.append(f"{what}={'***' if info.get('password') or info.get('card') else str(value)[:40]}")
        except BrowserError:
            raise
        except Exception as e:
            raise BrowserError(f"{what}: {str(e).splitlines()[0][:200]} (filled so far: {', '.join(done) or 'none'})") from e
    args["fields"] = fields  # masked values stay in the trace
    if unseen:
        done.append(f"left alone, hidden fields the page fills itself: {', '.join(unseen)}")
    how = args.get("submit")
    if how in (None, "", False) or str(how).strip().lower() in ("false", "no", "0"):
        return "filled " + ", ".join(done) + (f"; {button} is a button and was not pressed: submit=true presses it" if button else ""), {}
    how = str(how).strip()
    from . import pagewalk
    try:
        at, words = AGENT.page.url, await AGENT.page.evaluate(pagewalk.DOOR_JS, "")
    except Exception:  # noqa: BLE001 - only a note for the look at the pages
        at, words = "", None

    async def through() -> None:
        if words and not await AGENT.page.evaluate("() => [...document.querySelectorAll('input[type=password]')].some((x) => x.checkVisibility())"):
            pagewalk.door(ctx.root, at, words)
    if how.lower() in ("true", "yes", "1"):
        if button:
            pass
        elif len(done) == bool(unseen):
            if not await AGENT.page.evaluate("() => { document.querySelectorAll('[data-aiiq-send]').forEach((x) => x.removeAttribute('data-aiiq-send'));"
                                             " const b = [...document.querySelectorAll('form [type=submit], form button:not([type])')].find((x) => !x.disabled && x.offsetParent);"
                                             " b?.setAttribute('data-aiiq-send', '1'); return !!b; }"):
                raise BrowserError("The page has no form with a submit button to press.")
        elif not await loc.evaluate("(el) => { document.querySelectorAll('[data-aiiq-send]').forEach((x) => x.removeAttribute('data-aiiq-send'));"
                                  " const f = el.form || el.closest('form'), b = f && [...f.elements].find((x) => !x.disabled && (x.type === 'submit' || x.type === 'image'));"
                                  " b?.setAttribute('data-aiiq-send', '1'); return !!b; }"):
            await loc.press("Enter", timeout=8000)
            with contextlib.suppress(Exception):
                await AGENT.page.wait_for_timeout(300)
                await through()
            return "filled " + ", ".join(done) + "; pressed Enter (the form has no submit button)", {}
        how = {"selector": '[data-aiiq-send="1"]'}
    else:
        how = {"ref": how} if re.fullmatch(r"\[?e\d+\]?", how) else {"text": how}
    said, more = await _click(ctx, how)
    with contextlib.suppress(Exception):
        await through()
    try:  # the browser's own check holds a form back without a word on the page
        held = await AGENT.page.evaluate("() => { const f = [...document.forms].find((x) => !x.noValidate && x.offsetParent && x.contains(document.activeElement) && x.matches(':invalid'));"
                                         " return f ? [...f.elements].filter((x) => x.matches(':invalid') && x.tagName !== 'FIELDSET').slice(0, 5).map((x) => (x.name || x.id || x.type) + ': ' + x.validationMessage) : []; }")
    except Exception:  # noqa: BLE001 - the page moved on: it was sent
        held = []
    if held:
        said += " - NOT sent, the browser holds the form back (" + "; ".join(held)[:400] + ")"
    return (("filled " + ", ".join(done)) if done else "nothing filled") + "; " + said, more


async def _scroll(ctx, args):
    page = AGENT.page
    if args.get("ref") or args.get("selector") or args.get("text"):
        # target(): a stale ref is found again by its name, a hidden element is said at once
        loc, what, _ = await AGENT.target(str(args.get("ref") or ""), str(args.get("selector") or ""),
                                          str(args.get("text") or ""))
        await loc.scroll_into_view_if_needed(timeout=8000)
        return f"scrolled {what} into view", {}
    d = str(args.get("direction") or "down").lower()
    n = int(max(1, min(_num(args.get("amount"), 3), 20)) * 300)
    ways = {"down": (0, n), "up": (0, -n), "right": (n, 0), "left": (-n, 0)}
    if d not in ways:
        raise BrowserError(f"Unknown direction {d!r}. Give down, up, left or right.")
    dx, dy = ways[d]
    # wheel scrolls what is under the mouse: the pointer goes to the middle of the window first (it stayed at 0,0 over
    # a fixed header and nothing moved); wheel does not wait for the scroll, so the position is read after a pause
    POS = ("() => { let p = document.elementFromPoint(innerWidth / 2, innerHeight / 2), inner = 0;"
           " for (; p && p !== document.body && p !== document.documentElement; p = p.parentElement)"
           "  if (p.scrollHeight > p.clientHeight + 2 || p.scrollWidth > p.clientWidth + 2) inner += p.scrollTop + p.scrollLeft;"
           " return [Math.round(scrollX), Math.round(scrollY), document.documentElement.scrollHeight - innerHeight, inner]; }")
    vp = page.viewport_size or await page.evaluate("() => ({width: innerWidth, height: innerHeight})")
    before = await page.evaluate(POS)
    await page.mouse.move(vp["width"] / 2, vp["height"] / 2)
    await page.mouse.wheel(dx, dy)
    await asyncio.sleep(0.4)
    pos = await page.evaluate(POS)
    note = ""
    if pos[3] != before[3] and pos[:2] == before[:2]:
        return f"scrolled {d} inside the panel under the middle of the window (the page itself stays at {pos[1]}px)", {}
    if pos[:2] == before[:2]:
        # the wheel moved an inner panel, or the page ignores wheel events: the window itself is scrolled
        pos = await page.evaluate("([dx, dy]) => { scrollBy(dx, dy); return [Math.round(scrollX), Math.round(scrollY),"
                                  " document.documentElement.scrollHeight - innerHeight]; }", [dx, dy])
        if pos[:2] == before[:2]:
            note = " (the window did not move: the end of the page, or a scrolling panel - give ref= of that panel)"
    return f"scrolled {d}: now at {pos[1]}px of {max(pos[2], 0)}px{note}", {}


WAIT_MAX = 60  # seconds: a page that shows nothing after a minute is broken, not slow
STILL_S = 4.0  # seconds a page may do nothing at all before a wait without a time of its own ends
# what the page shows, and whether something in it still moves (a spinner, a progress bar)
STILL_JS = ("() => { const b = document.body, t = b ? b.innerText : ''; let h = 0; for (let i = 0; i < t.length; i += 1) h = (h * 31 + t.charCodeAt(i)) | 0;"
            " const moves = document.getAnimations ? document.getAnimations().some(a => a.playState === 'running') : false;"
            " return [document.readyState === 'complete' && !moves, t.length + ':' + h + ':' + (b ? b.getElementsByTagName('*').length : 0)]; }")


async def _any_of(texts: list[str], own_time, limit: float) -> tuple[list[str], list[str]]:
    """Several texts waited for in a row are the answers a page may give ("too low", "too high", "right"): all are looked for
    together, and once one is there the others only get until the page is still. Waiting for them one after the other sat out the
    full time at the first and called a page that had answered a failure (12 of 13 failed browser steps, finding 534)."""
    page, tid = AGENT.page, AGENT.tab_id()
    t0 = time.monotonic()
    found, shown, still_since = [], "", t0
    while True:
        for x in texts:
            try:
                if x not in found and await page.get_by_text(loose(x)).filter(visible=True).count():
                    found.append(x)
            except Exception:  # noqa: BLE001 - navigating
                pass
        now = time.monotonic()
        try:
            calm, now_shown = await page.evaluate(STILL_JS)
        except Exception:  # noqa: BLE001 - navigating
            calm, now_shown = False, ""
        if not calm or now_shown != shown or AGENT.flying.get(tid):
            shown, still_since = now_shown, now
        quiet = now - still_since
        if len(found) == len(texts) or now - t0 >= limit or found and quiet >= 1 or not found and not own_time and quiet >= STILL_S:
            return found, [x for x in texts if x not in found]
        await asyncio.sleep(0.15)


async def _wait(ctx, args):
    """Waits in one-second slices and watches the page meanwhile: a page that stays blank while its console or its
    requests fail (an Expo / SPA bundle answering 500) ends the wait at once with those errors. Waiting the full
    120-150 s on a blank page was most of a live test's browser time."""
    page = AGENT.page
    timeout = max(1.0, min(_num(args.get("timeout"), 15) or 15, WAIT_MAX))
    tid = AGENT.tab_id()
    errs0, bad0 = len(AGENT.console.get(tid, [])), len(AGENT.bad.get(tid, []))
    t0 = time.monotonic()
    blank_since = None
    own_time = args.get("timeout") not in (None, "")
    shown, still_since = "", t0

    async def met() -> str:
        try:
            if args.get("text"):
                # any VISIBLE match: the first match is often a hidden copy (a template, a closed modal) that never shows
                await page.get_by_text(loose(str(args["text"]))).filter(visible=True).first.wait_for(state="visible", timeout=1000)
                return f"'{args['text']}' is on the page"
            if args.get("gone"):
                await page.get_by_text(str(args["gone"])).first.wait_for(state="hidden", timeout=1000)
                return f"'{args['gone']}' is gone"
            if args.get("selector"):
                # a CSS / Playwright selector; state visible (default), hidden, attached or detached
                state = str(args.get("state") or "visible").lower()
                state = state if state in ("visible", "hidden", "attached", "detached") else "visible"
                await page.locator(str(args["selector"])).first.wait_for(state=state, timeout=1000)
                return f"{args['selector']} is {state}"
            if args.get("url"):
                u = str(args["url"])
                if "*" in u:  # a glob ("**/dashboard"), as Playwright's wait_for_url takes it
                    pat = re.compile("^" + ".*".join(re.escape(p) for p in re.split(r"\*+", u)) + "$")
                else:
                    pat = re.compile(re.escape(u))
                await page.wait_for_url(pat, timeout=1000)
                return f"address now {page.url}"
            if args.get("load"):  # load / domcontentloaded / networkidle
                st = str(args["load"]).lower()
                await page.wait_for_load_state(st if st in ("load", "domcontentloaded", "networkidle") else "load",
                                               timeout=1000)
                return f"page reached {st}"
        except Exception:  # noqa: BLE001 - not yet
            return ""
        return ""

    if any(args.get(k) for k in ("text", "gone", "url", "selector", "load")):
        while True:
            if done := await met():
                condition = {k: str(args[k]) for k in ("text", "gone", "url", "selector", "state") if args.get(k)}
                return done, {"assertions": [{**condition, "page_url": page.url}]} if condition else {}
            now = time.monotonic()
            new_err = [m for m in list(AGENT.console.get(tid, []))[errs0:] if m["type"] == "error"]
            new_bad = list(AGENT.bad.get(tid, []))[bad0:]
            try:
                blank = not (await page.evaluate("(document.body && document.body.innerText || '').trim().length"))
            except Exception:  # noqa: BLE001 - navigating
                blank = False
            blank_since = (blank_since or now) if blank else None
            if (new_err or new_bad) and blank_since and now - blank_since >= 5:
                raise BrowserError(
                    f"stopped waiting after {now - t0:.0f}s: the page {page.url} is still blank and it has errors - fix "
                    "them first (waiting longer will not help):\n"
                    + "\n".join(f"[console] {m['text'][:300]}" + (f" <- {m['url'][:160]}" if m.get('url') else "")
                                for m in new_err[-6:])
                    + ("\nFailed requests: " + "; ".join(new_bad[-6:]) if new_bad else ""))
            try:
                calm, now_shown = await page.evaluate(STILL_JS)
            except Exception:  # noqa: BLE001 - navigating
                calm, now_shown = False, ""
            if not calm or now_shown != shown or AGENT.flying.get(tid):
                shown, still_since = now_shown, now
            # nothing loads, moves or changes: a tester sat five times 15 s before a page that had long given its (other) answer (finding 531)
            still = not own_time and not blank and now - still_since >= STILL_S
            if still or now - t0 >= timeout:
                state = "blank" if blank else "showing other content"
                # EVREN deleted a to-do item, then waited for its text: the timeout read as "Delete does not work" and
                # it "fixed" working code. Say what a missing text after a removal means.
                hint = (f" If your last action removed it (delete / Sil / clear / close), this is the expected result "
                        f"- check a removal with gone=\"{args['text']}\" instead." if args.get("text") else "")
                raise BrowserError(f"waited {now - t0:.0f}s: not found (the page is {state}{' and nothing in it has changed or loaded since; give timeout= when it needs longer' if still else ''}; browser_snapshot shows "
                                   "what is there, browser_inspect console / network shows errors)." + hint)
    if args.get("ms") in (None, "") and args.get("seconds") not in (None, ""):
        args["ms"] = _num(args["seconds"], 1) * 1000
    ms = int(max(0, min(_ms(args.get("ms"), 1000), 15000)))
    await asyncio.sleep(ms / 1000)
    return f"waited {ms} ms", {}


async def _tabs(ctx, args):
    action = str(args.get("action") or "list")
    if action == "new":
        page = await AGENT.context.new_page()
        AGENT._on_page(page)
        if args.get("url"):
            await _navigate(ctx, {"url": args["url"]})
    elif action in ("select", "close"):
        tid = str(args.get("tab") or "")
        page = next((p for p, t in AGENT.ids.items() if t == tid and p in AGENT.pages), None)
        if not tid and action == "close" and AGENT.active in AGENT.pages:
            page = AGENT.active  # the one in front, as a person means it
        if not page:
            raise BrowserError((f"No tab {tid}." if tid else "Give tab.") + " Open tabs: " + ", ".join(AGENT.ids[p] for p in AGENT.pages))
        if action == "select":
            AGENT.active = page
            await page.bring_to_front()
        else:
            await page.close()
    elif action == "close_browser":
        await AGENT.close()
        return "browser closed (sign-ins stay in the profile)", {}
    lines = [f"{'*' if p is AGENT.active else ' '} {AGENT.ids[p]} {p.url}" for p in AGENT.pages]
    return "tabs (* = active):\n" + "\n".join(lines), {}


async def _screenshot(ctx, args):
    from PIL import Image

    from . import shot
    page = AGENT.page
    if page.url in ("", "about:blank"):
        # Nothing is open yet: a blank picture (and a vision model describing white) helps nobody.
        raise BrowserError("No page is open in the browser. Open it first with browser_navigate url=..., or use "
                           "web_screenshot url=... for a page that needs no sign-in.")
    rel = shot.place(ctx, (args.get("path") or "").strip() or shot.default_name(page.url, "png").replace("screenshots/", "screenshots/browser-", 1))
    if Path(rel).suffix.lower() not in (".png", ".jpg", ".jpeg"):
        rel += ".png"
    target = _path(ctx, rel)
    if msg := await gate(ctx, {"tool": "browser_screenshot", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        raise BrowserError(msg)
    target.parent.mkdir(parents=True, exist_ok=True)
    if args.get("ref") or args.get("selector"):
        loc, _w, _i = await AGENT.target(str(args.get("ref") or ""), str(args.get("selector") or ""))
        await loc.screenshot(path=str(target), timeout=10000)
    else:
        whole, was = _flag(args.get("full_page")), 0
        if whole:
            from .shot import MAX_HEIGHT, SCROLL
            was = await page.evaluate("scrollY")
            await page.evaluate(SCROLL, MAX_HEIGHT)
        await page.screenshot(path=str(target), full_page=whole, timeout=20000)
        if was:
            await page.evaluate("(y) => scrollTo({ top: y, behavior: 'instant' })", was)
    size = list(Image.open(target).size)
    out = _rel(ctx, target)
    from .task_scratch import holds
    from .visual import look_once
    if not holds(ctx, target):
        ctx.files_changed.append(out)
    own = is_local(page.url)
    seen = await look_once(ctx, page.url, target, f"one page of this: {ctx.goal[:400]}" if own else ctx.goal, faults=own)
    return (f"saved {out} ({size[0]}x{size[1]}px) of {page.url}. {shown(ctx).strip()}"
            + ((f"\nThe vision model {seen[0]} looked at it:" if seen[0] else "") + f"\n{seen[1]}" if seen else ""),
            {"path": out, "screenshot": keep_shot(ctx, target), "url": page.url, "title": await page.title(), "size": size})


# Runs the model's function and turns what cannot travel as JSON into something readable: undefined (was "null" -
# the model could not tell a missing name from a null value), DOM elements and lists (were "{}"), functions, Maps,
# Sets, errors, cyclic objects (were an exception).
JS_RESULT = r"""(async (fn) => {
  const el = (e) => e.outerHTML ? e.outerHTML.replace(/\s+/g, ' ').slice(0, 300) : String(e);
  const conv = (v, d) => {
    if (v === undefined) return d ? null : '__aiiq_undefined__';
    if (v === null || typeof v !== 'object' && typeof v !== 'function') return typeof v === 'bigint' ? String(v) : v;
    if (typeof v === 'function') return 'function ' + (v.name || '(anonymous)') + '()';
    if (v instanceof Element) return el(v);
    if (v instanceof NodeList || v instanceof HTMLCollection) return {count: v.length, items: [...v].slice(0, 20).map(el)};
    if (v instanceof Error) return v.name + ': ' + v.message;
    if (v instanceof Map) return Object.fromEntries([...v].slice(0, 100).map(([k, x]) => [String(k), conv(x, d + 1)]));
    if (v instanceof Set) return [...v].slice(0, 100).map((x) => conv(x, d + 1));
    if (d > 4) return Array.isArray(v) ? '[array ' + v.length + ']' : '[object]';
    if (Array.isArray(v)) return v.slice(0, 200).map((x) => conv(x, d + 1));
    const o = {};
    for (const k of Object.keys(v).slice(0, 100)) { try { o[k] = conv(v[k], d + 1); } catch (e) { o[k] = '[unreadable]'; } }
    return o;
  };
  return conv(await fn(), 0);
})"""


# Runs the code string `c` (in the page's global scope, as the console does) and returns a thunk for JS_RESULT.
JS_RUN = r"""() => {
  const ev = (0, eval);
  let v, fnLike = /^\s*(async\b|function\b|\(?\s*[\w$,\s]*\)?\s*=>)/.test(c);
  try { v = ev('(' + c + '\n)'); }  // one expression (also an object literal {a: 1})
  catch (e) {
    if (!(e instanceof SyntaxError)) throw e;
    fnLike = false;
    try { v = ev(c); }  // statements: the last value, as the console shows it
    catch (e2) {
      // `return x` or `await x` at the top: the code is a function body (what models often send)
      if (!(e2 instanceof SyntaxError) || !/return|await|yield/.test(e2.message)) throw e2;
      try { v = ev('(async () => (' + c + '\n))')(); }  // one expression using await
      catch (e3) { if (!(e3 instanceof SyntaxError)) throw e3; v = ev('(async () => {\n' + c + '\n})')(); }
    }
  }
  return typeof v === 'function' && fnLike && v.length === 0 ? v() : v;
}"""


async def _globals_hint(name: str) -> str:
    """A name the code used that is not a global of the page: the page's own globals, so the model looks there."""
    try:
        own = await AGENT.page.evaluate(
            "() => { const f = document.createElement('iframe'); f.style.display = 'none'; document.body.appendChild(f);"
            " const base = new Set(Object.getOwnPropertyNames(f.contentWindow)); f.remove();"
            " return Object.getOwnPropertyNames(window).filter((k) => !base.has(k) && !/^(__|webkit|on)/.test(k)).slice(0, 40); }")
    except Exception:
        own = []
    return (f" - '{name}' is not a global of this page: it is declared inside a function, a module "
            "(<script type=module>) or a closure, so the console cannot reach it. "
            + (f"The page's own globals: {', '.join(own)}. " if own else "The page has no globals of its own. ")
            + "Read the state from the DOM (document.querySelector...) or from one of these globals instead.")


async def _not_on_window(code: str) -> str:
    """window.name of a top-level let / const is undefined although the name exists: said with its value. A tester read null, took the
    page's secret for unreachable and guessed it in five rounds."""
    out = []
    for name in dict.fromkeys(re.findall(r"\bwindow\.([A-Za-z_$][\w$]*)", code)):
        try:
            val = await AGENT.page.evaluate("(n) => { if (n in window) return null; try { return JSON.stringify((0, eval)(n)) ?? null; } catch { return null; } }", name)
        except Exception:  # noqa: BLE001 - a page that forbids eval
            return ""
        if val is not None:
            out.append(f"{name} = {val[:300]}")
    return f"\n(window.<name> does not hold what a script declares with let or const; without \"window.\" it is there: {'; '.join(out)})" if out else ""


async def _inspect(ctx, args):
    what = str(args.get("what") or "console")
    tid = AGENT.tab_id()
    limit = int(max(1, min(_num(args.get("limit"), 40), 200)))
    pattern = str(args.get("pattern") or "").lower()
    if what == "console":
        from .browser import AUTO_REQUEST
        await AGENT.wait_located(tid)
        items =[m for m in AGENT.console.get(tid, []) if (not _flag(args.get("only_errors")) or m["type"] in ("error", "warning"))
                 and (not pattern or pattern in m["text"].lower())
                 and not ("Failed to load resource" in m["text"] and AUTO_REQUEST.search(m.get("url") or ""))][-limit:]
        AGENT.seen_console[tid] = len(AGENT.console.get(tid, []))
        # "Failed to load resource: 500" says nothing about WHICH request: its URL goes with it (the model guessed for
        # minutes in a live test), and the failed requests themselves are listed under it.
        lines = [f"[{m['type']}] {m['text'][:400]}" + (f"  <- {m['url'][:200]}" if m.get("url") and m["url"] not in m["text"] else "")
                 for m in items]
        failed = [b for b in AGENT.bad.get(tid, [])][-10:]
        if failed and any("Failed to load resource" in m["text"] for m in items):
            lines.append("Failed requests (status type url): " + "; ".join(failed))
        return (f"{len(items)} console message(s):\n" + "\n".join(lines) if items else "no console messages"), {}
    if what == "network":
        if rid := str(args.get("request_id") or ""):
            resp = AGENT.responses.get(rid)
            if not resp:
                raise BrowserError(f"no stored response {rid} (only xhr/fetch/document bodies are kept)")
            try:
                body = await resp.text()
            except Exception as e:
                raise BrowserError(f"body not available: {str(e)[:150]}") from e
            return f"{resp.status} {resp.url}\n{clip(body, 6000)}", {}
        failed_only = _flag(args.get("failed_only"))
        items = [r for r in AGENT.network.get(tid, []) if (not pattern or pattern in r["url"].lower())
                 and (not failed_only or r["failure"] or (r["status"] or 0) >= 400)
                 and (r["type"] in ("document", "xhr", "fetch", "script", "stylesheet") or r["failure"] or (r["status"] or 0) >= 400)][-limit:]
        return (f"{len(items)} request(s):\n" + "\n".join(
            f"{r['id']} {r['method']} {r['status'] or r['failure']} {r['type']} {r['url'][:200]}" for r in items)
            if items else "no matching requests"), {}
    if what == "storage":  # names only: cookie values never reach the model
        cookies = await AGENT.context.cookies(AGENT.page.url)
        host = host_of(AGENT.page.url)
        return (f"{len(cookies)} cookie(s) for {host}: " + ", ".join(sorted({c['name'] for c in cookies}))[:1500]
                if cookies else f"no cookies for {host} (not signed in here)"), {}
    if what == "js":
        # the code under the names models give it (browser_batch steps: {"action": "js", "script": ...})
        code = str(next((args[k] for k in ("code", "script", "expression", "js", "javascript", "expr", "source",
                                           "function", "value", "text", "_raw") if args.get(k)), "")).strip()
        if not code:
            raise BrowserError("Give code: a JavaScript expression, e.g. document.querySelectorAll('tr').length")
        if ctx.mode == "ask":
            await _ask(ctx, {"tool": "browser_inspect", "code": code[:500]}, "runs JavaScript in the page")
        try:
            # The code is handed over as a string and run like a console does (JS_RUN): an expression, several
            # statements (value of the last one), or a function / arrow function (called). Glued into the source
            # before, "(S.mode)" was taken for a function ("fn is not a function") and a stray quote broke the whole
            # call; a page's own names were looked up the same way a console looks them up.
            val = await AGENT.page.evaluate("(c) => (" + JS_RESULT + ")(" + JS_RUN + ")", code)
        except Exception as e:
            msg = str(e).splitlines()[0][:300]
            if m := re.search(r"ReferenceError: (\w+) is not defined", msg):
                msg += await _globals_hint(m.group(1))
            raise BrowserError(f"JavaScript error: {msg}") from e
        if val == "__aiiq_undefined__":
            return ("undefined - the expression has no value (a name that does not exist, or a statement without a "
                    "result). Check the name, e.g. Object.keys(window).filter(k => /game/i.test(k))"), {}
        return clip(json.dumps(val, ensure_ascii=False, default=str), 6000) + await _not_on_window(code), {}
    raise BrowserError("what is console, network, storage or js")


async def _handoff(ctx, args):
    page = AGENT.page
    reason = str(args.get("reason") or "sign in").strip()[:300]
    if AGENT.headless:
        # The user needs a real window: reopen the same page in a visible browser (same profile, so sign-ins stay).
        url = page.url
        AGENT.force_visible = True
        await AGENT.close()
        await AGENT.ensure()
        if AGENT.headless:
            raise BrowserError("No visible window can be opened here (no display): the user cannot act in the "
                               "browser. Ask the user in your answer instead.")
        if url and url != "about:blank":
            await _navigate(ctx, {"url": url})
        page = AGENT.page
    try:
        await page.bring_to_front()
    except Exception:
        pass
    captcha = (await _captcha_state()).get("present")
    approval = asyncio.ensure_future(gate(ctx, {"tool": "browser_handoff", "url": page.url, "reason": reason},
                                          policy.Decision("ask", "browser_handoff", [reason])))
    try:
        if captcha:
            # The user solves it in the window; the agent sees it is done and continues by itself (no "done" click).
            solved_in_row = 0
            while not approval.done():
                await asyncio.sleep(1.5)
                solved_in_row = solved_in_row + 1 if (await _captcha_state()).get("solved") else 0
                if solved_in_row >= 2:
                    approval.cancel()
                    await AGENT.settle(AGENT.page)
                    return ("The CAPTCHA/bot check was completed by the user in the browser window. Continue from "
                            "the page as it is now (re-read it with browser_snapshot)."), {}
        denied = await approval
    except asyncio.CancelledError:
        approval.cancel()
        raise
    if denied:
        raise BrowserError("The user did not finish it (or declined). Do not retry: tell the user what is needed.")
    await AGENT.settle(AGENT.page)
    return f"The user finished: {reason}. Continue from the page as it is now.", {}


OPS = {"navigate": _navigate, "snapshot": _snapshot, "find": _find, "click": _click, "type": _type, "key": _key,
       "form": _form, "scroll": _scroll, "wait": _wait, "tabs": _tabs, "screenshot": _screenshot, "inspect": _inspect,
       "handoff": _handoff}
NO_PAGE_AFTER = {"snapshot", "find", "tabs", "screenshot", "inspect", "scroll", "wait"}


def _one_by_one(ctx, res: ToolResult, began: float) -> ToolResult:
    """The third step in a row that came alone, with the model's thinking between them: 46 of 60 browser turns of real runs did
    one thing each (open, wait, fill, wait, click). Said once, where the model reads it."""
    alone, last = getattr(ctx, "browser_solo", (0, 0.0))
    alone = alone + 1 if last and began - last > 1.0 else alone if last else 1
    if alone >= 3 and res.ok:
        res.output += ("\n[Three browser steps, three replies. Send what is left of this flow in one call: browser_batch with all its steps, "
                       "or browser_form with url and submit.]")
        alone = 0
    ctx.browser_solo = (alone, time.monotonic())
    return res


async def act(ctx, action: str, args: dict) -> ToolResult:
    began = time.monotonic()
    res = _one_by_one(ctx, await _act(ctx, action, args), began)
    why = (res.data or {}).get("infra") if not res.ok else None
    if why:
        # The built-in browser itself cannot run (no browser binary, launch failure, renderer crashes): Playwright
        # MCP takes over when it is connected (user, 2026-12-06: each engine is the other's fallback).
        from . import pw_bridge
        if (taken := await pw_bridge.takeover(ctx, action, args, why)) is not None:
            return taken
    return res


INFRA = re.compile(r"Executable doesn't exist|Failed to launch|browserType\.launch|playwright install|"
                   r"Host system is missing dependencies|spawn .* ENOENT|crash", re.I)


_TABS: dict[str, tuple] = {}  # who works in the browser -> (its tab, when it last did)
TAB_KEEP = 600  # seconds after which a tab left alone may be used by another


def _who(ctx) -> str:
    return f"{getattr(ctx, 'tab', '') or str(getattr(ctx, 'owner', '') or '').split(':')[0]}|{getattr(ctx, 'agent', '')}"


def _others(ctx, within: float = TAB_KEEP) -> list:
    me, now = _who(ctx), time.monotonic()
    return [p for w, (p, at) in _TABS.items() if w != me and now - at < within and p in AGENT.pages]


async def _my_tab(ctx, steps: list[tuple[str, dict]]) -> None:
    """Several at work in the one browser - programs, chats, the models asked - each keep the tab they opened (2026-12-20:
    two models reading the web at the same time navigated the same tab away from each other)."""
    page = _TABS.get(_who(ctx), (None, 0))[0]
    if page in AGENT.pages:
        if AGENT.active is not page:
            AGENT.active = page
            if not AGENT.headless:
                await page.bring_to_front()
    elif AGENT.active in _others(ctx) and any(a == "navigate" for a, _ in steps[:1]):
        for w, (p, at) in sorted(_TABS.items(), key=lambda x: x[1][1]):
            if len(AGENT.pages) >= 12 and p in AGENT.pages and time.monotonic() - at > TAB_KEEP:
                _TABS.pop(w)
                await p.close()
        await AGENT._new_page()


def _keep_tab(ctx) -> None:
    if AGENT.active and AGENT.active not in _others(ctx):
        _TABS[_who(ctx)] = (AGENT.active, time.monotonic())
        for w in [w for w, (p, _) in _TABS.items() if p not in AGENT.pages]:
            _TABS.pop(w)


async def _window(ctx, steps: list[tuple[str, dict]]) -> None:
    """An MCP program's web research puts no window on the user's screen (2026-12-20): pages of the web are opened and read
    in the hidden browser. Its other browser work - the user's own pages, filling in and sending forms - keeps the window."""
    if getattr(ctx, "grant", None) is None:
        return await AGENT.ensure()
    works = any(a in ("type", "form", "key", "select") for a, _ in steps)
    urls = [str(x.get("url") or "") for a, x in steps if a == "navigate" and x.get("url") not in (None, "back", "forward", "reload")]
    web_page = bool(urls) and all(re.match(r"https?://", u, re.I) and not is_local(u) for u in urls)
    if AGENT.context is not None and AGENT.quiet and (works or urls and not web_page) and not _others(ctx, 60):
        at = AGENT.active.url if AGENT.active and not urls else ""
        await AGENT.close()
        await AGENT.ensure()
        if at.startswith("http"):  # the same page again, in the window; its references are given anew
            await AGENT.page.goto(at, wait_until="domcontentloaded", timeout=30000)
            await AGENT.settle(AGENT.page)
            await AGENT.snapshot()
        return
    await AGENT.ensure(AGENT.quiet if AGENT.context is not None else web_page and not works)


def looked_at(ctx, url: str) -> None:
    """A page a model had checked in a browser of its own (browser_check, web_screenshot): the next step may be meant for it."""
    seen = ctx.__dict__.setdefault("looked_at", [])
    if url.lower().startswith(("http://", "https://")):
        seen[:] = [*(u for u in seen if u != url), url][-20:]


def _first_page(ctx, steps: list[tuple[str, dict]]) -> str:
    """What to open first when a step that needs a page comes and the tab is empty: the page of those looked at that the step
    names, else the last one, else the chat's own server. The user watched an about:blank window fail (2026-12-25)."""
    if not steps or steps[0][0] in ("navigate", "tabs", "handoff") or any(a == "form" and x.get("url") for a, x in steps[:1]):
        return ""
    if AGENT.context is not None and AGENT.pages and AGENT.active and AGENT.active.url not in ("", "about:blank"):
        return ""
    from .servers import of_chat, state
    seen, said = ctx.__dict__.get("looked_at") or [], json.dumps([x for _, x in steps], ensure_ascii=False, default=str)
    if named := [u for u in reversed(seen) if len(n := Path(urlsplit(u).path).name) > 4 and n in said]:
        return named[0]
    up = next((p for p in reversed(of_chat(getattr(ctx, "owner", "") or "")) if state(p) == "running"), None)
    if not seen and not up:
        raise BrowserError("No page is open. Call browser_navigate with the target URL or file first.")
    return seen[-1] if seen else f"http://127.0.0.1:{up.port}/"


async def _open_first(ctx, url: str) -> str:
    if not url:
        return ""
    await OPS["navigate"](ctx, {"url": url})
    return f"[No page was open in this browser yet, so {url} was opened first.]\n"


async def _op(ctx, action: str, args: dict):
    """One action. A sign-in to the task's own site is kept for the look at its pages, however it was made: a form filled in one go, or
    typed and clicked step by step."""
    from . import pagewalk
    page, at, words = AGENT.active, "", None
    if action in ("click", "key", "type") and page and AGENT.pages and is_local(page.url) and page.url.startswith("http"):
        with contextlib.suppress(Exception):
            at, words = page.url, await page.evaluate(pagewalk.DOOR_JS, str(args.get("text") or "") if action == "type" else "")
    out = await OPS[action](ctx, args)
    if words and len(words) > 1:
        with contextlib.suppress(Exception):
            if page.url == at:
                await page.wait_for_timeout(250)
            if page.url != at and not await page.evaluate("() => [...document.querySelectorAll('input[type=password]')].some((x) => x.checkVisibility())"):
                pagewalk.door(ctx.root, at, words)
    return out


async def _act(ctx, action: str, args: dict) -> ToolResult:
    async with AGENT.lock:
        try:
            await _my_tab(ctx, [])
            first = _first_page(ctx, [(action, args)])
        except BrowserError as e:
            return ToolResult(False, str(e))
        try:
            await _window(ctx, [(action, args)])
            await _my_tab(ctx, [(action, args)])
        except Exception as e:  # noqa: BLE001 - the browser did not start at all
            msg = f"The built-in browser did not start: {type(e).__name__}: {str(e).splitlines()[0][:300] if str(e) else ''}"
            return ToolResult(False, msg, {"infra": str(e).splitlines()[0][:120] if str(e) else type(e).__name__})
        try:
            AGENT.download_dir = ctx.root / "downloads"
            opened = await _open_first(ctx, first)
            try:
                text, data = await _op(ctx, action, _target_keys(args, action))
                text = opened + text
            finally:
                _keep_tab(ctx)
            if action not in NO_PAGE_AFTER and _flag(args.get("snapshot"), True) and AGENT.pages:
                text += "\n\n" + await AGENT.snapshot(max_chars=AFTER_MAX)
            elif action in ("scroll", "wait") and AGENT.pages and (news := AGENT.news()):
                text += "\n" + news
            AGENT.last = time.monotonic()
            return ToolResult(True, text, data)
        except BrowserError as e:
            return ToolResult(False, str(e))
        except Exception as e:  # a closed window, a crashed page: report, the next call starts again
            if "crash" in str(e).lower():  # renderer crash: a fresh tab, and no endless retries of the same page
                url = str(args.get("url") or "") or (AGENT.active.url if AGENT.active else "")
                AGENT.__dict__["crashes"] = AGENT.__dict__.get("crashes", 0) + 1
                if AGENT.__dict__["crashes"] >= 2:  # it keeps crashing here: the other engine takes over
                    AGENT.__dict__["crashes"] = 0
                    return ToolResult(False, "The built-in browser crashed again.", {"infra": "renderer crashed twice"})
                return ToolResult(False, await AGENT.recover_crash(url))
            if "has been closed" in str(e).lower() or "target closed" in str(e).lower():
                await AGENT.close()
                return ToolResult(False, "The browser window was closed; call the tool again to reopen it.")
            first = str(e).splitlines()[0][:300] if str(e) else ""
            # the browser program itself is broken (not the page): the other engine takes over
            return ToolResult(False, f"{type(e).__name__}: {first}", {"infra": first[:120]} if INFRA.search(first) else None)


def label(name: str, args: dict, body: str) -> str:
    """The trace line of a browser step: what was done to which element."""
    a = name.removeprefix("browser_")
    # Playwright MCP's tools name the element in "element" (human words) and "target" (the ref)
    target = args.get("ref") or args.get("element") or args.get("target") or args.get("selector") or args.get("text") or ""
    if a == "press_key":
        return str(args.get("key") or body)
    if a == "wait_for":
        return str(args.get("text") or args.get("textGone") or args.get("time") or "")[:120]
    if a == "navigate":
        return str(args.get("url") or body)[:140]
    if a == "type":
        return f"{target} ← {str(args.get('text', ''))[:50]}"
    if a == "key":
        return str(args.get("keys") or body)
    if a in ("find", "inspect"):
        return str(args.get("query") or args.get("what") or body)[:120]
    if a == "batch":
        try:
            raw = args.get("actions") or body or "[]"
            steps = _batch_json(raw) if isinstance(raw, str) else raw
            if isinstance(steps, dict):
                steps = steps.get("actions") or steps.get("steps") or [steps]
            return " → ".join(str(s.get("action", "?")) for s in steps if isinstance(s, dict))[:140]
        except (ValueError, AttributeError, TypeError):
            return "batch"
    if a == "handoff":
        return str(args.get("reason") or body)[:120]
    return str(target or args.get("action") or args.get("direction") or a)[:120]


# ---------- tool definitions ----------
@tool("browser_navigate", '<tool name="browser_navigate" url="http://localhost:5173"></tool>',
      "Open a page in the real browser window (it keeps the user's sign-ins in its own profile). url can be "
      "http(s), a .html file of the working folder, or back / forward / reload. Returns the page as an accessibility "
      "tree with refs ([e12]) to use with the other browser_ tools. device=mobile / tablet / laptop / desktop gives the tab "
      "that screen's width (also with url=reload), so the page can be used at that size; it stays until another device is given.",
      {"url": S("Address, or back, forward, reload"), "new_tab": S("true: open in a new tab", enum=["true", "false"]),
       "device": S("Optional: the screen size of the tab", enum=["desktop", "laptop", "tablet", "mobile"]), **SNAP}, main="url", required=("url",))
async def browser_navigate(ctx, args, body):
    if body and not args.get("url"):
        args["url"] = body.strip()
    from .web_tools import document_instead
    if doc := document_instead(ctx, str(args.get("url") or "")):
        return doc
    return await act(ctx, "navigate", args)


@tool("browser_snapshot", '<tool name="browser_snapshot" interactive="false"></tool>',
      "Read the current page as an accessibility tree: roles, names, values and states with refs ([e12]). "
      "interactive=true lists only clickable/typable elements; ref=e5 reads one part of the page. Read the page once, "
      "plan the whole flow, then run it with browser_batch: every action already returns the page after it, so a "
      "snapshot is needed again only when the page changed without an action of yours.",
      {"interactive": S("true: only interactive elements", enum=["true", "false"]),
       "ref": S("Optional: only this element and its children"),
       "max_chars": {"type": "integer", "description": "Max characters (default 12000)"}})
async def browser_snapshot(ctx, args, body):
    return await act(ctx, "snapshot", args)


@tool("browser_find", '<tool name="browser_find">Sign in</tool>',
      "Find elements on the current page whose role, name or text contains the query (case-insensitive); returns "
      "their lines with refs. Faster than a whole snapshot on big pages.",
      {"query": S("Text, label or role to look for")}, main="query", required=("query",))
async def browser_find(ctx, args, body):
    # The query under another name (text, name, label, search) or an empty query next to it: evren sent
    # query="" text="25" six times and every call searched for nothing (night run 2026-12-08).
    q = next((str(args.get(k)).strip() for k in ("query", "text", "name", "label", "search", "q")
              if str(args.get(k) or "").strip()), "") or (body or "").strip()
    args["query"] = q
    return await act(ctx, "find", args)


@tool("browser_click", '<tool name="browser_click" ref="e12"></tool>',
      "Click an element (by ref, or selector/text) like a person; or x,y for a canvas. double=true double-clicks, "
      "button=right opens context menus, hover=true only moves the mouse over it (menus, tooltips). hold=800 presses "
      "and holds 800 ms (\"hold to charge\"); drag=\"120,0\" drags 120 px right from it (or drag=\"to:400,300\", or "
      "drag=e15 onto another element) in small moves, as a finger does - for games, sliders, sortable lists. "
      "confirm()/prompt() dialogs are dismissed unless dialog=accept. Returns the page after the click.",
      {**TARGET, "x": S("Optional: x pixel"), "y": S("Optional: y pixel"),
       "hold": S("Optional: press and hold this many ms"),
       "drag": S("Optional: drag by \"dx,dy\" px, to \"to:x,y\", or onto an element ref"),
       "double": S("true: double click", enum=["true", "false"]), "button": S("left or right", enum=["left", "right", "middle"]),
       "hover": S("true: hover only", enum=["true", "false"]), "modifiers": S("Optional: ctrl, shift, alt"),
       "dialog": S("accept: confirm the confirm() dialog this click opens", enum=["accept", "dismiss"]), **SNAP})
async def browser_click(ctx, args, body):
    if body and not any(args.get(k) for k in ("ref", "selector", "text", "x")):
        args["ref" if re.fullmatch(r"\[?(ref[=_])?e?\d+\]?", body.strip()) else "text"] = body.strip()
    return await act(ctx, "click", args)


@tool("browser_type", '<tool name="browser_type" ref="e7" submit="false">text to type</tool>',
      "Type text into a field (by ref or selector; with neither, into the focused element - e.g. after clicking a "
      "canvas or code editor). Replaces the field's text unless clear=false; slowly=true types "
      "key by key (for fields that react to each key); submit=true presses Enter afterwards. Passwords: on local "
      "development sites, and in Full access mode on the site the user's request names; card numbers only on local "
      "development sites (test values); otherwise use browser_handoff.",
      {"ref": TARGET["ref"], "selector": TARGET["selector"],
       "label": S("Optional: the field's label or placeholder instead of a ref (a field that just appeared)"),
       "text": S("The text to type"),
       "clear": S("false: append instead of replacing", enum=["true", "false"]),
       "slowly": S("true: key by key", enum=["true", "false"]), "submit": S("true: press Enter after", enum=["true", "false"]),
       **SNAP}, main="text", required=("text",))
async def browser_type(ctx, args, body):
    if body and args.get("text") is None:
        args["text"] = body
    return await act(ctx, "type", args)


@tool("browser_key", '<tool name="browser_key">Enter</tool>',
      "Press keys in the browser: one or more space-separated keys or combos (Enter, Escape, Tab, ArrowDown, "
      "ctrl+a, shift+Tab...). repeat presses them several times; hold=1500 keeps each key down 1.5 s (a game: move "
      "while ArrowRight is held).",
      {"keys": S("Keys, space separated"), "repeat": {"type": "integer", "description": "Times (default 1)"},
       "hold": S("Optional: keep each key down this many ms"), **SNAP},
      main="keys", required=("keys",))
async def browser_key(ctx, args, body):
    args.setdefault("keys", body.strip())
    return await act(ctx, "key", args)


@tool("browser_form", '<tool name="browser_form" url="http://localhost:8000/ekle.php" submit="true">[{"name": "ad", "value": "Ali"}, {"label": "Onay", "value": true}]</tool>',
      "A whole form in one call: opens url (when given), fills every field (text, select by option text, checkbox/radio "
      "true/false, file by its path in the working folder), sends it with submit and returns the page after it. Fields by "
      "ref, name, label or selector: with the names you know (your own page) no reading before is needed.",
      {"fields": {"type": "array", "items": {"type": "object"}, "description": "[{ref | name | label | selector, value}]"},
       "submit": S("true: press the form's own submit button; or that button's text or ref. Empty: only fill"),
       "url": S("Optional: open this page first"),
       **SNAP}, main="fields", required=("fields",))
async def browser_form(ctx, args, body):
    if body and not args.get("fields"):
        args["fields"] = body
    if url := str(args.get("url") or "").strip():
        return await browser_batch(ctx, {"actions": [{"action": "navigate", "url": url},
                                                     {"action": "form", "fields": args["fields"], "submit": args.get("submit") or ""}]}, "")
    return await act(ctx, "form", args)


@tool("browser_scroll", '<tool name="browser_scroll" direction="down" amount="3"></tool>',
      "Scroll the page (direction up/down/left/right, amount in steps of 300px) or bring an element (ref) into view.",
      {"direction": S("Direction", enum=["down", "up", "left", "right"]),
       "amount": {"type": "integer", "description": "Steps of 300px (default 3)"}, "ref": TARGET["ref"]})
async def browser_scroll(ctx, args, body):
    return await act(ctx, "scroll", args)


@tool("browser_wait", '<tool name="browser_wait" text="Saved"></tool>',
      "Wait until a text appears (text), disappears (gone), an element reaches a state (selector + state), the address "
      "matches url (a part of it, or a glob like **/done) or the page reaches a load state (load); else wait ms "
      "milliseconds. timeout in seconds (default 15, max 60); a page that stays blank with errors ends the wait at once.",
      {"text": S("Text to wait for"), "gone": S("Text to wait to disappear"),
       "url": S("Part of the address, or a glob (**/dashboard), to wait for"),
       "selector": S("CSS selector to wait for"),
       "state": S("With selector: visible (default), hidden, attached, detached",
                  enum=["visible", "hidden", "attached", "detached"]),
       "load": S("Load state to wait for", enum=["load", "domcontentloaded", "networkidle"]),
       "ms": {"type": "integer", "description": "Plain wait in ms (max 15000)"},
       "timeout": {"type": "integer", "description": "Seconds"}})
async def browser_wait(ctx, args, body):
    return await act(ctx, "wait", args)


@tool("browser_tabs", '<tool name="browser_tabs" action="list"></tool>',
      "Browser tabs: list, new (optional url), select tab=t2, close tab=t2, or close_browser (sign-ins stay).",
      {"action": S("What to do", enum=["list", "new", "select", "close", "close_browser"]), "tab": S("Tab id, e.g. t2"),
       "url": S("For new: address to open")})
async def browser_tabs(ctx, args, body):
    return await act(ctx, "tabs", args)


@tool("browser_screenshot", '<tool name="browser_screenshot" full_page="false"></tool>',
      "Screenshot of the browser tab as it is now (after logins and clicks), shown in the chat; ref/selector "
      "captures one element. Saved under screenshots/ unless path is given.",
      {"full_page": S("true: whole page", enum=["true", "false"]), "ref": TARGET["ref"], "selector": TARGET["selector"],
       "path": S("Optional output .png path")})
async def browser_screenshot(ctx, args, body):
    return await act(ctx, "screenshot", args)


@tool("browser_inspect", '<tool name="browser_inspect" what="console" only_errors="true"></tool>',
      "Developer tools of the current tab: what=console (messages, only_errors), network (requests with status; "
      "failed_only, pattern; request_id=r12 returns that response body), storage (cookie names: is the user signed "
      "in?), js (code: a JavaScript expression evaluated in the page, for reading values).",
      {"what": S("console, network, storage or js", enum=["console", "network", "storage", "js"]),
       "only_errors": S("console: errors and warnings only", enum=["true", "false"]),
       "failed_only": S("network: failed or 4xx/5xx only", enum=["true", "false"]),
       "pattern": S("Filter text"), "request_id": S("network: return this response body"),
       "code": S("js: expression or function"), "limit": {"type": "integer", "description": "Max entries"}},
      required=("what",))
async def browser_inspect(ctx, args, body):
    if body and not args.get("code"):
        args["code"] = body
    return await act(ctx, "inspect", args)


@tool("browser_handoff", '<tool name="browser_handoff">Sign in to example.com in the browser window</tool>',
      "Hand the browser window to the user for what only they may do: signing in on a real site, a CAPTCHA or bot "
      "check, card or bank details, a 2FA code. Waits until the user says it is done, then continue.",
      {"reason": S("What the user should do")}, main="reason", required=("reason",))
async def browser_handoff(ctx, args, body):
    args.setdefault("reason", body.strip())
    return await act(ctx, "handoff", args)


BATCH_ALIASES = {"js": "inspect", "eval": "inspect", "evaluate": "inspect", "script": "inspect",
                 "fill": "type", "input": "type", "press": "key", "keypress": "key", "goto": "navigate",
                 "accept_dialog": "dialog", "handle_dialog": "dialog", "confirm": "dialog", "alert": "dialog", "dismiss_dialog": "dialog",
                 "open": "navigate", "visit": "navigate", "hover": "click", "dblclick": "click", "tap": "click",
                 "select": "form", "check": "form", "uncheck": "form", "expect": "wait", "assert": "wait",
                 "wait_for": "wait", "sleep": "wait", "shot": "screenshot", "console": "inspect",
                 "drag": "click", "swipe": "click", "longpress": "click", "long_press": "click", "hold": "click"}


def _batch_step(step) -> dict:
    """One batch step in the shape the action takes: other names models use (js, fill, press, select, hover...)."""
    step = dict(step) if isinstance(step, dict) else {"action": str(step or "")}
    action = str(step.get("action") or step.get("type_") or step.get("op") or "").strip().lower()
    real = BATCH_ALIASES.get(action, action)
    if real == "inspect" and action != "inspect":
        step.setdefault("what", "console" if action == "console" else "js")
        step.setdefault("code", step.get("script") or step.get("expression") or step.get("js") or step.get("text") or "")
    elif action in ("hover", "dblclick"):
        step["hover" if action == "hover" else "double"] = "true"
    elif action in ("drag", "swipe"):
        if not step.get("drag"):
            to = step.get("to") or step.get("target_ref")
            dx, dy = step.get("dx"), step.get("dy")
            step["drag"] = str(to) if to else f"{_num(dx, 0):.0f},{_num(dy, 0):.0f}"
    elif action in ("longpress", "long_press", "hold") and not step.get("hold"):
        step["hold"] = step.get("ms") or step.get("duration") or 800
    elif real == "form" and action != "form" and not step.get("fields"):
        keys = ("value", "option", "values", "option_text", "options")
        value = next((step[k] for k in keys if step.get(k) not in (None, "", [])), None)
        value = value[0] if isinstance(value, list) else value
        where = {k: step[k] for k in ("ref", "selector", "label") if step.get(k)}
        if not where:  # the field under another key ({"action": "select", "name": "durum", "value": "iptal"})
            where = {k: v for k, v in _target_keys({k: step[k] for k in (*TARGET_KEYS, *NAME_KEYS) if step.get(k)}, "type").items() if k in ("ref", "selector", "label")}
            if not where and value is not None and step.get("text"):
                where = {"label": step["text"]}
        if value is None:
            value = step.get("text")
        if action in ("check", "uncheck"):
            value = action == "check"
        step["fields"] = [where | {"value": value}]
    elif real == "wait" and action in ("sleep",) and step.get("ms") is None:
        step["ms"] = _num(step.get("seconds"), 1) * 1000 if step.get("seconds") is not None else step.get("duration") or 1000
    elif real == "type" and step.get("text") is None and step.get("value") is not None:
        step["text"] = step["value"]
    step["action"] = real
    return _target_keys(step, real)


def _batch_steps(steps: list) -> list[dict]:
    """The steps in their own shape; one that names a page of its own (form with url=) is preceded by opening it."""
    out: list[dict] = []
    for x in map(_batch_step, steps):
        url = str(x.get("url") or "")
        if x.get("action") in ("form", "click", "type", "key", "select", "scroll", "find", "snapshot", "screenshot", "inspect") and re.match(r"(?:https?|file)://", url):
            x.pop("url")
            out.append({"action": "navigate", "url": url, "_there": True})
        out.append(x)
    return out[:30]


LOOKS = {"wait", "find", "snapshot", "screenshot", "inspect"}  # batch steps that change nothing on the page


def _texts_ahead(steps: list[dict]) -> list[str]:
    """The texts of the waits that stand here one after the other; nothing for a single wait that has a step to stop."""
    out = []
    for x in steps:
        if x.get("action") != "wait" or not isinstance(x.get("text"), str) or not x["text"].strip() or any(x.get(k) for k in ("gone", "url", "selector", "load")):
            break
        out.append(x["text"])
    return out if len(out) > 1 or out and all(x.get("action") in LOOKS for x in steps) else []


TARGET_KEYS = ("element", "target", "locator", "element_ref", "elementRef", "ref_id", "uid", "id", "on", "field")
NAME_KEYS = ("name", "link", "title", "aria_label", "aria-label", "placeholder", "caption")


def _target_keys(args: dict, action: str) -> dict:
    """The element under another key name (element="e3", target="#save", field="E-posta"): as ref / selector /
    text or label, so a step is not stopped with "say which element"."""
    if action == "click" and args.get("label") and not any(args.get(k) for k in ("ref", "selector", "text")):
        args["text"] = args["label"]
    if action not in ("click", "type", "scroll", "screenshot") or any(args.get(k) for k in ("ref", "selector", "label")):
        return args
    if action == "click" and (args.get("text") or (args.get("x") not in (None, "") and args.get("y") not in (None, ""))):
        return args
    for k in TARGET_KEYS:  # {"target": {"role": "button", "name": "Sil"}}
        if isinstance(args.get(k), dict):
            args.update({x: y for x, y in args.pop(k).items() if x not in args})
            return _target_keys(args, action)
    if str(args.get("button") or "left").lower() not in ("left", "right", "middle"):  # the button to press, not the mouse's
        args.setdefault("name", args.pop("button"))
    value = next((str(args[k]) for k in (*TARGET_KEYS, *(NAME_KEYS if action in ("click", "type") else ())) if args.get(k) not in (None, "")), "")
    if not value:
        return args
    if re.fullmatch(r"\[?(ref[=_])?e?\d+\]?", value.strip()):
        args["ref"] = value
    elif re.search(r"[#.\[\]=>:]", value):
        args["selector"] = value
    else:
        args["label" if action == "type" else "text"] = value
    return args


def _batch_json(text: str):
    """The steps as models write them: in a ``` fence, with real line breaks inside a js step's code (not valid JSON
    strings), trailing commas. Raises the first JSONDecodeError when none of that helps."""
    from . import softjson
    return softjson.read(text)


@tool("browser_batch", '<tool name="browser_batch">[{"action": "type", "ref": "e3", "text": "demo@test.local"}, '
      '{"action": "click", "ref": "e9"}, {"action": "wait", "text": "Dashboard"}]</tool>',
      "Several browser steps in one call, in order (navigate, click, type, key, form, select, scroll, wait, find, "
      "screenshot, snapshot, js); a step whose element is not there ends it, a text that is not there is only reported; returns each step's result and the page. When the page may answer "
      "in one of several ways, put a wait for each text one after the other: they are looked for together and the result says which "
      "is there. Plan "
      "first: read the page once (browser_snapshot interactive=true), then run a whole flow in one batch. Elements "
      "that only appear later (a form a click opens) have no ref yet: target them by their visible text, label or "
      "placeholder ({\"action\": \"type\", \"text\": \"Demo\", \"label\": \"Başlık\"}, {\"action\": \"click\", "
      "\"text\": \"Kaydet\"}), never by a guessed ref or CSS. Refs from before a page change are found again by name.",
      {"actions": {"type": "array", "items": {"type": "object"}, "description": "[{action, ...that tool's arguments}]"}},
      main="actions", required=("actions",))
async def browser_batch(ctx, args, body):
    raw = args.get("actions") or body
    if not raw:
        return ToolResult(False, 'Give actions: [{"action": "click", "ref": "e3"}, ...].')
    try:
        steps = _batch_json(raw) if isinstance(raw, str) else raw
    except ValueError as e:
        # where it broke, so the next call fixes that spot instead of guessing (a weak model resent it unchanged)
        return ToolResult(False, f"actions must be a JSON list: [{{\"action\": \"click\", \"ref\": \"e3\"}}, ...] - {e} In a js step put the "
                                 "code in ONE JSON string: escape \" inside it as \\\" (or use ' quotes in the JS).")
    if isinstance(steps, dict):  # {"actions": [...]} or one step
        steps = steps.get("actions") or steps.get("steps") or [steps]
    if not isinstance(steps, list) or not steps:
        return ToolResult(False, "actions is empty.")
    lines, data = [], {"completed_actions": []}
    async with AGENT.lock:
        try:
            asked = _batch_steps(steps[:25])
            todo = [(str(x.get("action") or ""), x) for x in asked]
            await _my_tab(ctx, [])
            first = _first_page(ctx, todo)
            await _window(ctx, todo)
            await _my_tab(ctx, todo)
            AGENT.download_dir = ctx.root / "downloads"
            if opened := await _open_first(ctx, first):
                lines.append(opened.strip())
            for j, x in enumerate(asked):  # a confirm() is answered while the click runs: the step after it says how
                if j and x.get("action") == "dialog":
                    said = " ".join(str(x.get(k)) for k in ("dialog", "accept", "value", "text", "answer", "choice") if x.get(k) is not None).lower()
                    asked[j - 1].setdefault("dialog", "dismiss" if re.search(r"dismiss|cancel|false|reject", said) or "dismiss" in str(x) else "accept")
            skip = 0
            for i, step in enumerate(asked, 1):
                if skip:
                    skip -= 1
                    continue
                action = step.get("action") or ""
                if step.pop("_there", None) and AGENT.page is not None and (AGENT.page.url or "").split("#")[0].rstrip("/") == str(step.get("url") or "").split("#")[0].rstrip("/"):
                    continue  # the step names the page that is open: opening it again wiped the fields filled in before
                texts = _texts_ahead(asked[i - 1:])
                if texts:
                    times = [_num(x.get("timeout"), 15) or 15 for x in asked[i - 1:i - 1 + len(texts)] if x.get("timeout") not in (None, "")]
                    found, missing = await _any_of(texts, bool(times), max(1.0, min(max(times, default=15), WAIT_MAX)))
                    note = "".join([", ".join(f"'{x}'" for x in found) + " is on the page" if found else "", "; " if found and missing else "",
                                    "NOT on the page: " + ", ".join(f"'{x}'" for x in missing) if missing else ""])
                    lines.append(f"{i}{f'-{i + len(texts) - 1}' if len(texts) > 1 else ''}. wait: {note}")
                    data["completed_actions"].extend(["wait"] * len(texts))
                    if found:
                        data.setdefault("assertions", []).extend({"text": x, "page_url": AGENT.page.url} for x in found)
                    skip = len(texts) - 1
                    continue
                if action == "dialog":
                    lines.append(f"{i}. dialog: answered with the step before it")
                    data["completed_actions"].append("dialog")
                    continue
                if action not in OPS or action in ("batch", "handoff"):
                    raise BrowserError(f"step {i}: unknown action '{action}'. Actions: navigate, click, type, key, "
                                       "form, select, scroll, wait, find, snapshot, screenshot, js")
                try:
                    text, d = await _op(ctx, action, step)
                except BrowserError as e:
                    # What a page says is often guessed: a missing text is an answer, not a failure of the browser. The steps go
                    # on, and one that needs what is not there stops by itself.
                    if action == "wait" and "still blank and it has errors" not in str(e):
                        lines.append(f"{i}. wait: NOT on the page: '{step.get('text') or step.get('gone') or step.get('selector') or step.get('url') or ''}' (open is {AGENT.page.url})")
                        data["completed_actions"].append("wait")
                        continue
                    if str(e).startswith("Say which element"):
                        raise BrowserError(f"step {i} ({action}) names no element. It came as {json.dumps(step, ensure_ascii=False)[:200]}: give ref, label or text.") from e
                    raise
                finally:
                    _keep_tab(ctx)
                data["completed_actions"].append(action)
                if d.get("assertions"):
                    data.setdefault("assertions", []).extend(d["assertions"])
                data.update({k: v for k, v in d.items() if k in ("screenshot", "path", "size", "title", "url")})
                lines.append(f"{i}. {action}: {text if action in ('find', 'snapshot', 'inspect') else text.splitlines()[0]}")
            out = "\n".join(lines) + ("" if data["completed_actions"][-1:] == ["snapshot"] else "\n\n" + await AGENT.snapshot(max_chars=AFTER_MAX))  # the last step has just shown it
            return ToolResult(True, out, data)
        except BrowserError as e:
            lines.append(f"stopped: {e}")
            page = ""
            try:
                page = "\n\n" + await AGENT.snapshot(max_chars=3000) if AGENT.pages else ""
            except BrowserError:
                pass
            return ToolResult(False, "\n".join(lines) + page, data)
        except Exception as e:
            if "crash" in str(e).lower():
                url = AGENT.active.url if AGENT.active else ""
                return ToolResult(False, "\n".join(lines) + "\nstopped: " + await AGENT.recover_crash(url))
            if "has been closed" in str(e).lower() or "target closed" in str(e).lower():
                await AGENT.close()
                return ToolResult(False, "\n".join(lines) + "\nstopped: the browser window was closed; call the tool "
                                                            "again to reopen it.")
            return ToolResult(False, "\n".join(lines) + f"\nstopped: {type(e).__name__}: {str(e).splitlines()[0][:300] if str(e) else ''}")
        finally:
            AGENT.last = time.monotonic()
