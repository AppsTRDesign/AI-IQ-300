"""Remote control: the app on a phone (or another computer) while this PC stays on.

Off by default. When it is on, a second web server serves the same app on the LAN (0.0.0.0:<port>, 8301 by
default); the main one stays on 127.0.0.1. Every /api and /ws request that comes through the remote server needs a
paired device: the PC shows a one-time pairing code as a QR code (10 minutes, single use), the phone opens the link,
and gets its own device token as an HttpOnly cookie. Devices are listed and can be removed; only a hash of each
token is stored (data/remote.json). Settings of the remote feature itself can only be changed on the PC.

Optional: a Cloudflare quick tunnel (cloudflared) gives an https address that works outside the home network (and
lets the phone show notifications, which browsers allow only on https). Tasks sent from a remote device run in
"ask" mode by default (every risky step waits for an approval on the phone). While remote control is on, Windows is
kept from sleeping (the screen may still turn off)."""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

from . import aside
from .config import DATA_DIR, atomic_write, load_settings, read_to_save, save_settings

STATE_FILE = DATA_DIR / "remote.json"
COOKIE = "aiiq_remote"
CODE_TTL = 600
MAX_DEVICES = 20
DEFAULTS = {"enabled": False, "port": 8301, "ask_mode": True, "keep_awake": True, "tunnel": False}
_LOCK = threading.Lock()
# Paths a remote page may load before it is paired: the app shell (so it can show the pairing screen) and pairing.
OPEN_PATHS = ("/api/remote/pair", "/api/remote/whoami",
              # OAuth sign-in callbacks: Google / an MCP server's sign-in page sends the browser back here through the
              # tunnel's https address. They need no pairing: each only completes a sign-in this app started itself
              # (an unknown state is refused), and it answers with a small result page, nothing else.
              "/api/connections/google/callback", "/api/mcp/oauth/callback")


def conf() -> dict:
    return {**DEFAULTS, **(load_settings().get("remote") or {})}


