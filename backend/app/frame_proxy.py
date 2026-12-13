"""Frame proxy for the in-app browser: a local site (a WSL PHP site, a dev server) that sends X-Frame-Options or a CSP
frame-ancestors rule cannot be shown in the app's iframe - the page showed a sad face while the same address opened
fine in Chrome (a PHP app whose security stage set X-Frame-Options: SAMEORIGIN, live 2026-12-05).

Each local port gets its own small forwarding server on localhost (its own port, so the site's absolute links /login
keep working and its cookies stay its own). Responses are passed on unchanged except: the frame-blocking headers are
dropped and redirects to the site's own address point back to the proxy. Only localhost targets, never the app's own
ports."""
from __future__ import annotations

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
            for k in ("Origin", "Referer"):  # the site sees its own address (CSRF checks compare them)
                if k in headers:
                    headers[k] = headers[k].replace(f"localhost:{self.server.server_address[1]}", f"localhost:{target}")
            conn = http.client.HTTPConnection("127.0.0.1", target, timeout=120)
            try:
                conn.request(self.command, self.path, body=body, headers=headers)
                resp = conn.getresponse()
                data = resp.read()
            except OSError as e:
                msg = f"The site on localhost:{target} did not answer: {e}".encode()
                self.send_response(502)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
                return
            finally:
                conn.close()
            own = f"localhost:{self.server.server_address[1]}"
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


def frame_url(url: str, own_ports: set[int]) -> str:
    """The address to put in the in-app browser's frame for `url`; the url itself when it is not a local site."""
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
    return f"http://localhost:{srv.server_address[1]}{parts.path or '/'}" + (f"?{parts.query}" if parts.query else "") \
        + (f"#{parts.fragment}" if parts.fragment else "")


def shutdown() -> None:
    with _LOCK:
        for srv in _SERVERS.values():
            srv.shutdown()
        _SERVERS.clear()
