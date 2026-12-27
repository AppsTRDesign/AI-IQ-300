"""Local pages for a remote device: /pv/<token>/<path> on the remote server.

The in-app browser shows a working-folder page through the preview server and a local site (a dev server, a WSL PHP
site) through its own localhost address. Both are 127.0.0.1 addresses: on a phone or through the tunnel they point to
the phone itself, so the frame stayed empty (report.html opened from the Files view over the tunnel, 2026-12-13).

For a request that came through the remote server, the app hands out /pv/<token>/... instead: a path on the same
remote address that this module forwards to the local page. The token is random and handed out only to a paired
device (fs/preview and servers/wake need pairing); it names one working folder of the preview server or one local
port. Every answer carries a CSP sandbox (no allow-same-origin): the page runs in an opaque origin, so its scripts
cannot reach the app's API with the device cookie (SameSite=strict, and /api refuses unpaired calls anyway)."""
from __future__ import annotations

import asyncio
import re
import secrets
import threading
from urllib.parse import urlsplit

import httpx

PREFIX = "/pv/"
_PORTS: dict[str, int] = {}  # token -> local port
_BY_PORT: dict[int, str] = {}
_LOCK = threading.Lock()
LOCAL = re.compile(r"^https?://(localhost|127\.0\.0\.1|\[::1\])(?::(\d+))?(/.*)?$", re.I)
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding",
       "upgrade", "content-length", "content-encoding", "x-frame-options", "set-cookie", "strict-transport-security"}
SANDBOX = "sandbox allow-scripts allow-forms allow-popups allow-modals allow-downloads allow-popups-to-escape-sandbox"
_JARS: dict[str, httpx.Cookies] = {}  # page token -> its cookies: the page stands in a closed-off origin whose browser keeps none, so no sign-in held
HTML_MAX = 20 * 1024 * 1024
# root-relative links in a page (/login, /css/app.css) stay inside its own /pv/<token>/ path
_ROOT_ATTR = re.compile(rb"""(\s(?:href|src|action|poster|data-src)\s*=\s*["'])/(?!/)""", re.I)
_ROOT_CSS = re.compile(rb"""(url\(\s*["']?)/(?!/)""", re.I)


def _own_ports() -> set[int]:
    """Ports this app listens on (the app itself, the remote server, the preview server, frame proxies): never a
    gateway target - through it a phone would reach the app as a local caller, past the remote pairing and ask mode."""
    import os

    import psutil
    try:
        return {c.laddr.port for c in psutil.Process(os.getpid()).net_connections(kind="inet")
                if c.status == psutil.CONN_LISTEN}
    except (psutil.Error, OSError):
        return set()


def _port_token(port: int) -> str:
    with _LOCK:
        tok = _BY_PORT.get(port)
        if not tok:
            tok = _BY_PORT[port] = secrets.token_urlsafe(12)
            _PORTS[tok] = port
        return tok


def remote_url(url: str) -> str | None:
    """The /pv/ path a remote device uses for a local address (a preview-server file or a local site); None when the
    address is not local."""
    m = LOCAL.match(url or "")
    if not m:
        return None
    from . import preview_server
    port = int(m.group(2) or 80)
    rest = m.group(3) or "/"
    srv = preview_server._SERVER
    if srv is not None and port == srv.server_address[1]:
        return PREFIX + rest.lstrip("/")  # already /<folder token>/<file>
    if port in _own_ports():
        return None
    parts = urlsplit(rest)
    return f"{PREFIX}{_port_token(port)}{parts.path or '/'}" + (f"?{parts.query}" if parts.query else "")


def _target(token: str) -> tuple[int, str] | None:
    """(local port, path prefix on it) for a token."""
    from . import preview_server
    if token in _PORTS:
        return (None if _PORTS[token] in _own_ports() else (_PORTS[token], ""))
    if token in preview_server._ROOTS and preview_server._SERVER is not None:
        return preview_server._SERVER.server_address[1], "/" + token
    return None


