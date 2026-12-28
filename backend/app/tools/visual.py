"""Visual Tester: Playwright screenshot of the app under test + vision-model review."""
from __future__ import annotations

import base64
import time
import weakref
from pathlib import Path

from ..config import load_settings
from ..llm import router


DOM_REPORT = r"""() => {
  const vw = document.documentElement.clientWidth;
  const vis = (e) => { const r = e.getBoundingClientRect(); const st = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && st.visibility !== 'hidden' && st.display !== 'none'; };
  const all = [...document.querySelectorAll('body *')];
  return {
    title: document.title,
    text: (document.body?.innerText || '').replace(/\n{3,}/g, '\n\n').slice(0, 1800),
    headings: [...document.querySelectorAll('h1,h2,h3')].filter(vis).map(h => h.innerText.trim()).slice(0, 12),
    buttons: [...document.querySelectorAll('button,a,input[type=submit]')].filter(vis)
      .map(b => (b.innerText || b.value || b.getAttribute('aria-label') || '').trim()).filter(Boolean).slice(0, 20),
    inputs: document.querySelectorAll('input,textarea,select').length,
    broken_images: [...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.src).slice(0, 5),
    overflow: all.filter(e => vis(e) && e.getBoundingClientRect().right > vw + 2).length,
    stylesheets: document.styleSheets.length,
    page_width: document.documentElement.scrollWidth, viewport: vw,
    design: (() => {  // does the page look designed, or is it raw text in a column (styles not applied)?
      const shown = all.filter(vis).slice(0, 1500);
      const texts = shown.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
      const styled = shown.filter(e => { const s = getComputedStyle(e);
        return (s.backgroundColor && !/rgba\(0, 0, 0, 0\)|transparent/.test(s.backgroundColor) && e !== document.body)
          || parseFloat(s.borderRadius) > 2 || s.boxShadow !== 'none' || parseFloat(s.paddingLeft) + parseFloat(s.paddingTop) >= 8; });
      const left = texts.filter(e => e.getBoundingClientRect().left < 4).length;
      const sizes = new Set(texts.map(e => getComputedStyle(e).fontSize));
      return { texts: texts.length, styled: styled.length, flush_left: left, font_sizes: sizes.size };
    })(),
  };
}"""


