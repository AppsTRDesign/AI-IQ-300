"""One headless Chromium for the short jobs (a screenshot, a page check): started with the first one, kept while they come, closed
after a quiet minute and a half. Every picture started and closed a browser of its own and then waited up to 8 s for a network
that never falls silent on a page with a counter or a live feed (user, 2026-12-26: "taking a screenshot is slow")."""
from __future__ import annotations

import asyncio
import contextlib
import time
import weakref

IDLE_S = 90.0


async def start(pw, lang: str = ""):
    """A hidden Chromium that speaks the user's language: a context's locale does not reach the browser's own parts, so a Turkish site's
    date field stood in our pictures as mm/dd/yyyy, was called a fault, and a model swapped the date picker for a text field
    (2026-12-26). The full Chromium has its texts in every language; the small one only the forms of dates."""
    from .browser import locale
    args = [f"--lang={locale(lang)}"]
    try:
        return await pw.chromium.launch(headless=True, channel="chromium", args=[*args, "--disable-gpu", "--disable-software-rasterizer"])
    except Exception:  # noqa: BLE001 - only the small one is installed
        return await pw.chromium.launch(headless=True, args=args)


class _Warm:
    def __init__(self):
        self.lock, self.pw, self.browser, self.users, self.last, self.closer, self.lang = asyncio.Lock(), None, None, 0, 0.0, None, ""

    async def take(self):
        from .browser import locale
        async with self.lock:
            if self.browser is None or not self.browser.is_connected() or not self.users and self.lang != locale():
                await self._end()
                from playwright.async_api import async_playwright
                self.pw = await async_playwright().start()
                try:
                    self.lang = locale()
                    self.browser = await start(self.pw)
                except BaseException:
                    await self._end()
                    raise
            self.users += 1
            if self.closer is None or self.closer.done():
                self.closer = asyncio.create_task(self._watch())
            return self.browser

    async def _watch(self) -> None:
        while self.browser is not None:
            await asyncio.sleep(15)
            async with self.lock:
                if not self.users and time.monotonic() - self.last > IDLE_S:
                    await self._end()

    async def _end(self) -> None:
        b, pw, self.browser, self.pw = self.browser, self.pw, None, None
        for x in (b and b.close, pw and pw.stop):
            if x:
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(x(), 10)


_BY_LOOP: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()


@contextlib.asynccontextmanager
async def page(**options):
    """A page in a context of its own (nothing of another job's sign-ins or storage), closed at the end. ImportError without Playwright."""
    warm = _BY_LOOP.setdefault(asyncio.get_running_loop(), _Warm())
    browser = await warm.take()
    context, mine = None, 1
    try:
        try:
            context = await browser.new_context(**options)
        except Exception:  # noqa: BLE001 - it ended between two jobs: once more with a new one
            warm.users -= 1
            mine = 0
            browser = await warm.take()
            mine = 1
            context = await browser.new_context(**options)
        yield await context.new_page()
    finally:
        warm.users -= mine
        warm.last = time.monotonic()
        if context is not None:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(context.close(), 10)


class Quiet:
    """Whether a page has what it shows. Made before goto; what stays open by its nature (a socket, a stream, a counter's ping, a film,
    a request that has been waiting for long) is not waited for."""
    LONG = 2.5

    def __init__(self, page):
        self.page, self.open, self.last = page, {}, time.monotonic()
        page.on("request", self._begin)
        for what in ("requestfinished", "requestfailed"):
            page.on(what, self._over)

    def _begin(self, r) -> None:
        if r.resource_type not in ("websocket", "eventsource", "ping", "media", "beacon"):
            self.open[r], self.last = time.monotonic(), time.monotonic()

    def _over(self, r) -> None:
        if self.open.pop(r, None) is not None:
            self.last = time.monotonic()

    async def settle(self, most: float = 6.0, still: float = 0.25) -> None:
        until = time.monotonic() + most
        while (now := time.monotonic()) < until:
            # what the page itself needs is waited for to the end: "Loading..." was photographed as its finished state after 2.5 s
            if now - self.last >= still and not any(r.resource_type in ("document", "script", "stylesheet", "fetch", "xhr") or now - t < self.LONG for r, t in self.open.items()):
                with contextlib.suppress(Exception):  # a page that goes on somewhere else at this moment
                    if await self.page.evaluate("() => document.readyState === 'complete' && (!document.fonts || document.fonts.status === 'loaded')"):
                        return
            await asyncio.sleep(0.05)


# After scrolling: pictures that load late are there and what fades in has finished; endless animations are not waited for
ARRIVED = """async (most) => { const end = performance.now() + most;
  const busy = () => [...document.images].some((i) => !i.complete && i.checkVisibility()) || document.getAnimations().some((a) => { const t = a.effect && a.effect.getComputedTiming(); return a.playState === 'running' && t && isFinite(t.endTime) && t.endTime < 3000; });
  while (busy() && performance.now() < end) await new Promise((r) => setTimeout(r, 40)); }"""
