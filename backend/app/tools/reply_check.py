"""What one reply wrote, checked at once when its last call is done, before the model reads the results.

The code: every language's own checker over all files of the reply together (langserver.together). Then the program itself:
a copy of a site that has all its pieces is started and its pages are asked for, so an error that shows only when the code
runs (a constant that is not there, a file loaded twice, a database that refuses a row) reaches the model with its file and
line in the same moment, in the chat, in a team and in the office alike."""
from __future__ import annotations

import asyncio
import contextlib
import html
import http.cookiejar
import logging
import re
import shutil
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

log = logging.getLogger("aiiq.reply_check")

WRITES = {"write_file", "edit_file"}
PAGES, SECONDS = 40, 12.0
MAX_FILES = 1500
_FORM = re.compile(r"<form\b([^>]*)>(.*?)</form>", re.I | re.S)
_FIELD = re.compile(r"<(?:input|button)\b[^>]*>", re.I)
_ANY_FIELD = re.compile(r"<(input|button)\b[^>]*>|<(select|textarea)\b[^>]*>(.*?)</\2>", re.I | re.S)
_BROKE = re.compile(r"(?:PHP )?(?:Fatal error|Parse error|Warning|Uncaught \w+)\b[^\n]{0,400}")


def begin(ctx, names: list[str]) -> None:
    """Before the calls of a reply run: with several files among them the check waits for the last one."""
    ctx.check_together = sum(n in WRITES for n in names) > 1


async def end(ctx, names: list[str], whole: bool = True) -> str:
    """After the last call: what goes with the results ("" when there is nothing to say). whole: False for a team member
    whose teammates are still writing the other pieces: the program is not run then."""
    from .. import places
    from . import langserver
    ctx.check_together = False
    ctx.__dict__["reply_seen"] = None  # what the chat shows of this check: (files looked at, what is told to the model)
    files = len(ctx.check_links) or sum(n in WRITES for n in names)
    if places.for_ctx(ctx):  # the files are on another computer
        ctx.check_waiting, ctx.check_links, ctx.check_pages = {}, {}, {}
        return ""
    wrote = any(n in WRITES for n in names)
    try:
        said, clean = await langserver.together(ctx) if ctx.check_links else ("", wrote)
        pages = [p for x in ctx.check_pages if (p := Path(x)).is_file()][:8]
        ctx.check_pages = {}
        if pages:
            from .registry import js_check
            few = asyncio.Semaphore(3)  # each opens a browser of its own

            async def one(p):
                async with few:
                    return await js_check(p)
            for p, js in zip(pages, await asyncio.gather(*(one(p) for p in pages))):
                if "JavaScript ERRORS" in js:
                    said, clean = said + f"\n[App] {p.name}: {js}", False
        left = await langserver.reminder(ctx)
        if whole and wrote and clean and not ctx.broken_uses:
            said += await first_run(ctx)
        if "start" in names and not said:
            said = await live_run(ctx)
        wrong = [x[2:] for x in (said + left).split("\n") if x.startswith("- ")]
        if files and (wrong or files > 1):  # a reply that only read files repeats nothing in the chat ("0 files checked together")
            ctx.__dict__["reply_seen"] = (files, wrong)
        return said + left
    except Exception as e:  # noqa: BLE001 - a check never stops the work
        log.info("reply not checked: %s: %s", type(e).__name__, e)
        return ""


