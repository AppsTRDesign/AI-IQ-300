"""The app's own browser window: a real Chromium page shown live and used with the mouse and the keyboard.

A frame inside the app's page cannot show most sites: they refuse to be framed, and a browser keeps no sign-in of a site that
stands inside another one. Here the page runs in the browser agent's Chromium (tools/browser.py, its own lasting profile), its
picture is sent over a socket as it changes and every click and key goes back to it. So any site opens and its sign-in stays;
the models work in the same profile and find the user signed in. It works the same on a phone or through the tunnel.

Socket /ws/browser?url=. From the page: {t: size | mouse | wheel | key | text | go | back | forward | reload | tab | new | close | pick |
answer | copy | files}. To the page: JPEG pictures as binary messages, {t: page | tabs | cursor | pick | dialog | files | copied | log |
download | error} as JSON. What Chromium draws outside the page (the list of a <select>, date and colour pickers, dialogs, the
file window) is not in its picture: it is sent as data and the app shows its own."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
import secrets
import time
from pathlib import Path

from .config import DATA_DIR
from .tools.browser import AGENT, BrowserError

log = logging.getLogger("aiiq.browser")
UPLOADS = DATA_DIR / "tmp" / "browser-files"
FILES: dict[str, Path] = {}  # token -> an uploaded file waiting to be put into a page's file field
MINE: list = []  # pages the user opened here; the last one is used again when the window opens anew
MODS = {"alt": 1, "ctrl": 2, "meta": 4, "shift": 8}
ANDROID = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v} Mobile Safari/537.36"
# What stands under the pointer: the cursor's form, and a field whose own window Chromium draws outside the page.
UNDER_JS = """([x, y, press]) => {
  let e = document.elementFromPoint(x, y);
  while (e && e.shadowRoot) { const i = e.shadowRoot.elementFromPoint(x, y); if (!i || i === e) break; e = i; }
  if (!e) return null;
  if (press) {
    const f = e.closest('select, input[type=date], input[type=time], input[type=datetime-local], input[type=month], input[type=week], input[type=color]');
    if (f && !f.disabled && !(f.tagName === 'SELECT' && (f.multiple || f.size > 1))) {
      window.__aiiqPick = f; f.focus(); const b = f.getBoundingClientRect(), box = {x: b.left, y: b.top, w: b.width, h: b.height};
      if (f.tagName === 'SELECT') return {pick: 'select', box, value: String(f.selectedIndex), options: [...f.options].slice(0, 500).map((o, i) => ({value: String(i), label: o.label || o.text, off: o.disabled, group: o.parentElement.tagName === 'OPTGROUP' ? o.parentElement.label : ''}))};
      return {pick: f.type, box, value: f.value, min: f.min || '', max: f.max || '', step: f.step || ''};
    }
    return null;
  }
  const c = getComputedStyle(e).cursor;
  if (c !== 'auto') return {cursor: c};
  return {cursor: e.closest('a[href]') ? 'pointer' : e.closest('input:not([type=button]):not([type=submit]):not([type=checkbox]):not([type=radio]), textarea, [contenteditable=true]') ? 'text' : 'default'};
}"""
PICKED_JS = """(v) => {
  const f = window.__aiiqPick; if (!f) return;
  if (f.tagName === 'SELECT') f.selectedIndex = +v;
  else Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(f, v);
  f.dispatchEvent(new Event('input', {bubbles: true})); f.dispatchEvent(new Event('change', {bubbles: true}));
}"""
COPY_JS = """() => { const e = document.activeElement; if (e && 'selectionStart' in e && e.selectionStart !== e.selectionEnd && e.type !== 'password') return e.value.slice(e.selectionStart, e.selectionEnd); return String(getSelection()); }"""


def address(text: str) -> str:
    """What was typed into the address bar as an address; words that are none are searched for."""
    from urllib.parse import quote_plus
    text = str(text or "").strip()
    if re.match(r"(?i)(https?|about|data):", text):
        return text
    if re.match(r"(?i)(localhost|127\.\d+\.\d+\.\d+|\[::1\])(:\d+)?(/|$)", text):
        return "http://" + text
    if not re.search(r"\s", text) and re.search(r"^[^/]+\.[^/.\s]{2,}(:\d+)?(/|$)|^\d+\.\d+\.\d+\.\d+", text):
        return "https://" + text
    return "https://duckduckgo.com/?q=" + quote_plus(text) if text else "about:blank"


class View:
    """One open window of the app that looks at a page."""

    def __init__(self, ws, own_ports: set[int]):
        self.ws, self.own = ws, own_ports
        self.page = self.cdp = None
        self.size = (1280, 800, 1.0, False)
        self.out = asyncio.Lock()
        self.dialog: asyncio.Future | None = None
        self.chooser = None
        self.looked = 0.0
        self.hooked: list = []
        self.gone = False
        self.jobs: set = set()

    # ---- to the window
    async def send(self, **data) -> None:
        await self._put(json.dumps(data, ensure_ascii=False))

    async def _put(self, data: str | bytes) -> None:
        if self.gone:
            return
        try:
            async with self.out:
                await (self.ws.send_bytes(data) if isinstance(data, bytes) else self.ws.send_text(data))
        except Exception:  # noqa: BLE001 - the window was closed
            self.gone = True

    def later(self, coro) -> None:
        job = asyncio.ensure_future(coro)
        self.jobs.add(job)
        job.add_done_callback(lambda j: (self.jobs.discard(j), j.cancelled() or j.exception()))

    async def tell(self, loading: bool | None = None) -> None:
        page = self.page
        if not page or page.is_closed():
            return
        try:
            title = await asyncio.wait_for(page.title(), 3)
        except Exception:  # noqa: BLE001 - it is changing pages
            title = ""
        try:
            hist = await self.cdp.send("Page.getNavigationHistory")
            back, forward = hist["currentIndex"] > 0, hist["currentIndex"] < len(hist["entries"]) - 1
        except Exception:  # noqa: BLE001
            back = forward = False
        await self.send(t="page", url=page.url, title=title, back=back, forward=forward, **({} if loading is None else {"loading": loading}))
        await self.send(t="tabs", tabs=[{"id": AGENT.ids.get(p, ""), "url": p.url, "on": p is page, "mine": p in MINE} for p in AGENT.pages])

    # ---- the page it looks at
    async def look_at(self, page) -> None:
        if self.cdp:
            await self._leave()
        self.page = page
        self.cdp = await page.context.new_cdp_session(page)
        self.cdp.on("Page.screencastFrame", lambda f: self.later(self._frame(f)))
        # the app itself is never opened in here: through a remote device it would be reached as if from this computer
        # (Network.setBlockedURLs let the page itself through and stopped only its scripts: tried 2026-12-25)
        self.cdp.on("Fetch.requestPaused", lambda r, cdp=self.cdp: self.later(cdp.send("Fetch.failRequest", {"requestId": r["requestId"], "errorReason": "BlockedByClient"})))
        if self.own:
            await self.cdp.send("Fetch.enable", {"patterns": [{"urlPattern": f"*:{p}/*"} for p in self.own]})
        if self._ours(page.url):  # a window that opened itself there before it was watched
            await page.goto("about:blank")
        await self.cdp.send("Page.enable")
        AGENT.asks[page] = self._asked
        if page not in self.hooked:
            self.hooked.append(page)
            page.on("framenavigated", lambda f, p=page: p is self.page and f is p.main_frame and self.later(self.tell(True)))
            page.on("domcontentloaded", lambda p: p is self.page and self.later(self.tell()))
            page.on("load", lambda p: p is self.page and self.later(self.tell(False)))
            page.on("popup", lambda p: self.later(self._popup(p)))
            page.on("close", lambda p: self.later(self._closed(p)))
            page.on("console", lambda m, p=page: p is self.page and m.type in ("error", "warning") and self.later(self.send(t="log", level="warn" if m.type == "warning" else "error", text=m.text[:800])))
            page.on("pageerror", lambda e, p=page: p is self.page and self.later(self.send(t="log", level="error", text=str(e)[:800])))
            page.on("filechooser", lambda c: self.later(self._choose(c)))
            page.on("download", lambda d: self.later(self.send(t="download", name=d.suggested_filename)))
        await self.resize(*self.size)
        await self.tell()

    def _ours(self, url: str) -> bool:
        from urllib.parse import urlsplit
        try:
            u = urlsplit(url)
            return u.scheme in ("http", "https") and u.port in self.own
        except ValueError:
            return False

    async def _leave(self) -> None:
        AGENT.asks.pop(self.page, None)
        try:
            await self.cdp.send("Page.stopScreencast")
            await self.cdp.detach()
        except Exception:  # noqa: BLE001 - the page is gone
            pass
        self.cdp = None

    async def _popup(self, page) -> None:
        """A sign-in opens a window of its own (Google, a bank): it is shown until it closes."""
        if page not in MINE:
            MINE.append(page)
        await self.look_at(page)

    async def _closed(self, page) -> None:
        if page in MINE:
            MINE.remove(page)
        if page is self.page and not self.gone:
            left = [p for p in MINE if p in AGENT.pages and p is not page] or [p for p in AGENT.pages if p is not page]
            if left:
                await self.look_at(left[-1])
            else:
                await self.send(t="ended")

    async def _frame(self, f: dict) -> None:
        cdp = self.cdp
        await self._put(base64.b64decode(f["data"]))
        try:  # the next picture comes when this one has gone out: a slow line gets fewer, never old ones
            await cdp.send("Page.screencastFrameAck", {"sessionId": f["sessionId"]})
        except Exception:  # noqa: BLE001
            pass

    async def resize(self, w: int, h: int, scale: float = 1.0, mobile: bool = False) -> None:
        w, h, scale = max(240, min(2560, int(w))), max(200, min(2000, int(h))), max(1.0, min(2.0, float(scale)))
        self.size = (w, h, scale, bool(mobile))
        if not self.cdp:
            return
        await self.cdp.send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": scale, "mobile": bool(mobile)})
        if mobile or getattr(self.page, "_aiiq_phone", False):
            v = re.search(r"Chrome/([\d.]+)", await self.page.evaluate("navigator.userAgent") or "")
            own = await AGENT._normal_ua("")
            await self.cdp.send("Emulation.setUserAgentOverride", {"userAgent": ANDROID.format(v=v[1] if v else "130.0.0.0") if mobile else own})
            self.page._aiiq_phone = bool(mobile)
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 88, "maxWidth": int(w * scale), "maxHeight": int(h * scale), "everyNthFrame": 1})

    # ---- what the browser would show in a window of its own
    async def _asked(self, dialog) -> None:
        self.dialog = asyncio.get_running_loop().create_future()
        await self.send(t="dialog", kind=dialog.type, text=dialog.message[:2000], value=dialog.default_value or "")
        try:
            ok, text = await asyncio.wait_for(self.dialog, 300)
        except (TimeoutError, asyncio.CancelledError):
            ok, text = dialog.type in ("alert", "beforeunload"), ""
        try:
            await (dialog.accept(text) if ok and dialog.type == "prompt" else dialog.accept() if ok else dialog.dismiss())
        except Exception:  # noqa: BLE001 - the page is gone
            pass

    async def _choose(self, chooser) -> None:
        self.chooser = chooser
        await self.send(t="files", many=chooser.is_multiple(), accept=await chooser.element.get_attribute("accept") or "")

    # ---- from the window
    async def do(self, m: dict) -> None:
        t, page, cdp = m.get("t"), self.page, self.cdp
        mods = sum(v for k, v in MODS.items() if m.get(k))
        if t == "size":
            await self.resize(m["w"], m["h"], m.get("scale") or 1, m.get("mobile"))
        elif t == "answer":
            if self.dialog and not self.dialog.done():
                self.dialog.set_result((bool(m.get("ok")), str(m.get("text") or "")))
        elif t == "tab":
            if hit := next((p for p in AGENT.pages if AGENT.ids.get(p) == m.get("id")), None):
                await self.look_at(hit)
        elif t == "new":
            await self.look_at(await fresh())
        elif t == "close":
            if hit := next((p for p in AGENT.pages if AGENT.ids.get(p) == m.get("id")), None):
                await hit.close()
        elif not page or page.is_closed() or not cdp:
            return
        elif t == "mouse":
            x, y, kind = float(m["x"]), float(m["y"]), m["kind"]
            if kind == "down" and m.get("button", "left") == "left" and (got := await self._under(x, y, True)):
                return await self.send(t="pick", **got)
            await cdp.send("Input.dispatchMouseEvent", {"type": {"move": "mouseMoved", "down": "mousePressed", "up": "mouseReleased"}[kind], "x": x, "y": y, "modifiers": mods,
                                                        "button": m.get("button") or "none", "buttons": int(m.get("buttons") or 0), "clickCount": int(m.get("clicks") or 0)})
            if kind == "move" and time.monotonic() - self.looked > 0.12:
                self.looked = time.monotonic()
                if got := await self._under(x, y, False):
                    await self.send(t="cursor", cursor=got["cursor"][:60])
        elif t == "wheel":
            await cdp.send("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": float(m["x"]), "y": float(m["y"]), "deltaX": float(m.get("dx") or 0), "deltaY": float(m.get("dy") or 0), "modifiers": mods})
        elif t == "key":
            key, text = str(m.get("key") or ""), ""
            if m.get("down") and not (m.get("ctrl") or m.get("meta")) or m.get("altgr"):  # AltGr types @ and € on many keyboards
                text = "\r" if key == "Enter" else key if len(key) == 1 else ""
            await cdp.send("Input.dispatchKeyEvent", {"type": "keyUp" if not m.get("down") else "keyDown" if text else "rawKeyDown", "key": key, "code": str(m.get("code") or ""), "text": text, "unmodifiedText": text,
                                                      "windowsVirtualKeyCode": int(m.get("n") or 0), "nativeVirtualKeyCode": int(m.get("n") or 0), "modifiers": 0 if m.get("altgr") else mods, "autoRepeat": bool(m.get("repeat"))})
        elif t == "text":
            await cdp.send("Input.insertText", {"text": str(m.get("text") or "")[:200_000]})
        elif t == "pick":
            await page.evaluate(PICKED_JS, str(m.get("value") or ""))
        elif t == "copy":
            await self.send(t="copied", text=(await page.evaluate(COPY_JS))[:500_000])
        elif t == "files":
            chooser, self.chooser = self.chooser, None
            if chooser:
                await chooser.set_files([str(FILES[k]) for k in m.get("ids") or [] if k in FILES])
        elif t in ("go", "back", "forward", "reload"):
            await self.go(t, m)

    async def _under(self, x: float, y: float, press: bool) -> dict | None:
        try:
            return await asyncio.wait_for(self.page.evaluate(UNDER_JS, [x, y, press]), 1.5)
        except Exception:  # noqa: BLE001 - the page is loading, or its script is busy
            return None

    async def go(self, how: str, m: dict) -> None:
        page, cdp = self.page, self.cdp
        try:
            if how == "go":
                await self.send(t="page", url=address(m.get("url")), title="", loading=True)
                await AGENT.goto(page, address(m.get("url")))
            elif how == "reload":
                await cdp.send("Page.reload")
            else:
                hist = await cdp.send("Page.getNavigationHistory")
                at = hist["currentIndex"] + (1 if how == "forward" else -1)
                if 0 <= at < len(hist["entries"]):
                    await cdp.send("Page.navigateToHistoryEntry", {"entryId": hist["entries"][at]["id"]})
        except BrowserError as e:
            await self.send(t="error", text=str(e)[:400])
        await self.tell(False if how == "go" else None)


async def fresh():
    """A new tab of the user's. A model that is at work in this browser keeps its own tab in front."""
    from .agents import orchestrator
    await AGENT.ensure(quiet=True)
    was = AGENT.active
    if (blank := next((p for p in AGENT.pages if p.url == "about:blank" and p not in MINE), None)) and not orchestrator.any_run_active():
        MINE.append(blank)  # the empty tab the browser starts with
        return blank
    page = await AGENT._new_page()
    MINE.append(page)
    if was and not was.is_closed() and orchestrator.any_run_active():
        AGENT.active = was
    return page


