"""Frame proxy for the in-app browser: a local site (a WSL PHP site, a dev server) that sends X-Frame-Options or a CSP
frame-ancestors rule cannot be shown in the app's iframe - the page showed a sad face while the same address opened
fine in Chrome (a PHP app whose security stage set X-Frame-Options: SAMEORIGIN, live 2026-12-05).

Each local port gets its own small forwarding server on localhost (its own port, so the site's absolute links /login
keep working and its cookies stay its own). Responses are passed on unchanged except: the frame-blocking headers are
dropped and redirects to the site's own address point back to the proxy. Only localhost targets, never the app's own
ports."""
from __future__ import annotations

import html
import http.client
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .preview_server import QuietHTTPServer

_SERVERS: dict[int, ThreadingHTTPServer] = {}
_LOCK = threading.Lock()
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding",
       "upgrade"}
HOSTS: dict[int, str] = {}  # port -> the loopback address that answered: `php -S localhost:8000` listens on ::1 only
_DOWN = """<!doctype html><html lang="{lang}" dir="{dir}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>localhost:{port}</title>
<style>:root{{color-scheme:light dark}}body{{margin:0;min-height:100vh;display:grid;place-items:center;font:15px/1.55 system-ui,sans-serif;background:Canvas;color:CanvasText}}
main{{max-width:440px;padding:32px;text-align:center}}i{{display:block;width:52px;height:52px;margin:0 auto 18px;border-radius:16px;background:#3b82f61f;position:relative}}
i::after{{content:"";position:absolute;inset:16px;border-radius:50%;border:2.5px solid #3b82f655;border-top-color:#3b82f6;animation:s 1.1s linear infinite}}@keyframes s{{to{{transform:rotate(1turn)}}}}
h1{{font-size:18px;margin:0 0 8px}}p{{margin:0 0 6px;opacity:.72}}button{{margin-top:18px;border:0;border-radius:12px;padding:10px 20px;font:600 14px system-ui,sans-serif;color:#fff;background:#2563eb;cursor:pointer}}button:disabled{{opacity:.55;cursor:default}}code{{font:13px ui-monospace,monospace}}</style>
<main><i></i><h1>{title}</h1><p>{text}</p><p><code>localhost:{port}</code></p><button id="b" hidden>{button}</button></main>
<script>const b=document.getElementById("b");if(parent!==window){{b.hidden=false;b.onclick=()=>{{b.disabled=true;parent.postMessage({{aiiq:1,t:"restart"}},"*")}};addEventListener("message",e=>{{if(e.data&&e.data.cmd==="failed")b.disabled=false}})}}
setInterval(()=>fetch(location.href,{{cache:"no-store"}}).then(r=>r.headers.get("x-aiiq-down")||location.reload()).catch(()=>{{}}),2000)</script></html>"""


def _down_page(port: int) -> bytes:
    """The server is off: said in the user's language, and the page opens by itself when it answers again."""
    from .agents.checks import ui_text
    from .config import load_settings
    lang = str(load_settings().get("language") or "en")
    say = {k: html.escape(ui_text(lang, f"ai_site_down_{k}", fb)) for k, fb in (
        ("button", "Start again"), ("title", "The site is not running"), ("text", "Its server is closed. Start it again; this page opens by itself as soon as it answers."))}
    return _DOWN.format(lang=lang, dir="rtl" if lang == "ar" else "ltr", port=port, **say).encode()


LOCAL = re.compile(r"^https?://(localhost|127\.0\.0\.1|\[::1\])(?::(\d+))?(/.*)?$", re.I)


def _handler(target: int):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _forward(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else None
            # plain bodies: the bridge goes into the HTML (a gzip page came back as is, without it)
            headers = {k: v for k, v in self.headers.items()
                       if k.lower() not in HOP and k.lower() not in ("host", "accept-encoding")}
            headers["Host"] = f"localhost:{target}"
            own_port = self.server.server_address[1]
            for k in list(headers):  # the site sees its own address (CSRF checks compare them)
                if k.lower() in ("origin", "referer"):
                    headers[k] = re.sub(rf"(?:localhost|127\.0\.0\.1):{own_port}(?=/|$)", f"localhost:{target}", headers[k])
            conn = None
            try:
                first = HOSTS.get(target, "127.0.0.1")
                for host in (first, "::1" if first == "127.0.0.1" else "127.0.0.1"):
                    conn = http.client.HTTPConnection(host, target, timeout=120)
                    try:
                        conn.connect()
                        HOSTS[target] = host
                        break
                    except OSError:
                        if host != first:
                            raise
                conn.request(self.command, self.path, body=body, headers=headers)
                resp = conn.getresponse()
                data = resp.read()
            except (OSError, http.client.HTTPException):
                msg = _down_page(target)
                self.send_response(503)
                self.send_header("X-AIIQ-Down", "1")
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
                return
            finally:
                if conn:
                    conn.close()
            own = self.headers.get("Host") or f"localhost:{self.server.server_address[1]}"
            if "text/html" in (resp.getheader("Content-Type") or "").lower() and \
                    (resp.getheader("Content-Encoding") or "identity").lower() == "identity":
                from .browser_bridge import inject
                data = inject(data)  # the in-app browser's bridge (address, title, console errors, back / forward)
            self.send_response(resp.status, resp.reason)
            for k, v in resp.getheaders():
                low = k.lower()
                if low in HOP or low == "content-length" or low == "x-frame-options":
                    continue
                if low in ("content-security-policy", "content-security-policy-report-only"):
                    v = ";".join(p for p in v.split(";") if not p.strip().lower().startswith("frame-ancestors"))
                    if not v.strip():
                        continue
                if low == "set-cookie":  # a cookie for the name the site thinks it has is one for the name it is shown under
                    v = re.sub(r";\s*domain=[^;]*", "", v, flags=re.I)
                if low == "location":
                    v = re.sub(rf"^https?://(localhost|127\.0\.0\.1|\[::1\]):{target}(?=/|$)", f"http://{own}", v)
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = _forward

        def log_message(self, *args) -> None:
            pass
    return H


def frame_url(url: str, own_ports: set[int], host: str = "") -> str:
    """The address to put in the in-app browser's frame for `url`; the url itself when it is not a local site. host: the name the
    app's own page stands under. localhost inside a page of 127.0.0.1 is another site to the browser: it kept no cookie there,
    and every sign-in and every form with a session key failed in the app's browser (the user, 2026-12-25)."""
    host = host if host in ("127.0.0.1", "localhost") else "localhost"
    m = LOCAL.match(url or "")
    if not m:
        return url
    port = int(m.group(2) or 80)
    if port in own_ports:
        return url
    with _LOCK:
        srv = _SERVERS.get(port)
        if srv is None:
            srv = QuietHTTPServer(("127.0.0.1", 0), _handler(port))  # a closed frame is not an error
            srv.daemon_threads = True
            threading.Thread(target=srv.serve_forever, name=f"frame-proxy-{port}", daemon=True).start()
            _SERVERS[port] = srv
    rest = m.group(3) or "/"
    parts = urlsplit(rest)
    return f"http://{host}:{srv.server_address[1]}{parts.path or '/'}" + (f"?{parts.query}" if parts.query else "") \
        + (f"#{parts.fragment}" if parts.fragment else "")


def shutdown() -> None:
    with _LOCK:
        for srv in _SERVERS.values():
            srv.shutdown()
        _SERVERS.clear()
