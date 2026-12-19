"""Claude Duet connection: the app's tools as a custom connector on the user's Claude account.

Claude reaches a connector from its own servers, so the app needs a public https address. Off by default. When it is on:
- a small web server of its own listens on 127.0.0.1 and answers ONE path, /duet/<key>/mcp (the MCP protocol of
  mcp_server.py). The app's pages, its API and remote control are not behind this address.
- ngrok gives that server the https address. Cloudflare quick tunnels cannot be used: they answer Claude's requests
  with 403 "Your request was blocked." (measured 2026-12-19: Claude-User and ClaudeBot blocked, other programs 200).
The key is 256 random bits, kept with the other secrets, and can be renewed at any time. The access level is the
connection's own (read / auto / full), apart from the one for the programs on this computer.

Changes outside the app are noticed and told (panel + notification): the address is checked again every 10 minutes
under Claude's name (blocked, unreachable), a request of Claude that this version cannot answer is kept until one
succeeds (S.refused), and docs/duet-notice.json of the project's repository brings news no check can see."""
from __future__ import annotations

import asyncio
import hmac
import json
import os
import re
import secrets
import shutil
import sys
import time
from pathlib import Path

from .config import DATA_DIR, get_secret, load_settings, save_settings, set_secret

KEY, TOKEN = "duet_key", "ngrok_authtoken"
DEFAULTS = {"enabled": False, "access": "full", "domain": "", "last_base": "", "token_ok": False}
NEWS_URL = "https://raw.githubusercontent.com/AppsTRDesign/AI-IQ-300/main/docs/duet-notice.json"
ORIGINS = ("https://claude.ai", "https://claude.com")
MAX_BODY = 8 * 1024 * 1024
DOMAIN_RX = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+")
# ngrok's error numbers -> what the panel explains (anything else is shown as ngrok said it)
NGROK_ERRORS = {"105": "token", "106": "token", "107": "token", "4018": "token", "108": "sessions", "334": "in_use",
                "313": "domain", "319": "domain", "320": "domain", "725": "quota", "727": "quota", "121": "old"}


class _State:
    server = None  # uvicorn.Server
    task: asyncio.Task | None = None
    port = 0
    ngrok = None  # subprocess
    run = 0  # every start has its number: a reader of an older ngrok changes nothing
    state = "off"  # off / starting / checking / ready / error
    error = ""
    detail = ""
    base = ""
    changed = False  # the address is another one than last time: the connector in Claude still has the old one
    seen: dict = {}  # what Claude itself asked for, since the app started: initialize / tools/list / tools/call -> time
    calls = 0
    watch = 0  # as run, for the check that goes on while the connection is open
    refused: dict = {}  # Claude's last request this version could not answer: {what, at}; {} after one that worked
    own_login = False  # the saved authtoken was refused and ngrok's own sign-in on this computer is used instead
    told = ""  # the last problem a notification was sent for
    news: list = []


S = _State()
_CHECK = secrets.token_hex(16)  # marks the app's own check, so it is not shown as Claude
_lock = asyncio.Lock()


def conf() -> dict:
    c = {**DEFAULTS, **(load_settings().get("duet") or {})}
    if c["access"] not in ("read", "auto", "full"):
        c["access"] = "read"
    return c


def key() -> str:
    k = get_secret(KEY) or ""
    if not k:
        k = secrets.token_hex(32)
        set_secret(KEY, k)
    return k


def ngrok() -> str | None:
    """ngrok on PATH, or where winget / the Microsoft Store just put it (this process keeps its old PATH)."""
    if found := shutil.which("ngrok"):
        return found
    if sys.platform != "win32":
        return None
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    for p in (local / "Microsoft" / "WinGet" / "Links" / "ngrok.exe", local / "Microsoft" / "WindowsApps" / "ngrok.exe",
              *sorted((local / "Microsoft" / "WinGet" / "Packages").glob("Ngrok.Ngrok_*/ngrok.exe"))):
        if os.path.lexists(p):  # the Store's alias is a link that is_file() does not follow
            return str(p)
    return None