def design_problem(d: dict | None) -> str:
    """'' when the page looks designed; else why it looks like raw unstyled text (NativeWind / Tailwind classes not
    compiled, a stylesheet not loaded): an Expo shop page rendered as one column of plain text at the left edge and
    every check said 'renders fine'."""
    g = (d or {}).get("design") or {}
    texts, styled = g.get("texts", 0), g.get("styled", 0)
    if texts < 12:
        return ""
    if styled <= max(2, texts // 15) or (g.get("flush_left", 0) >= texts * 0.7 and g.get("font_sizes", 9) <= 2):
        return (f"UNSTYLED PAGE: {texts} text elements but only {styled} with any background, padding, radius or "
                f"shadow, {g.get('flush_left')} flush against the left edge, {g.get('font_sizes')} font size(s). The "
                "styles are not applied (className / NativeWind / Tailwind not compiled, CSS file not loaded, or no "
                "styles written). Fix it (React Native: StyleSheet styles, or complete the NativeWind setup), reload "
                "and look again - this is not a finished design.")
    return ""


def _dom_text(d: dict | None, seen: bool = False) -> str:
    if not d:
        return "" if seen else "Screenshot saved (no vision model; the page could not be inspected)."
    lines = ["Facts from the page itself:" if seen else
             "No vision model: page checked from its DOM instead (do NOT analyse the screenshot file with scripts).",
             f"Title: {d.get('title') or '(none)'}",
             f"Headings: {d.get('headings')}", f"Buttons/links: {d.get('buttons')}", f"Form fields: {d.get('inputs')}",
             f"Stylesheets loaded: {d.get('stylesheets')}",
             f"Broken images: {d.get('broken_images') or 'none'}",
             f"Horizontal overflow: {'yes, ' + str(d.get('overflow')) + ' elements wider than the viewport' if d.get('overflow') else 'none'}"
             f" (page {d.get('page_width')}px / viewport {d.get('viewport')}px)",
             "Visible text:", d.get("text") or "(empty page)"]
    if bad := design_problem(d):
        lines.insert(1, bad)
    return "\n".join(lines)


def _size(device: str) -> tuple[int, int, str]:
    d = str(device or "").lower()
    return (390, 844, "phone") if any(x in d for x in ("mobil", "phone", "iphone", "android")) else (800, 1000, "tablet") if "tab" in d or "pad" in d else (1280, 800, "computer")


async def _measured(page, device: str) -> str:
    """What is wrong to the eye and can be measured, in the three sizes: half a second, whoever looks at the picture or not."""
    from .browser_tools import FACTS_JS
    from .pagewalk import LOOK_JS, SIZES, STYLE_JS
    if broke := (await page.evaluate(FACTS_JS)).get("broke"):  # nobody chooses a font for an error message (2026-12-26)
        return f"PROBLEM: the program behind this page failed: {broke}\nPut that right first; how the page looks can only be judged after it."
    rows: list[str] = []
    for wide, high, _deep, what in SIZES:
        await page.set_viewport_size({"width": wide, "height": high})
        await page.wait_for_timeout(80)
        for x in [*await page.evaluate(LOOK_JS), *(await page.evaluate(STYLE_JS) if what != "tablet" else [])]:
            if not any(r.endswith(x) for r in rows):
                rows.append(f"on a {what}: {x}")
    return ("Measured on a computer, a tablet and a phone:\n" + "\n".join(f"PROBLEM: {r}" for r in rows[:8]) if rows else
            "Measured on a computer, a tablet and a phone: nothing cut off, nothing overlapping, nothing wider than the screen.")


def _same_drawing(ctx, image: Path, had: dict) -> dict:
    """The looks at an earlier picture of this task that shows the same drawing, else `had`: sizes in proportion and nearly the same when small."""
    from PIL import Image, ImageChops, ImageStat
    img = on_paper(Image.open(image))[0]
    small, shape = img.resize((48, 48)), img.width / img.height
    seen = ctx.__dict__.setdefault("drawings_looked", [])
    for other, ratio, looks in seen:
        if abs(ratio / shape - 1) < 0.04 and max(ImageStat.Stat(ImageChops.difference(small, other)).mean) < 14:
            return looks
    seen.append((small, shape, had))
    return had


async def look_once(ctx, url: str, image: Path, request: str = "", faults: bool = False) -> tuple[str, str] | None:
    """describe_for with a memory. One run looked at ten pages for 850 of its 2200 seconds: the same page up to six times, also
    when nothing on it had changed (2026-12-25). The same picture gets the answer it had. A page of a site this task makes is only
    measured while it is being made (half a second against 30): all its pages are looked at together, in every size, once they are
    finished (the user's decision, 2026-12-26: "all the time is lost in this testing")."""
    import asyncio
    import hashlib
    from urllib.parse import urlsplit

    from PIL import Image
    if not faults:
        return await describe_for(ctx.model, image, request)

    def print_of() -> str:
        img = Image.open(image).convert("L")
        return f"{img.size}" + hashlib.sha1(img.resize((240, max(1, img.height * 240 // img.width))).tobytes()).hexdigest()
    pic, had = await asyncio.to_thread(print_of), ctx.__dict__.setdefault("pages_looked", {}).setdefault(urlsplit(url).path, {})
    if pic in had:
        return had[pic][0], "(nothing on it has changed since the last look, which said:)\n" + had[pic][1]
    from .pagewalk import _new_site, _plan
    root = Path(ctx.root)
    if getattr(ctx, "grant", None) is not None and not ctx.model:  # a program over MCP sees the picture itself, and nothing is opened when it answers
        return "", "Look at the picture yourself. When all pages are finished, one look_over call opens every page in the three sizes and lists what is wrong; no picture of each page is needed."
    if await asyncio.to_thread(lambda: _new_site(ctx) and _plan(root.resolve(), ctx.owner) is not None):
        return "", ("Measured, not looked at: when every page is finished and you answer, the app opens all of them together in the three sizes, looks at the pictures and gives you "
                    "the whole list. No picture of each page is needed before that.")
    drawing = url.startswith("file:")  # a file has one state; a running app shows another one after every click
    if drawing and not had:  # the same drawing under another name (its page, then the PNG made of it) is no first look (2026-12-26)
        had = await asyncio.to_thread(_same_drawing, ctx, image, had)
    if drawing and len(had) > 1:  # every look finds something: a drawing went round five times over smaller and smaller points (2026-12-26)
        return "", "Not looked at again: it was looked at, revised once and looked at after that. Hand it over as it is."
    before = next(iter(had.values()))[1] if drawing and had else ""
    if seen := await describe_for(ctx.model, image, request, faults=True, before=before):
        had[pic] = seen
    return seen


async def capture_and_review(url: str, criteria: str, root: Path, model: str = "", device: str = "", ctx=None) -> tuple[str, str, list[str]]:
    try:
        import playwright.async_api  # noqa: F401
    except ImportError:
        return "", "Playwright not installed (run install.bat).", []
    from .warm_browser import ARRIVED, Quiet, page as warm_page
    shots = root / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    out = shots / f"shot-{time.time_ns() // 1_000_000}.png"  # several pages of one reply are checked side by side
    console: list[str] = []
    from .browser import AUTO_REQUEST, _page_error, locale
    wide, high, _what = _size(device)
    async with warm_page(viewport={"width": wide, "height": high}, locale=locale()) as page:
        quiet = Quiet(page)
        page.on("console", lambda m: m.type == "error" and not (
            "Failed to load resource" in m.text and AUTO_REQUEST.search((m.location or {}).get("url", "")))
            and console.append(m.text))
        page.on("pageerror", lambda e: console.append(_page_error(e)["text"]))
        # failed requests count as page errors too (a 404 bundle, a 500 API call): reported with the console
        page.on("requestfailed", lambda r: not (r.failure or "").endswith("ERR_ABORTED") and not AUTO_REQUEST.search(r.url)
                and console.append(f"request failed: {r.failure} {r.resource_type} {r.url[-150:]}"))
        page.on("response", lambda r: r.status >= 400 and not AUTO_REQUEST.search(r.url)
                and console.append(f"HTTP {r.status} {r.request.resource_type} {r.url[-150:]}"))
        # A game / live page never goes network-idle (a socket, a loop of requests): "networkidle" made the whole
        # check fail with a 30 s timeout. Loaded first, then a short wait for the network to calm down.
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await quiet.settle()
        from .shot import MAX_HEIGHT, SCROLL
        await page.evaluate(SCROLL, MAX_HEIGHT)
        await page.evaluate(ARRIVED, 2500)
        await page.screenshot(path=str(out), full_page=True, timeout=20000)
        try:
            dom = await page.evaluate(DOM_REPORT)
        except Exception:
            dom = None
        try:
            sizes = await _measured(page, device)
        except Exception:  # noqa: BLE001 - a page that goes on somewhere else by itself
            sizes = ""
    # The facts of the page always; with a model that sees, also what only eyes find
    seen = await (look_once(ctx, url, out, criteria, faults=True) if ctx is not None else describe_for(model, out, criteria, faults=True))
    if ctx is not None and (seen or "PROBLEM" in sizes):  # each point with its lines of code; a site of others has none here
        from .browser import is_local
        if is_local(url):
            import asyncio

            from .code_place import tie
            sizes = "\n".join(await asyncio.to_thread(tie, ctx.root, sizes.splitlines()))
            seen = seen and (seen[0], "\n".join(await asyncio.to_thread(tie, ctx.root, seen[1].splitlines())))
    return str(out), ((f"{seen[0]} looked at it:\n" if seen[0] else "") + f"{seen[1]}\n\n" if seen else "") + (sizes + "\n" if sizes else "") + _dom_text(dom, bool(seen)), console


# Seconds each vision model needed for a description (moving average), learned while the app runs and saved:
# the fastest working model is asked first, a slow or silent one falls back to the next.
_SPEED_FILE = None
_SPEED: dict[str, float] = {}
VISION_NAMES = __import__("re").compile(r"[-_:.]vl\b|vl[-_:]|vision|llava|pixtral|moondream|minicpm-v|qvq", __import__("re").I)


def _speeds() -> dict[str, float]:
    global _SPEED_FILE
    if _SPEED_FILE is None:
        import json
        from ..config import DATA_DIR
        _SPEED_FILE = DATA_DIR / "vision_speed.json"
        try:
            _SPEED.update({k: float(v) for k, v in json.loads(_SPEED_FILE.read_text(encoding="utf-8")).items()})
        except (OSError, ValueError):
            pass
    return _SPEED


def _learn(model: str, seconds: float) -> None:
    import json
    sp = _speeds()
    sp[model] = round(seconds if model not in sp else sp[model] * 0.6 + seconds * 0.4, 1)
    try:
        _SPEED_FILE.write_text(json.dumps(sp, indent=1), encoding="utf-8")
    except OSError:
        pass


def _vision_candidates(configured: str, exclude: str) -> list[str]:
    """The configured vision model first (unless it proved slow), then other cloud models whose API reports
    vision, fastest known first. Local models are not used: they would compete with the task's own model."""
    from ..config import load_settings as _ls
    settings = _ls()
    found = []
    local_ok: list[str] = []
    for pid, (_, data) in list(router._MODEL_CACHE.items()):
        cfg = settings["providers"].get(pid) or {}
        if not router.usable(pid, cfg):
            continue
        if cfg.get("local"):
            # A small local vision model (moondream, qwen2.5-vl 3B, llava-phi...) is free and offline: used last,
            # and only when it fits in the free memory next to everything else (never the big chat model itself).
            try:
                from ..llm.memguard import free_memory
                room = free_memory() - 3 * 1024 ** 3
            except Exception:
                room = 0
            local_ok += [f"{pid}:{m['id']}" for m in data.get("models", [])
                         if m.get("vision") and m.get("size") and m["size"] < min(room, 6 * 1024 ** 3)]
            continue
        found += [f"{pid}:{m['id']}" for m in data.get("models", []) if m.get("vision")]
    sp = _speeds()
    # Models measured before (data/vision_speed.json) stay candidates even before the model lists are loaded (right
    # after a start, or in a helper process): the configured model alone failing left no fallback.
    found += [m for m in sp if not (settings["providers"].get(m.partition(":")[0]) or {}).get("local")
              and router.usable(m.partition(":")[0], settings["providers"].get(m.partition(":")[0]) or {})]
    # Unknown speed: models made for images (qwen-vl, llava, pixtral...) are usually far faster at it than large
    # general models that also accept images.
    guess = lambda m: sp.get(m, 20 if VISION_NAMES.search(m) else 60)  # noqa: E731
    # The configured model gets a small head start; a model measured to be much faster still goes first.
    pool = {m for m in [configured, *found] if m and m != exclude}
    best = sorted(pool, key=lambda m: guess(m) * (0.8 if m == configured else 1.0))[:4]
    return best + [m for m in local_ok if m not in best and m != exclude][:1]


def seers(model: str) -> list[str]:
    """Who can be asked to look at a picture, first choice first: the task's own model, the one of the settings, the pool."""
    order, chosen = router.eyes(model), load_settings().get("vision_model")
    if chosen and model not in order[:1]:
        order = _vision_candidates(router.helper_on(chosen), model)
    agents = [m for m in _agents_that_see() if m not in order]
    return [*order[:3 if agents else 4], *agents[:1]]


def _agents_that_see() -> list[str]:
    """The coding agents that are switched on and signed in: they look when no model of the providers can (finding 680)."""
    from .. import external_agents as ext
    on = [a for a in ("claude", "codex", "agy") if (ext._cfg().get(a) or {}).get("enabled") and ext.find(a)]
    return [m for m in (f"{ext.PID_OF[a]}:{'haiku' if a == 'claude' else ''}" for a in on) if router.availability(m)[0]]


# The whole request stood there as "what should be true", and every sign-in page came back with "nearly all requested pages are missing, the admin panel is
# not shown -> add them", "empty lower half": orders for things that were there, 30 s each (one model alone, 2026-12-26).
# A page check: its texts and headings stand in the result anyway. The description came first and the faults last: it took 25-70 s, and
# in 5 of 18 checks the answer ended before the fault, so the same pages were checked six times (2026-12-25).
FAULTS = ("Check this picture of a page for the one who made it; they have its text and need what only eyes see. One line for each thing that is wrong, the "
          "worst first, at most 6: 'PROBLEM: what and where -> FIX: what to change' (a picture that is broken, empty or shows code, overlap, cut-off or unreadable "
          "text, a word of another language, a crowded area, a part of this page that is plainly missing, an error message in the page's place). It is ONE page in ONE state, its maker is still at work on "
          "the others: never that another page, function, account or state is not to be seen here, and nothing that is only taste. With nothing wrong there is no PROBLEM line. Then one last line 'SEEN: ' with at most 25 words on what the page is and how it looks. "
          "Console, network and links are measured already: nothing about them. No description, no introduction. ")


def on_paper(img) -> tuple:
    """(RGB picture, was it see-through): what is see-through stands on white. Turned into black it was a fault nobody made: "burgundy on black, hard
    to read" was said of a logo without a ground (2026-12-26)."""
    from PIL import Image
    if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
        rgba = img.convert("RGBA")
        if rgba.getchannel("A").getextrema()[0] < 200:
            paper = Image.new("RGBA", rgba.size, "white")
            paper.alpha_composite(rgba)
            return paper.convert("RGB"), True
    return img.convert("RGB"), False


async def describe_for(model: str | None, image: Path, request: str = "", budget: float = 70, faults: bool = False, before: str = "", ask_only: str = "") -> tuple[str, str] | None:
    """A picture a tool made or was asked about, looked at in a request of its own and returned as text, so that it is not
    carried along in every later turn. The model of the task looks itself when it sees (2026-12-25: it was taken for granted
    that it sees the file, and nobody looked), else the vision model of Settings > Models, else the pool (router.eyes); one
    that is slow, busy or empty is followed by the next, all within `budget` seconds. Returns (model, description), or None
    when nobody can look. model None: do not look. Tall pages are cut to their first 2400 px, 1280 px wide."""
    if model is None or not image.is_file():
        return None
    if not (order := seers(model)):
        return None
    import asyncio
    import io

    from PIL import Image
    if router.is_local(order[0]):  # it reads a picture on this computer's processor
        budget += 240
    elif router.is_program(order[0]):  # it starts first, then opens the picture with a tool of its own
        budget += 120
    img, clear = on_paper(Image.open(image))
    if img.width > 1280:
        img = img.resize((1280, int(img.height * 1280 / img.width)))
    if img.height > 2400:
        img = img.crop((0, 0, img.width, 2400))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    data = base64.b64encode(buf.getvalue()).decode()
    # Short on purpose: the page text comes with the tool result anyway; the vision model adds what only eyes see.
    # A verbatim transcript (1500 tokens) took 60 s, a focused description takes 5-15 s.
    prompt = (FAULTS + (f"The whole work, only so that you know what it is about: {request[:600]}" if request else "")) if faults else (
        "Tell someone who cannot see this picture what is on it. First one line for each thing that is wrong, for the one who made it (overlap, cut-off "
        "text, broken images, empty areas): 'PROBLEM: what and where -> FIX: what to change'; no such line when nothing is wrong. Then in at most 80 words "
        "what the request asks, the layout from top to bottom, the main headings and buttons, images and what they show, the colours. No introduction. "
        + (f"The user's request: {request[:300]}" if request else ""))
    if clear:
        prompt += "\nThe picture has no ground of its own (see-through); it is shown to you on white."
    if ask_only:  # the model asks something: it gets that answer, not a new list of faults (each list sent it round once more)
        prompt = f"Look at this picture and answer only this, from what is really seen, in at most 90 words: {ask_only[:600]}"
    if before:
        prompt += ("\nThis is the picture AFTER its one revision. The points given before it:\n" + before[:900] + "\nSay only which of these is still plainly wrong, in the "
                   "same form, and what the revision itself broke. No new points. When neither is there, say that it is fine.")
    notes: list[str] = []

    async def ask(cand: str, wait: float) -> tuple[str, str]:
        t0 = time.monotonic()
        try:
            seen = (await router.complete(cand, [{"role": "user", "content": prompt, "images": [data]}],
                                          {"think": False, "max_tokens": 450 if faults else 300}, within=wait)).strip()
        except TimeoutError:
            raise
        except Exception as e:  # noqa: BLE001 - a failing vision model never fails the screenshot
            _learn(cand, 60)
            raise RuntimeError(f"{cand}: {str(e)[:120] or type(e).__name__}") from None
        if len(seen) < (8 if faults else 40):
            _learn(cand, 60)
            raise RuntimeError(f"{cand}: empty answer")
        _learn(cand, time.monotonic() - t0)
        return cand, seen

    # One request at a time, fastest known model first; a model that is too slow is cancelled before the next one
    # starts. No racing requests: a provider queues the requests of one key (a 4 s model waited 55 s behind another).
    # Pictures of several pages come two at a time, and the time of one begins when it is its turn: four at once ran out all together, 72 s each.
    async with _TURN.setdefault(asyncio.get_running_loop(), asyncio.Semaphore(2)):
        return await _first_answer(order, ask, budget, notes)


_TURN: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()


async def _first_answer(order: list[str], ask, budget: float, notes: list[str]) -> tuple[str, str]:
    import asyncio
    sp = _speeds()
    deadline = time.monotonic() + budget
    for cand in order:
        left = deadline - time.monotonic()
        if left < 5:
            break
        # A model gets about three times its usual time (at least 15 s); then it is cancelled and the next one asked.
        wait = min(left, max(240.0 if router.is_local(cand) else 15.0, 3 * sp.get(cand, 20)))
        try:
            return await ask(cand, wait)
        except asyncio.TimeoutError:
            notes.append(f"{cand}: no answer in {int(wait)} s")
            _learn(cand, 60)
        except RuntimeError as e:
            notes.append(str(e))
    return order[0], ("(no vision model could describe it in time: " + ("; ".join(notes) or "no answer") +
                    "; use the page text instead)")