async def first_run(ctx) -> str:
    """The site in a copy of its own, every page asked for once as a visitor: errors with file and line. Only what runs on
    the server is meant; how the pages look is looked at when all is finished (pagewalk)."""
    from . import code_links
    from .pagewalk import _files, _plan
    root = Path(ctx.root).resolve()
    if str(root).startswith("\\\\") or not any(Path(c).suffix.lower() in (".php", ".sql", ".inc", ".env") for c in ctx.files_changed[-60:]):
        return ""
    files = [p for p in await asyncio.to_thread(lambda: list(_files(root))) if p.suffix.lower() in (".php", ".sql", ".inc", ".ini", ".env", ".json")]
    if not files or len(files) > MAX_FILES:
        return ""
    now = tuple(sorted((str(p), p.stat().st_mtime_ns) for p in files))
    if ctx.__dict__.get("ran_at") == now:
        return ""
    # it ran whole once: again only when a fault is to be put right or a page came to it. Every small change waited 25 s for the whole
    # site, and all of it is opened once more at the end anyway (2026-12-26)
    if (ran := ctx.__dict__.get("ran_files")) and not ctx.__dict__.get("ran_wrong") and not {str(p) for p in files if p.suffix.lower() in (".php", ".sql")} - ran:
        return ""
    # a file the code still waits for is not an error yet
    rows, _ = await asyncio.to_thread(code_links.look, root, [p for p in files if p.suffix.lower() == ".php"])
    if any(not code_links.stops(say) for _, _, say in rows):
        return ""
    plan = await asyncio.to_thread(_plan, root, ctx.owner)
    if not plan or plan.get("names") != "php" or not plan.get("own_data"):
        return ""
    ctx.__dict__["ran_at"], ctx.__dict__["ran_files"] = now, {str(p) for p in files}
    plan["goal"] = str(getattr(ctx, "goal", "") or "")[:6000]
    t0 = time.monotonic()
    wrong, opened = await asyncio.wait_for(asyncio.to_thread(_run, root, plan), 75)
    log.info("first run: %s pages, %s wrong, %.1f s", opened, len(wrong), time.monotonic() - t0)
    guest = "as a visitor" + (f", then signed in as {' and as '.join(plan['as'])}" if plan.get("as") else " who is not signed in")
    forms = f", {plan['sent']} forms filled in and sent" if plan.get("sent") else ""
    # half-built: a file of the project that is still to be written is no fault of the ones that are there
    wrong = [x for x in wrong if not re.search(r"Failed to open stream: No such file|Failed opening '|Failed opening required", x)]
    had, ctx.__dict__["ran_wrong"] = ctx.__dict__.get("ran_wrong"), wrong
    if wrong:
        return (f"\n[App] The app started a copy of this project and asked for its pages {guest} ({opened} opened{forms}). They fail:\n"
                + "\n".join(f"- {x}" for x in wrong[:10]) + (f"\n- ... {len(wrong) - 10} more" if len(wrong) > 10 else "")
                + "\nPut the cause right in your next reply; the app runs it again by itself.")
    if dead := _dead(plan):
        return dead
    if opened and had:  # it failed before and is right now; a first run without a fault needs no word
        return f"\n[App] The app started a copy of this project and opened {opened} page(s) {guest}{forms}: none of them fails."
    return ""


async def live_run(ctx) -> str:
    """A server of any other kind (Node, Python, Java, Go ...) that the reply has just started: its pages, asked for once."""
    from .pagewalk import _plan
    root = Path(ctx.root).resolve()
    plan = await asyncio.to_thread(_plan, root, ctx.owner)
    if not plan or not plan.get("url"):
        return ""
    wrong, opened = await asyncio.wait_for(asyncio.to_thread(_run, root, plan), 45)
    dead = _dead(plan)
    if wrong:
        return dead + (f"\n[App] The app asked the server for its pages ({opened} opened, as a visitor who is not signed in). They fail:\n" + "\n".join(f"- {x}" for x in wrong[:10])
                + "\nPut the cause right in your next reply.")
    return dead or (f"\n[App] The app asked the server for the pages of its menu: {opened} opened, none of them fails." if opened else "")


def _dead(plan: dict) -> str:
    """Links of the pages that answer 404: they were counted under "none of them fails"."""
    rows = plan.get("dead") or {}
    return "\n[App] Links that lead nowhere (404), unless their page is still to come:\n" + "\n".join(f"- {to} (linked on {on})" for to, on in list(rows.items())[:10]) if rows else ""


def _text(r, most: int = 600_000, secs: float = 6.0) -> str:
    """The body of an answer that is text. A stream without an end (text/event-stream) held the whole task for ever: the time limit
    of the connection counts for each piece, not for all of them (2026-12-26)."""
    kind = (r.headers.get("Content-Type") or "text/html").lower()
    if "event-stream" in kind or not re.search(r"text/|json|xml|javascript", kind):
        return ""
    data, until, read = b"", time.monotonic() + secs, getattr(r, "read1", None) or r.read
    while len(data) < most and time.monotonic() < until and (more := read(65536)):
        data += more
    return data.decode("utf-8", "replace")


def _attr(tag: str, name: str) -> str:
    m = re.search(r"""(?<![\w-])%s\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""" % name, tag, re.I)
    return html.unescape(next((x for x in m.groups() if x is not None), "")) if m else ""