def _read() -> dict:
    try:
        d = json.loads(STATE_FILE.read_text(encoding="utf-8-sig"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(d: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(STATE_FILE, json.dumps(d, ensure_ascii=False, indent=1))


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# --- pairing ----------------------------------------------------------------------------------------------------
_CODE: dict = {}  # {"code", "expires", "fails"} - in memory only: a restart cancels a code nobody used


def new_code() -> dict:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I: easy to type by hand too
    code = "".join(secrets.choice(alphabet) for _ in range(8))
    _CODE.clear()
    _CODE.update(code=code, expires=time.time() + CODE_TTL, fails=0)
    return {"code": code, "expires": _CODE["expires"]}


def pair(code: str, name: str, ip: str = "") -> str:
    """A valid code -> a new device token (returned once, stored only as a hash). Wrong codes count; after 10 the
    code is void (an 8-character code from 32 letters cannot be guessed in 10 tries)."""
    c = _CODE
    if not c or time.time() > c.get("expires", 0):
        raise PermissionError("expired")
    if not hmac.compare_digest(code.strip().upper(), c["code"]):
        c["fails"] = c.get("fails", 0) + 1
        if c["fails"] >= 10:
            c.clear()
        raise PermissionError("wrong")
    c.clear()  # single use
    token = secrets.token_urlsafe(32)
    with _LOCK:
        d = read_to_save(STATE_FILE)
        devs = d.setdefault("devices", [])
        devs.append({"id": secrets.token_hex(6), "name": (name or "device")[:80], "hash": _hash(token),
                     "created": time.time(), "last_seen": time.time(), "ip": ip})
        d["devices"] = devs[-MAX_DEVICES:]
        _write(d)
    return token


def check(token: str | None, ip: str = "") -> dict | None:
    """The device a token belongs to (and its last-seen time updated at most once a minute), or None."""
    if not token:
        return None
    h = _hash(token)
    d = _read()
    for dev in d.get("devices", []):
        if hmac.compare_digest(dev.get("hash", ""), h):
            if time.time() - dev.get("last_seen", 0) > 60:
                # the time is only shown in the device list: a file held by another program never refuses the device
                with _LOCK, contextlib.suppress(OSError):
                    d2 = read_to_save(STATE_FILE)
                    for x in d2.get("devices", []):
                        if x.get("id") == dev["id"]:
                            x["last_seen"], x["ip"] = time.time(), ip or x.get("ip", "")
                    _write(d2)
            return dev
    return None


def devices() -> list[dict]:
    return [{k: v for k, v in x.items() if k != "hash"} for x in _read().get("devices", [])]


def forget(dev_id: str) -> bool:
    with _LOCK:
        d = read_to_save(STATE_FILE)
        before = len(d.get("devices", []))
        d["devices"] = [x for x in d.get("devices", []) if x.get("id") != dev_id]
        _write(d)
        return len(d["devices"]) < before


def device_name(ua: str) -> str:
    ua = ua or ""
    for rx, name in ((r"iPhone", "iPhone"), (r"iPad", "iPad"), (r"Android[^;)]*;\s*([^;)]+?)(?:\s+Build|\))", None),
                     (r"Android", "Android"), (r"Macintosh", "Mac"), (r"Windows", "Windows"), (r"Linux", "Linux")):
        m = re.search(rx, ua)
        if m:
            base = name or m.group(1).strip()
            br = "Edge" if "Edg/" in ua else "Firefox" if "Firefox" in ua else "Safari" if "Safari" in ua and "Chrome" not in ua else "Chrome"
            return f"{base} · {br}"
    return "device"


# --- addresses ----------------------------------------------------------------------------------------------------
def lan_ips() -> list[str]:
    ips: list[str] = []
    try:  # the address of the interface that reaches the internet (no packet is sent)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ips.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith("127.") and not ip.startswith("169.254."):
                ips.append(ip)
    except OSError:
        pass
    # private ranges first (the phone on the same Wi-Fi), virtual adapters (WSL / Hyper-V 172.x) last
    def rank(ip: str) -> int:
        return 0 if ip.startswith("192.168.") else 1 if ip.startswith("10.") else 2
    return sorted(ips, key=rank)


def qr_svg(text: str) -> str:
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


# --- the remote server ------------------------------------------------------------------------------------------
def _cookie(scope: dict) -> str | None:
    for k, v in scope.get("headers") or []:
        if k == b"cookie":
            for part in v.decode("latin-1").split(";"):
                name, _, val = part.strip().partition("=")
                if name == COOKIE:
                    return val
        if k == b"authorization":
            val = v.decode("latin-1")
            if val.lower().startswith("bearer "):
                return val[7:].strip()
    return None


class RemoteApp:
    """The ASGI app of the remote server: marks every request as remote and lets /api and /ws through only for a
    paired device. The page itself (index.html, assets) loads without pairing so it can show the pairing screen."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        scope["aiiq_remote"] = True
        path = scope.get("path", "")
        if path.startswith(("/remote-mcp/", "/.well-known/")) and scope["type"] == "http":
            from duet_probe import handle_remote
            return await handle_remote(scope, receive, send)
        if path.startswith("/pv/"):
            # a local page (a working-folder file, a local site) for the in-app browser on this device: the random
            # token in the path was handed out to a paired device only (gateway.py)
            from . import gateway
            return await gateway.handle(scope, receive, send)
        guarded = path.startswith("/api") or path.startswith("/ws")
        # message web hooks of workflows (WhatsApp, SMS services): their secret key is in the path (workflows/inbox.py)
        if guarded and path not in OPEN_PATHS and not path.startswith("/api/hooks/"):
            ip = (scope.get("client") or ("", 0))[0]
            dev = check(_cookie(scope), ip)
            if not dev:
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 4401})
                    return
                body = json.dumps({"detail": {"code": "remote_unpaired", "message": "Pair this device first"}}).encode()
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"), (b"cache-control", b"no-store")]})
                await send({"type": "http.response.body", "body": body})
                return
            scope["aiiq_device"] = dev.get("id")
        return await self.app(scope, receive, send)


class _State:
    server = None  # uvicorn.Server
    task: asyncio.Task | None = None
    port = 0
    error = ""
    tunnel = None  # subprocess
    tunnel_run = 0  # counts every start and stop: a start that was overtaken (switched off meanwhile) ends itself
    tunnel_url = ""  # published only once the address really answers (see _tunnel_verify)
    tunnel_pending = ""  # the address cloudflared printed, still being checked
    tunnel_error = ""
    tunnel_since = 0.0  # when this tunnel's address came (the page shows how long the check has run)
    tunnel_ok_at = 0.0
    tunnel_renewed = False  # one new quick tunnel per start when Cloudflare never publishes the first name
    awake: threading.Event | None = None


S = _State()
_RUN = asyncio.Lock()  # one start / stop at a time: the switch is also in the side panel


def port_taken(port: int) -> bool:
    """Another program has this port. Asked on 127.0.0.1 too: Windows lets 0.0.0.0 bind next to a program that listens
    only on 127.0.0.1, and the tunnel (which goes to 127.0.0.1) would then publish that program - with 8300 this app's
    own unpaired page (2026-12-22)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.4)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            return True
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if sys.platform != "win32":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("0.0.0.0", port))
        except OSError:
            return True
    return False


async def _serve(server) -> None:
    """uvicorn ends the whole process (sys.exit) when it cannot listen: a port in use closed the app, and again at every
    start because the port was saved (2026-12-22). Here it is an ordinary error."""
    try:
        await server.serve()
    except SystemExit as e:
        raise OSError("could not listen") from e


async def start(app) -> None:
    async with _RUN:
        await _start(app)


async def _start(app) -> None:
    import uvicorn
    await _stop()
    c = conf()
    if not c["enabled"]:
        return  # switched off while this start waited for its turn
    S.port = int(c["port"])
    for _ in range(6):  # an app that has just ended may still hold it for a moment
        if not (taken := await asyncio.to_thread(port_taken, S.port)):
            break
        await asyncio.sleep(0.5)
    if taken:
        S.error = "port_busy"
        return
    cfg = uvicorn.Config(RemoteApp(app), host="0.0.0.0", port=S.port, log_level="warning", ws_ping_interval=20.0,
                         ws_ping_timeout=60.0, timeout_keep_alive=30, lifespan="off", proxy_headers=False)
    S.server = uvicorn.Server(cfg)
    S.server.capture_signals = contextlib.nullcontext  # the main server owns Ctrl+C (uvicorn took it for this one)
    S.task = asyncio.create_task(_serve(S.server))
    await asyncio.sleep(0.4)
    if S.task.done():  # the port is taken, or the firewall / OS refused
        if not S.task.cancelled():
            S.task.exception()  # read, so that it is not reported as forgotten
        S.error = "port_busy"
        S.server = S.task = None
        return
    if c.get("keep_awake"):
        keep_awake(True)
    if c.get("tunnel"):
        aside.background(tunnel_start())  # its address takes 5-15 s: the page asks for it


async def stop() -> None:
    async with _RUN:
        await _stop()


async def _stop() -> None:
    S.error = ""
    await tunnel_stop()
    keep_awake(False)
    if S.server:
        S.server.should_exit = True
        try:
            await asyncio.wait_for(S.task, 5)
        except (asyncio.TimeoutError, Exception):  # noqa: BLE001
            S.task.cancel()
    S.server = S.task = None


def running() -> bool:
    return bool(S.server and S.task and not S.task.done())


def keep_awake(on: bool) -> None:
    """The system does not go to sleep while remote control is on (Windows, Linux and macOS: keepawake.py holds it
    together with the automations, so the two never release each other's hold)."""
    from . import keepawake
    keepawake.set_reason("remote", on)


# --- Cloudflare quick tunnel --------------------------------------------------------------------------------------
def cloudflared() -> str | None:
    found = shutil.which("cloudflared")
    if found:
        return found
    for p in (Path(os.environ.get("ProgramFiles(x86)", "")) / "cloudflared" / "cloudflared.exe",
              Path(os.environ.get("ProgramFiles", "")) / "cloudflared" / "cloudflared.exe",
              Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / "cloudflared.exe"):
        if p.is_file():
            return str(p)
    return None


TUNNEL_RX = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


async def tunnel_start(renew: bool = False) -> None:
    if not (running() and conf().get("tunnel")):
        return  # switched off before this start had its turn
    S.tunnel_run += 1
    run = S.tunnel_run
    await _tunnel_end()
    if run != S.tunnel_run:
        return
    S.tunnel_renewed = renew
    exe = cloudflared()
    if not exe:
        S.tunnel_error = "cloudflared_missing"
        return
    S.tunnel_error = ""
    kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
    argv = ["tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{S.port}"]
    from . import childguard
    # Tunnels an earlier run of the app left (it ended without its shutdown: window closed, closed by a newer start,
    # a crash): three of them were alive for one app on 2026-12-17. Only this exact command, only with no live parent.
    if stale := await asyncio.to_thread(childguard.orphans, Path(exe).name, argv):
        await asyncio.to_thread(childguard.end, stale)
    if run != S.tunnel_run:
        return
    proc = await asyncio.create_subprocess_exec(
        exe, *argv, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE, **kw)
    childguard.tie(proc.pid)  # ends with the app however the app ends (Windows job object)
    if run != S.tunnel_run:  # switched off while it was starting: no tunnel stays behind
        proc.kill()
        return
    S.tunnel = proc

    async def read():
        while S.tunnel is proc and proc.stderr:
            line = await proc.stderr.readline()
            if not line:
                break
            if not S.tunnel_pending and (m := TUNNEL_RX.search(line.decode("utf-8", "replace"))):
                S.tunnel_pending, S.tunnel_since = m.group(0), time.time()
                aside.background(_tunnel_verify(proc, S.tunnel_pending))
        if S.tunnel is proc:  # cloudflared ended by itself: no stale address stays on the page or in callbacks
            S.tunnel, S.tunnel_url, S.tunnel_pending, S.tunnel_error = None, "", "", "tunnel_failed"

    aside.background(read())


TUNNEL_VERIFY_SECONDS = 150  # then the address is shown, marked as not yet verified, and checking goes on
TUNNEL_CHECK_SECONDS = 20 * 60  # how long the check goes on in the background
TUNNEL_RENEW_SECONDS = 10 * 60  # still no DNS record: one new quick tunnel (a new name, so the wait starts again)


async def _tunnel_verify(proc, url: str) -> None:
    """2026-12-15: the address cloudflared prints is not reachable at once - its DNS name is published later, and a
    browser that asked too early got DNS_PROBE_FINISHED_NXDOMAIN (and Windows then caches that "no such name").
    The address is shown, put in the pairing QR and used for sign-in callbacks only once
    1) Cloudflare's own DNS-over-HTTPS knows the name, and
    2) a request reaches this app over the tunnel. It goes to the address DoH gave, with the name in TLS (SNI) and the
       Host header, so this computer's DNS cache - which may still hold the early "no such name" - plays no part.
    2026-12-16 ("it used to come up later, now it never does"): Cloudflare publishes new quick-tunnel names only
    after 4-8 minutes these days (cloudflared issue #1835). The check no longer ends at 2.5 minutes: from then on the
    address is shown as "not verified yet" and the check goes on for TUNNEL_CHECK_SECONDS, turning it into a verified
    address by itself. A name with no DNS record after TUNNEL_RENEW_SECONDS gets one new tunnel (some never resolve)."""
    import httpx
    host = url.split("//", 1)[1].strip("/")
    t0 = time.monotonic()
    ip = ""
    doh_fails = doh_turn = 0
    async with httpx.AsyncClient(timeout=8, follow_redirects=False) as c:
        while S.tunnel is proc and S.tunnel_pending == url and time.monotonic() - t0 < TUNNEL_CHECK_SECONDS:
            if not ip:
                try:
                    doh = ("https://cloudflare-dns.com/dns-query", "https://dns.google/resolve")[doh_turn % 2]
                    doh_turn += 1  # two resolvers in turn: one that is slow to see the new name does not hold it up
                    r = await c.get(doh, params={"name": host, "type": "A"}, headers={"accept": "application/dns-json"})
                    d = r.json() if r.status_code == 200 else {}
                    ip = next((a["data"] for a in d.get("Answer") or [] if a.get("type") == 1), "")                         if d.get("Status") == 0 else ""
                except (httpx.HTTPError, ValueError, KeyError):
                    doh_fails += 1
                    if doh_fails >= 3:  # DoH unreachable from here (blocked network): the system's DNS is all there is
                        ip = "-"
            if ip:
                try:
                    if ip == "-":
                        r = await c.get(f"{url}/")
                    else:
                        r = await c.get(f"https://{ip}/", headers={"host": host}, extensions={"sni_hostname": host})
                    # 502/530 (and Cloudflare's 1033 page) mean the edge has no route to this app yet
                    if r.status_code not in (502, 503, 530) and "error code: 1033" not in r.text[:400]:
                        S.tunnel_url, S.tunnel_error = url, ""
                        S.tunnel_ok_at = time.time()
                        return
                except httpx.HTTPError:
                    pass
            waited = time.monotonic() - t0
            if waited >= TUNNEL_VERIFY_SECONDS and not S.tunnel_url:
                S.tunnel_url, S.tunnel_error = url, "tunnel_unverified"  # shown; the check goes on
            if not ip and waited >= TUNNEL_RENEW_SECONDS and not S.tunnel_renewed:
                S.tunnel_renewed = True
                aside.background(tunnel_start(renew=True))
                return
            await asyncio.sleep(3 if waited < 60 else 6)


async def tunnel_stop() -> None:
    S.tunnel_run += 1
    S.tunnel_error = ""
    await _tunnel_end()


async def _tunnel_end() -> None:
    p, S.tunnel, S.tunnel_url, S.tunnel_pending = S.tunnel, None, "", ""
    if p and p.returncode is None:
        p.terminate()
        try:
            await asyncio.wait_for(p.wait(), 5)
        except asyncio.TimeoutError:
            p.kill()


async def install_cloudflared() -> tuple[bool, str]:
    winget = shutil.which("winget")
    by_hand = "Install cloudflared: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"
    if sys.platform != "win32" or not winget:
        return False, by_hand
    p = await asyncio.create_subprocess_exec(
        winget, "install", "--id", "Cloudflare.cloudflared", "--exact", "--silent", "--accept-source-agreements",
        "--accept-package-agreements", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        creationflags=0x08000000)
    try:
        out, _ = await asyncio.wait_for(p.communicate(), 600)
    except asyncio.TimeoutError:  # it waits for something nobody sees
        p.kill()
        return False, by_hand
    ok = bool(cloudflared())
    if ok:
        S.tunnel_error = ""  # it said "not installed" until the switch was turned off and on
        aside.background(tunnel_start())
    return ok, out.decode("utf-8", "replace")[-400:]


def public_url() -> str:
    """The tunnel's https address while remote control and the tunnel are on, else ''. Sign-in callbacks use it."""
    return S.tunnel_url.rstrip("/") if running() and S.tunnel_url else ""


def status() -> dict:
    c = conf()
    port = S.port or int(c["port"])
    urls = [f"http://{ip}:{port}/" for ip in lan_ips()] if running() else []
    c["tunnel"] = bool(c.get("tunnel") and c.get("enabled"))  # the tunnel only exists with remote control on
    return {**c, "running": running(), "error": S.error, "urls": urls, "tunnel_url": S.tunnel_url,
            "tunnel_checking": S.tunnel_pending if S.tunnel and not S.tunnel_url else "",
            "tunnel_since": S.tunnel_since if S.tunnel_pending else 0, "tunnel_renewed": S.tunnel_renewed,
            "tunnel_error": S.tunnel_error, "cloudflared": bool(cloudflared()), "devices": devices(),
            "code": {"code": _CODE["code"], "expires": _CODE["expires"]} if _CODE.get("code") and time.time() < _CODE.get("expires", 0) else None}


def save_conf(patch: dict) -> dict:
    allowed = {k: patch[k] for k in DEFAULTS if k in patch}
    enabled = allowed.get("enabled", conf().get("enabled"))
    if not enabled:
        # Remote control off: the tunnel and its address go too, and it starts off the next time remote control is
        # turned on (out-of-home access is a separate, deliberate choice each time).
        allowed["tunnel"] = False
    if "port" in allowed:
        allowed["port"] = max(1024, min(65535, int(allowed["port"])))
    save_settings({"remote": allowed})
    return conf()