# --- the one path --------------------------------------------------------------------------------------------------
async def app(scope, receive, send):
    if scope["type"] != "http":
        return

    async def answer(status: int, body: bytes = b"", headers: dict | None = None):
        head = {"cache-control": "no-store", "content-length": str(len(body)), **(headers or {})}
        if body:
            head.setdefault("content-type", "application/json")
        await send({"type": "http.response.start", "status": status,
                    "headers": [(k.encode(), v.encode("latin-1")) for k, v in head.items()]})
        await send({"type": "http.response.body", "body": body})

    m = re.fullmatch(r"/duet/([a-f0-9]{64})/mcp", scope["path"])
    if not m or not hmac.compare_digest(m[1], key()):
        # also every /.well-known/ address: "there is no sign-in here", which Claude asks for before it connects
        return await answer(404)
    head = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
    own = hmac.compare_digest(head.get("x-aiiq-check", "").encode(), _CHECK.encode())

    def refuse(what: str) -> None:
        if not own:
            S.refused = {"what": re.sub(r"[^\w ./:-]", "", what)[:120], "at": time.time()}

    if head.get("origin") and head["origin"] not in ORIGINS:
        refuse(f"Origin {head['origin']}")
        return await answer(403)
    if scope["method"] == "DELETE":
        from . import mcp_server
        mcp_server.end_session(head.get("mcp-session-id", ""))
        return await answer(204)
    if scope["method"] != "POST":
        if scope["method"] not in ("GET", "HEAD", "OPTIONS"):
            refuse(f"HTTP {scope['method']}")
        return await answer(405, headers={"allow": "POST, DELETE"})  # no server-initiated stream
    buf = bytearray()
    while True:
        part = await receive()
        if part["type"] == "http.disconnect":
            return
        buf += part.get("body", b"")
        if len(buf) > MAX_BODY:
            return await answer(413)
        if not part.get("more_body"):
            break
    try:
        body = json.loads(bytes(buf))
    except (ValueError, RecursionError):
        refuse(f"Content-Type {head.get('content-type', '-')}")
        return await answer(400, b'{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}')
    from . import mcp_server
    msgs = body if isinstance(body, list) else [body]
    sid, new = head.get("mcp-session-id", ""), ""
    for msg in msgs:
        method = msg.get("method") if isinstance(msg, dict) else None
        if method == "initialize" and not own:
            new = sid = secrets.token_hex(16)
        if not own and method in ("initialize", "tools/list", "tools/call"):
            S.seen[method] = time.time()
            S.calls += method == "tools/call"
            if method != "initialize":
                S.refused = {}
    out = []
    for x in msgs:
        r = await mcp_server.handle(x, sid, access=conf()["access"], via="Duet")
        if r:
            out.append(r)
        if r and (r.get("error") or {}).get("code") == -32601:
            refuse(f"MCP {x.get('method')}")
        elif r and x.get("method") == "initialize":
            want = str((x.get("params") or {}).get("protocolVersion") or "")
            if want not in mcp_server.PROTOCOLS:  # answered with our newest version; told only if Claude stops there
                refuse(f"MCP {want}")
    extra = {"mcp-session-id": new} if new else {}
    if not out:
        return await answer(202, headers=extra)
    await answer(200, json.dumps(out if isinstance(body, list) else out[0], ensure_ascii=False).encode("utf-8"), extra)


# --- start / stop --------------------------------------------------------------------------------------------------
async def _serve() -> None:
    import socket

    import uvicorn
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    S.port = sock.getsockname()[1]
    S.server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False, lifespan="off", ws="none",
                                             proxy_headers=False, limit_concurrency=64, timeout_keep_alive=30))
    S.server.install_signal_handlers = lambda: None  # the main server owns Ctrl+C
    S.task = asyncio.create_task(S.server.serve(sockets=[sock]))