def _sign_in(web, door: str, names: list[str], word: str) -> tuple[str, str]:
    """In through the page's own form, its hidden fields included: (the address behind it, the name that opened it)."""
    for name in names[:3]:
        with web.open(door, timeout=8) as r:
            page, at = _text(r), r.geturl()
        form = next((m for m in _FORM.finditer(page) if len(re.findall(r"type\s*=\s*[\"']?password", m[2], re.I)) == 1), None)
        if not form:
            break
        values, before = {}, ""
        for tag in _FIELD.findall(form[2]):
            n, kind = _attr(tag, "name"), (_attr(tag, "type") or ("submit" if tag[:7].lower() == "<button" else "text")).lower()
            if not n or kind in ("checkbox", "radio", "file", "reset"):
                continue
            if kind == "password":
                values[n] = word
                if before:
                    values[before] = name
            else:
                values[n] = _attr(tag, "value")
                before = n if kind in ("text", "email", "tel", "number") and not any(k == "password" for k in values) else before
        try:
            with web.open(urljoin(at, _attr(form[1], "action")), urllib.parse.urlencode(values).encode(), timeout=8) as r:
                if not re.search(r"<input\b[^>]*type\s*=\s*[\"']?password", _text(r), re.I):
                    return r.geturl(), name
        except urllib.error.HTTPError as e:
            if e.code >= 500:  # what it fell over is in the server's log
                return e.geturl(), name
    return "", ""


def _asked_name(web_of, doors: list[str], name: str, word: str, goal: str) -> str:
    """The request gives a user name with this password ("yonetici / deneme123"), and the site takes only another one (an
    e-mail address): the user stood before a door their own words did not open. "" when they do, or when none was given."""
    at = goal.find(word)
    if at < 0 or name.lower() in goal.lower():
        return ""
    # only a pair the user wrote as one ("yonetici / deneme123"): any five words before a password were tried as names (2026-12-26)
    said = [m[1]] if (m := re.search(r"([\w.@+-]{3,60})\s*[/|]\s*[\"'`]?$", goal[max(0, at - 80):at])) else []
    for w in reversed(said):
        for door in doors:
            with contextlib.suppress(OSError, ValueError):
                if _sign_in(web_of(), door, [w], word)[0]:
                    return ""
    return f"the sign-in the request gives (\"{' '.join(goal[max(0, at - 40):at + len(word)].split())}\") does not open the site; it opens only with `{name}`. The page has to take the name from the request as well" if said else ""


def _forms(page: str, at: str) -> list[tuple[tuple, str, str]]:
    """The forms of a page that send something (POST): (which form it is, address it goes to, its inside). Not the sign-in: that is `_sign_in`."""
    out = []
    for m in _FORM.finditer(page):
        if _attr(m[1], "method").lower() != "post" or re.search(r"type\s*=\s*[\"']?file", m[2], re.I):
            continue
        fields = [_attr(f[0], "name") + ("=" + v if _attr(f[0], "type").lower() in ("hidden", "submit") and not re.search(r"\d", v := _attr(f[0], "value")) else "") for f in _ANY_FIELD.finditer(m[2])]
        shown = [f for f in _ANY_FIELD.finditer(m[2]) if (_attr(f[0], "type") or "text").lower() not in ("hidden", "submit", "button") and not f[0].lower().startswith("<button")]
        if len(shown) == 2 and len(re.findall(r"type\s*=\s*[\"']?password", m[2], re.I)) == 1:
            continue
        to = urljoin(at, _attr(m[1], "action") or at)
        out.append(((urlsplit(to).path, *sorted(f for f in fields if f)), to, m[2]))
    return out


def _filled(inside: str) -> dict[str, str]:
    """What a visitor who fills in everything would send."""
    day = time.strftime("%Y-%m-%d", time.localtime(time.time() + 86400))
    by = {"email": "deneme@ornek.com", "tel": "05551112233", "url": "https://ornek.com", "password": "Deneme123!", "date": day, "time": "10:30",
          "datetime-local": day + "T10:30", "month": day[:7], "color": "#336699"}
    values, pressed, chosen = {}, False, set()
    for f in _ANY_FIELD.finditer(inside):
        head = f[0][:f[0].index(">") + 1]
        name, kind = _attr(head, "name"), (_attr(head, "type") or "text").lower()
        if not name or re.search(r"\sdisabled\b", head, re.I):
            continue
        if (f[2] or "").lower() == "select":
            options = [(_attr(o[0], "value") if "value" in o[0].lower() else re.sub(r"<[^>]+>", "", o[2]).strip(), "selected" in o[1].lower() and "disabled" not in o[1].lower())
                       for o in re.finditer(r"<option\b([^>]*)>([^<]*)", f[3], re.I)]
            values[name] = next((v for v, on in options if on and v), next((v for v, _ in options if v), ""))
        elif (f[2] or "").lower() == "textarea":
            values[name] = html.unescape(f[3]).strip() or "Deneme metni bir iki"
        elif kind in ("submit", "button") or f[0][:7].lower() == "<button":
            if not pressed and kind != "button":
                values[name], pressed = _attr(head, "value"), True
        elif kind == "radio":
            if name not in chosen:
                chosen.add(name)
                values[name] = _attr(head, "value")
        elif kind == "checkbox":
            if re.search(r"\s(?:required|checked)\b", head, re.I):
                values[name] = _attr(head, "value") or "on"
        elif kind == "hidden":
            values[name] = _attr(head, "value")
        elif kind not in ("reset", "image"):
            values[name] = _attr(head, "value") or (_attr(head, "min") or "1" if kind in ("number", "range") else by.get(kind, "Deneme metni"))[:int(n) if (n := _attr(head, "maxlength")).isdigit() and int(n) else 99]
    return values