VIEWS: set = set()


async def serve(ws, url: str, own_ports: set[int]) -> None:
    view = View(ws, own_ports)
    VIEWS.add(view)
    AGENT.viewed = True
    beat = asyncio.ensure_future(_beat(view))
    doing: asyncio.Queue = asyncio.Queue()
    worker = None
    try:
        try:
            if AGENT.running() and AGENT.fast and not AGENT.lock.locked():
                await AGENT.close()  # the quick reader loads no pictures: opened again as a whole browser
            await AGENT.ensure(quiet=True)
            MINE[:] = [p for p in MINE if p in AGENT.pages]  # those of a browser that was closed say nothing of it
            old = [p for p in MINE if not any(v.page is p for v in VIEWS)]
            await view.look_at(old[-1] if old else await fresh())
        except Exception as e:  # noqa: BLE001 - said in the window, never a window that stays empty
            log.warning("live browser did not open: %s", str(e)[:300])
            await view.send(t="error", text=str(e)[:400], fatal=True)
            return

        async def work():
            while True:
                m = await doing.get()
                try:
                    # a page that loads must not hold back the clicks behind it
                    if m.get("t") == "go":
                        view.later(view.do(m))
                    else:
                        await asyncio.wait_for(view.do(m), 20)
                except Exception as e:  # noqa: BLE001 - one action that failed, never the window
                    log.info("live browser %s: %s", m.get("t"), str(e)[:200])
        worker = asyncio.ensure_future(work())
        if url and url != "about:blank":
            doing.put_nowait({"t": "go", "url": url})
        while not view.gone:
            m = json.loads(await ws.receive_text())
            if m.get("t") == "answer":  # a dialog holds the page's script: its answer passes the queue
                await view.do(m)
            elif m.get("t") == "mouse" and m.get("kind") == "move" and doing.qsize() > 3:
                continue  # behind already: only the newer places of the pointer count
            else:
                doing.put_nowait(m)
    finally:
        view.gone = True
        VIEWS.discard(view)
        AGENT.viewed = bool(VIEWS)
        for job in (beat, worker, *view.jobs):
            if job:
                job.cancel()
        if view.cdp:
            await view._leave()


async def _beat(view: View) -> None:
    while not view.gone:
        AGENT.last = time.monotonic()  # somebody looks: neither the idle clock nor another caller closes it
        await asyncio.sleep(15)


def keep_file(name: str, data: bytes) -> str:
    UPLOADS.mkdir(parents=True, exist_ok=True)
    for f in UPLOADS.iterdir():  # yesterday's
        if f.is_dir() and time.time() - f.stat().st_mtime > 86400:
            import shutil
            shutil.rmtree(f, ignore_errors=True)
    key = secrets.token_urlsafe(9)
    folder = UPLOADS / key
    folder.mkdir()
    FILES[key] = folder / (re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", Path(name).name)[:150] or "file")
    FILES[key].write_bytes(data)
    return key