def _fail(code: str, detail: str = "") -> None:
    S.state, S.error, S.detail, S.base = "error", code, detail[:300], ""


async def start() -> None:
    """Opens the connection (again). The address comes within seconds; its check goes on in the background."""
    async with _lock:
        await _stop()
        S.run += 1
        S.state, S.error, S.detail, S.changed, S.own_login = "starting", "", "", False, False
        exe = ngrok()
        if not exe:
            return _fail("missing")
        await _serve()
        await _tunnel(exe, S.run)


async def _tunnel(exe: str, run: int, tries: int = 0, own_login: bool = False) -> None:
    c = conf()
    argv = ["http", f"127.0.0.1:{S.port}", "--log", "stdout", "--log-format", "json", "--inspect=false"]
    if c["domain"]:
        argv += ["--url", "https://" + c["domain"]]
    env = dict(os.environ)
    tok = "" if own_login else get_secret(TOKEN) or ""
    if tok:
        env["NGROK_AUTHTOKEN"] = tok  # not on the command line, which other programs can read
        # ngrok's own config file on this computer wins over the variable (measured 2026-12-19, 3.39.11): with a token
        # in it the pasted one was never used. A config without a token, so that the pasted one counts.
        plain = DATA_DIR / "ngrok-duet.yml"
        plain.write_text('version: "3"\nagent: {}\n', encoding="utf-8")
        argv += ["--config", str(plain)]
    kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
    try:
        proc = S.ngrok = await asyncio.create_subprocess_exec(
            exe, *argv, env=env, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT, **kw)
    except OSError as e:
        return _fail("failed", str(e))
    from . import childguard
    childguard.tie(proc.pid)  # ends with the app however the app ends
    asyncio.create_task(_read(proc, exe, run, tries, bool(tok), own_login))


async def _read(proc, exe: str, run: int, tries: int, with_token: bool, own_login: bool) -> None:
    said, plain, up = "", "", False
    while line := await proc.stdout.readline():
        if run != S.run:
            return
        text = line.decode("utf-8", "replace").strip()
        try:
            d = json.loads(text)
        except ValueError:
            plain += " " + re.sub(r"^ERROR:\s*", "", text)  # the reason once more, over many lines, the last one empty
            plain = plain[-2000:]
            continue
        if not isinstance(d, dict):
            continue
        err = str(d.get("err") or "")
        if err and err not in ("<nil>", "nil"):
            said = err
        url = str(d.get("url") or "")
        if d.get("msg") == "started tunnel" and url.startswith("https://"):
            up, tries = True, 0
            S.own_login = own_login
            c = conf()
            S.base, S.state, S.changed = url, "checking", bool(c["last_base"] and c["last_base"] != url)
            save_settings({"duet": {"token_ok": True}})
            S.watch += 1
            asyncio.create_task(_watch(run, S.watch, url))
    await proc.wait()
    if run != S.run:
        return
    m = re.search(r"ERR_NGROK_(\d+)", said + plain)
    said = said or plain.strip()
    code = NGROK_ERRORS.get(m[1], "failed") if m else "failed"
    said = re.sub(r"\s+", " ", said.replace("\\r", " ").replace("\\n", " "))
    if code == "token" and with_token:
        # a wrong or revoked authtoken was pasted: ngrok may still be signed in on this computer by itself
        return await _tunnel(exe, run, tries, own_login=True)
    if code == "token":
        save_settings({"duet": {"token_ok": False}})
    S.watch += 1  # that address is gone: its checks end
    _fail(code, said)
    if code != "failed" or tries:
        _tell()
    if code == "failed" and (up or tries < 3):  # no network at start, ngrok ended by itself: again, more slowly each time
        await asyncio.sleep((5, 20, 60)[min(tries, 2)])
        if run == S.run:
            S.state = "starting"
            await _tunnel(exe, run, tries + 1, own_login)