def _run(root: Path, plan: dict) -> tuple[list[str], int]:
    from .pagewalk import _OURS, _accounts, _here, _not_there, _open_copy, _unlinked_doors
    from .servers import errors_in
    box, proc, live = Path(tempfile.mkdtemp(prefix="aiiq_run_")).resolve(), None, plan.get("proc")
    try:
        copy, base = None, plan.get("url")
        if not base:
            proc, copy, base = _open_copy(root, plan, box)
            if not proc:
                return [], 0
        gone, text_log = _not_there(copy, plan) if copy else (lambda u: False), box / "server.log"
        count = live.lines if live else 0

        def printed() -> list[str]:
            nonlocal read, count
            if live:
                new = list(live.tail)[-min(live.lines - count, 200):] if live.lines > count else []
                count = live.lines
                return new
            data = text_log.read_bytes()
            new, read = data[read:].decode("utf-8", "replace").splitlines(), len(data)
            return [x for x in new if not _OURS.search(x)]

        def visitor():
            return urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        web, who, accounts, doors, until = visitor(), "", None, [], SECONDS
        host, t0, read = urlsplit(base).netloc, time.monotonic(), 0
        todo, seen, kinds, wrong = [base, *(urljoin(base, x) for x in _unlinked_doors(copy / plan["cwd"]))] if copy else [base], set(), {}, {}
        opened, heard, came = 0, set(), {}
        plan["as"], plan["sent"] = [], 0
        key_in, again = None, set()  # how this visitor came in, the pages it was turned away from
        waiting, sent = {}, set()  # the forms seen on this visitor's pages, those already tried

        def note(rows: list[str], place: str) -> None:
            for x in rows[:3]:
                x = re.sub(r"\s+", " ", _here(x, copy))[:420]
                what = re.sub(r"^(?:PHP [\w ]+:|\[\d+\]: \w+ \S+ -) ?", "", x)  # the server says it twice: as an error and with the request
                if what not in heard:
                    heard.add(what)
                    wrong[x] = place + (f" (signed in as {who})" if who else "")

        def send() -> None:
            """The forms are sent as well, filled in: a booking the database refused showed only when somebody pressed the button (2026-12-26)."""
            t1 = time.monotonic()
            if who and waiting:
                with contextlib.suppress(OSError, ValueError):
                    _sign_in(web, *key_in)
            for which, page_url in sorted(waiting.items(), key=lambda w: bool(re.search(r"(?i)delet|remov|\bsil|iptal|cancel|logout|cikis|destroy", " ".join(w[0])))):
                if which in sent or len(sent) >= 24 or time.monotonic() - t1 > 5:
                    continue
                sent.add(which)
                try:
                    with web.open(page_url, timeout=8) as r:  # once more: its token is of this moment
                        form = next((f for f in _forms(_text(r), r.geturl()) if f[0] == which), None)
                    printed()
                    if not form:
                        continue
                    plan["sent"] += 1
                    try:
                        with web.open(form[1], urllib.parse.urlencode(_filled(form[2])).encode(), timeout=8) as r:
                            code, body = r.status, _text(r, 100_000)
                    except urllib.error.HTTPError as e:
                        code, body = e.code, _text(e, 100_000)
                    if code == 404:  # "no parcel with this number" is a right answer; only an address that is not there at all is wrong
                        try:
                            with web.open(form[1], timeout=8):
                                code = 200
                        except urllib.error.HTTPError as e:
                            code = e.code if e.code == 404 else 200
                except (OSError, ValueError):
                    continue
                time.sleep(0.03)
                rows = errors_in(printed(), copy)
                if not rows and (code >= 500 or code in (404, 405)):
                    plain = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())
                    rows = [m[0] if (m := _BROKE.search(plain)) else f"answers {code}: {plain[:200]}"]
                note(rows, (urlsplit(page_url).path.lstrip("/") + (f"?{urlsplit(page_url).query}" if urlsplit(page_url).query else "") or "/") + ", after its form is filled in and sent")
            waiting.clear()
        while True:
            if not todo or opened >= PAGES or time.monotonic() - t0 > until:
                if waiting:
                    send()
                # the pages behind the sign-in, with the example accounts the site brings along: the administration's
                # errors came to light only when a model had signed in by hand, much later (2026-12-26)
                if accounts is None:
                    accounts = _accounts(copy) if copy and doors else []
                if not accounts or time.monotonic() - t0 > SECONDS + 12:
                    break
                names, word = accounts.pop(0)
                web, who, seen, kinds, todo = visitor(), "", set(), {}, []
                for door in sorted(doors, key=lambda d: -urlsplit(d).path.count("/")):
                    try:
                        inside, name = _sign_in(web, door, names, word)
                    except (OSError, ValueError):
                        inside = name = ""
                    if inside:
                        if not plan.get("asked") and (lacks := _asked_name(visitor, doors, name, word, plan.get("goal") or "")):
                            plan["asked"] = True
                            wrong[lacks] = urlsplit(door).path.lstrip("/")
                        printed()
                        who, key_in, again, todo, until = name, (door, [name], word), set(), [inside, base], min(time.monotonic() - t0 + 8, SECONDS + 14)
                        plan["as"].append(who)
                        break
                opened_before, opened = opened, 0
                plan["opened"] = plan.get("opened", 0) + opened_before
                continue
            url = todo.pop(0).split("#")[0]
            key = re.sub(r"=\d+", "=N", url)  # one record of a kind is enough
            if key in seen or kinds.get(urlsplit(url).path, 0) >= 15 or gone(url):
                continue
            seen.add(key)
            kinds[urlsplit(url).path] = kinds.get(urlsplit(url).path, 0) + 1
            try:
                with web.open(url, timeout=8) as r:
                    code, kind, body, at = r.status, r.headers.get("Content-Type") or "", _text(r), r.geturl()
            except urllib.error.HTTPError as e:
                code, kind, body, at = e.code, e.headers.get("Content-Type") or "", _text(e, 100_000), url
            except (OSError, ValueError) as e:
                code, kind, body, at = 0, "", f"{type(e).__name__}: {e}", url
            if urlsplit(at).netloc != host:
                continue
            if who and url not in again and urlsplit(at).path != urlsplit(url).path and any(urlsplit(at).path == urlsplit(d).path for d in doors):
                again.add(url)  # sent to the sign-in: a page before was the way out, or this one is not for this account
                with contextlib.suppress(OSError, ValueError):
                    if _sign_in(web, *key_in)[0]:
                        seen.discard(key)
                        todo.insert(0, url)
                continue
            opened += 1
            time.sleep(0.15 if live else 0.03)
            rows = errors_in(printed(), copy or root)
            name = urlsplit(url).path.lstrip("/") + (f"?{urlsplit(url).query}" if urlsplit(url).query else "") or "/"
            if not rows and code in (0, *range(500, 600)):
                plain = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())
                rows = [(m[0] if (m := _BROKE.search(plain)) else f"answers {code or 'nothing'}: {plain[:200]}")]
            note(rows, name)
            if code == 404 and not rows and url in came:
                plan.setdefault("dead", {}).setdefault(name, came[url])
            if copy and plan.get("forms") and code < 400 and "html" in kind:
                for which, _, _ in _forms(body, at):
                    if which not in sent:
                        waiting.setdefault(which, at)
            if copy and not who and code < 400 and len(doors) < 4 and url not in doors and len(re.findall(r"<input\b[^>]*type\s*=\s*[\"']?password", body, re.I)) == 1:
                doors.append(at)
            if "html" in kind and code < 400:
                # the real program and its real data: only the pages its menu names are asked for. "/remove?item=apple" and "/reset"
                # are links too, and following them emptied somebody's cart (2026-12-26)
                places = body if copy else " ".join(re.findall(r"(?is)<(?:nav|header)\b.*?</(?:nav|header)>", body))
                for m in re.finditer(r"""<a\b[^>]*?\shref\s*=\s*(["'])(.*?)\1""", places, re.I | re.S):
                    to = urljoin(at, html.unescape(m[2].strip()))
                    if urlsplit(to).netloc == host and urlsplit(to).scheme.startswith("http") and (copy or not urlsplit(to).query and not re.search(r"/\d+(?:/|#|$)", to)):
                        todo.append(to)
                        came.setdefault(to.split("#")[0], name)
        return [f"{name}: {x}" for x, name in wrong.items()], opened + plan.get("opened", 0)
    finally:
        if proc:
            proc.kill()
            proc.wait()
        shutil.rmtree(box, True)