async def _plain(send, status: int, text: str) -> None:
    body = text.encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"text/plain; charset=utf-8"), (b"cache-control", b"no-store"),
                            (b"content-security-policy", SANDBOX.encode())]})
    await send({"type": "http.response.body", "body": body})


async def handle(scope, receive, send) -> None:
    if scope["type"] != "http":
        return  # a page's own websocket (a dev server's live reload) is not forwarded
    token, _, rest = scope["path"][len(PREFIX):].partition("/")
    target = _target(token)
    if target is None:
        return await _plain(send, 404, "This preview address is no longer valid: open the page again in the app.")
    port, base = target
    body = b""
    while True:
        msg = await receive()
        body += msg.get("body", b"")
        if not msg.get("more_body"):
            break
    headers = {}
    for k, v in scope.get("headers") or []:
        name = k.decode("latin-1").lower()
        if name in HOP or name in ("host", "cookie", "origin", "referer", "accept-encoding", "authorization"):
            continue
        headers[name] = v.decode("latin-1")
    headers["host"] = f"localhost:{port}"
    if scope["method"] not in ("GET", "HEAD"):
        headers["origin"] = f"http://localhost:{port}"
        headers["referer"] = f"http://localhost:{port}/{rest}"
    jar = _JARS.setdefault(f"{scope.get('aiiq_device') or ''}|{token}", httpx.Cookies())
    q = scope.get("query_string") or b""
    from .tools import ports
    url = f"http://{await asyncio.to_thread(ports.loopback, port)}:{port}{base}/{rest}" + (f"?{q.decode('latin-1')}" if q else "")
    own = f"{PREFIX}{token}/"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(120, connect=10), follow_redirects=False, cookies=jar) as c:
            async with c.stream(scope["method"], url, content=body or None, headers=headers) as r:
                jar.update(c.cookies)
                out = []
                for k, v in r.headers.multi_items():
                    low = k.lower()
                    if low in HOP:
                        continue
                    if low in ("content-security-policy", "content-security-policy-report-only"):
                        v = ";".join(p for p in v.split(";") if not p.strip().lower().startswith("frame-ancestors"))
                        if not v.strip():
                            continue
                    if low == "location":
                        v = re.sub(rf"^https?://(localhost|127\.0\.0\.1|\[::1\]):{port}(?=/|$)", "", v)
                        if base and v.startswith(base + "/"):
                            v = v[len(base):]
                        if v.startswith("/") and not v.startswith("//") and not v.startswith(PREFIX):
                            v = own + v[1:]
                    out.append((low.encode("latin-1"), v.encode("latin-1")))
                out += [(b"content-security-policy", SANDBOX.encode()), (b"referrer-policy", b"no-referrer"),
                        (b"x-content-type-options", b"nosniff")]
                ctype = r.headers.get("content-type", "").lower()
                if ("text/html" in ctype or "text/css" in ctype) and int(r.headers.get("content-length") or 0) <= HTML_MAX:
                    data = b""
                    async for chunk in r.aiter_bytes():
                        data += chunk
                        if len(data) > HTML_MAX:
                            break
                    pre = own.encode()
                    data = _ROOT_CSS.sub(rb"\1" + pre, data)
                    if "text/html" in ctype:
                        from .browser_bridge import inject
                        data = inject(_ROOT_ATTR.sub(rb"\1" + pre, data))
                    out.append((b"content-length", str(len(data)).encode()))
                    await send({"type": "http.response.start", "status": r.status_code, "headers": out})
                    await send({"type": "http.response.body", "body": data})
                    return
                await send({"type": "http.response.start", "status": r.status_code, "headers": out})
                async for chunk in r.aiter_bytes():
                    await send({"type": "http.response.body", "body": chunk, "more_body": True})
                await send({"type": "http.response.body", "body": b""})
    except httpx.HTTPError as e:
        await _plain(send, 502, f"The page on this computer (localhost:{port}) did not answer: {type(e).__name__}")