async def _watch(run: int, watch: int, base: str) -> None:
    """Checks the address now and every 10 minutes while the connection is open (every 2 while it does not answer)."""
    def live() -> bool:
        return run == S.run and watch == S.watch

    news = 0.0
    while live():
        why = await _verify(live, base)
        if not live():
            return
        if why:
            S.state, S.error, S.detail = "error", "blocked" if why.startswith("HTTP 403") else "unreachable", why[:300]
        else:
            S.state, S.error, S.detail = "ready", "", ""
        if time.time() - news > 86400:
            news = time.time()
            await _news()
        _tell()
        for _ in range(4 if why else 20):  # a request Claude makes meanwhile is told within half a minute
            await asyncio.sleep(30)
            if not live():
                return
            _tell()


def outdated() -> str:
    """What Claude asked for that this version cannot answer, when nothing worked for a minute after it."""
    return S.refused["what"] if S.refused and time.time() - S.refused["at"] > 60 else ""


def _tell() -> None:
    """One notification per problem, also when the panel is closed."""
    what = S.error or (outdated() and "outdated") or (S.changed and "changed") or (S.news and "news:" + S.news[0]["id"]) or ""
    if what == S.told:
        return
    S.told = what
    if not what:
        return
    from . import notifier
    from .agents.checks import ui_text
    from .config import ui_lang
    lang = ui_lang()
    text = S.news[0]["text"] if what.startswith("news:") else ui_text(lang, {
        "outdated": "duet_outdated", "changed": "duet_changed"}.get(what, f"duet_err_{what}"), "Claude Duet needs your attention")
    asyncio.create_task(notifier.send(ui_text(lang, "duet_title", "Claude Duet connection"), text))


async def _news() -> None:
    """News about Duet that no check can see, written by the project: [{id, until, text: {en, tr, ...}, url}];
    "until" is the first app version that no longer needs it. No file, no network: nothing to show."""
    import httpx

    from .config import VERSION, ui_lang
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as c:
            r = await c.get(NEWS_URL)
        items = r.json().get("notices") if r.status_code == 200 and len(r.content) < 100_000 else []
    except (httpx.HTTPError, ValueError, AttributeError):
        return

    def ver(v) -> list[int]:
        return [int(x) for x in re.findall(r"\d+", str(v))[:3]]

    out = []
    for n in items if isinstance(items, list) else []:
        text = n.get("text") if isinstance(n, dict) else None
        if not isinstance(text, dict) or (n.get("until") and ver(VERSION) >= ver(n["until"])):
            continue
        say = str(text.get(ui_lang()) or text.get("en") or "")[:600]
        url = str(n.get("url") or "")
        if say:
            out.append({"id": str(n.get("id") or say)[:80], "text": say, "url": url if url.startswith("https://") else ""})
    S.news = out[:3]


async def _verify(live, base: str) -> str:
    """Claude's first steps over the public address, under Claude's name: "" when they pass, else why not."""
    import httpx
    url, why = f"{base}/duet/{key()}/mcp", ""
    head = {"User-Agent": "Claude-User", "X-AIIQ-Check": _CHECK, "Accept": "application/json, text/event-stream"}
    for wait in (0, 2, 4, 8, 15):
        await asyncio.sleep(wait)
        if not live():
            return ""
        try:
            async with httpx.AsyncClient(timeout=15, headers=head, trust_env=False) as c:
                a = await c.post(url, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"}}})
                b = await c.post(url, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            if a.status_code == b.status_code == 200 and b.json().get("result", {}).get("tools"):
                return ""
            why = f"HTTP {a.status_code} / {b.status_code} {a.headers.get('ngrok-error-code', '')}".strip()
        except (httpx.HTTPError, ValueError) as e:
            why = f"{type(e).__name__}: {e}"
    return why


async def _stop() -> None:
    S.run += 1
    p, S.ngrok = S.ngrok, None
    if p and p.returncode is None:
        try:
            p.terminate()
            await asyncio.wait_for(p.wait(), 5)
        except ProcessLookupError:
            pass
        except asyncio.TimeoutError:
            p.kill()
    if S.server:
        S.server.should_exit = True
        try:
            await asyncio.wait_for(S.task, 5)
        except (asyncio.TimeoutError, Exception):  # noqa: BLE001
            S.task.cancel()
    S.server = S.task = None
    S.state, S.error, S.detail, S.base, S.port = "off", "", "", "", 0


async def stop() -> None:
    async with _lock:
        await _stop()


# --- settings ------------------------------------------------------------------------------------------------------
def clean_domain(raw: str) -> str:
    """'https://name.ngrok-free.app/' -> 'name.ngrok-free.app'; '' stays ''. ValueError for anything else."""
    d = re.sub(r"^https?://", "", raw.strip().lower()).rstrip("/")
    if d and (len(d) > 253 or not DOMAIN_RX.fullmatch(d)):
        raise ValueError("duet_domain")
    return d


async def update(enabled: bool | None, access: str | None, domain: str | None, authtoken: str | None) -> None:
    before, patch = conf(), {}
    if access is not None:
        if access not in ("read", "auto", "full"):
            raise ValueError("duet_config")
        patch["access"] = access  # takes effect with the next request; Claude reads the tool list again on reconnect
    if domain is not None:
        patch["domain"] = clean_domain(domain)
    if enabled is not None:
        patch["enabled"] = enabled
    if authtoken is not None:
        tok = (authtoken.split() or [""])[-1]  # also the whole "ngrok config add-authtoken ..." line of ngrok's page
        if tok.startswith("ngrok_pat_"):
            raise ValueError("duet_access_token")
        if tok and not re.fullmatch(r"[A-Za-z0-9_-]{20,200}", tok):
            raise ValueError("duet_authtoken")
        set_secret(TOKEN, tok or None)
        patch["token_ok"] = False
    save_settings({"duet": patch})
    now = conf()
    if not now["enabled"]:
        await stop()
    elif not before["enabled"] or authtoken is not None or now["domain"] != before["domain"]:
        await start()


async def renew_key() -> None:
    """The old address stops at once; Claude needs the new one."""
    set_secret(KEY, None)
    key()
    S.seen.clear()
    if conf()["enabled"]:
        await start()


def address_taken() -> None:
    """The user copied the address: from now on a different one counts as changed."""
    if S.base:
        save_settings({"duet": {"last_base": S.base}})
        S.changed = False


async def install() -> tuple[bool, str]:
    if ngrok():
        return True, ""
    winget = shutil.which("winget")
    if sys.platform != "win32" or not winget:
        return False, "Install ngrok: https://ngrok.com/download"
    p = await asyncio.create_subprocess_exec(
        winget, "install", "--id", "Ngrok.Ngrok", "--exact", "--source", "winget", "--silent", "--disable-interactivity",
        "--accept-source-agreements", "--accept-package-agreements", stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT, creationflags=0x08000000)
    try:
        out, _ = await asyncio.wait_for(p.communicate(), 600)
    except asyncio.TimeoutError:
        p.kill()
        return False, "winget took more than 10 minutes"
    return bool(ngrok()), out.decode("utf-8", "replace")[-400:]


def status() -> dict:
    from . import mcp_server
    c = conf()
    return {"enabled": c["enabled"], "access": c["access"], "domain": c["domain"], "ngrok": bool(ngrok()),
            "token_saved": bool(get_secret(TOKEN)), "token_ok": c["token_ok"], "own_login": S.own_login,
            "state": S.state, "error": S.error,
            "detail": S.detail, "base": S.base, "url": f"{S.base}/duet/{key()}/mcp" if S.base else "",
            "changed": S.changed, "outdated": outdated(), "news": S.news, "seen": dict(S.seen), "calls": S.calls, "tools": len(mcp_server.tool_names(c["access"])),
            "root": mcp_server.cfg()["root"]}
