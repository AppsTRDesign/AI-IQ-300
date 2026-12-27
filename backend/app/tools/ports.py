"""Which ports this app uses itself, and which program holds a port (Sorun 43, 2026-12-19).

A task set its bridge server to 8300 - AI IQ 300's own port. Its test client got a 403 from the app, the model read
that as "nothing listens on 8300" and gave the user wrong instructions. The app's own ports and a busy port's owner
are measured here and named in the result that touches them."""
from __future__ import annotations

import os
import re
import sys

APP = "AI IQ 300 (this app)"
_ADDR = re.compile(r"(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\]):(\d{2,5})(?!\d)")
_REFUSED = re.compile(r"\b403\b|ECONNREFUSED|connection refused|EADDRINUSE|address already in use|actively refused|"
                      r"only one usage of each socket|handshake|unexpected server response", re.I)
_SET = re.compile(r"""(?i)port["'\w-]{0,20}\s*[:=(,]\s*["']?(\d{4,5})(?!\d)|(?:listen|WebSocketServer)\s*\(\s*\{?\s*(?:port\s*:\s*)?(\d{4,5})(?!\d)|"""
                  r"""(?:localhost|127\.0\.0\.1|0\.0\.0\.0):(\d{4,5})(?!\d)""")


def own() -> set[int]:
    """The ports this process listens on (the app, remote control), plus the port it was started with."""
    out = {int(m.group(1)) for a, b in zip(sys.argv, sys.argv[1:]) if a == "--port" and (m := re.fullmatch(r"(\d{2,5})", b))}
    if str(os.environ.get("AIIQ_PORT") or "").isdigit():
        out.add(int(os.environ["AIIQ_PORT"]))
    try:
        import psutil
        out |= {c.laddr.port for c in psutil.Process().net_connections(kind="tcp")
                if c.status == psutil.CONN_LISTEN and c.laddr}
    except Exception:  # noqa: BLE001 - not allowed to look: the configured port is still known
        pass
    return out


def owner(port: int) -> str:
    """The program listening on a local port, '' when nothing does (or it cannot be seen)."""
    if port in own():
        return APP
    try:
        import psutil
        for c in psutil.net_connections(kind="tcp"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port and c.pid:
                return f"{psutil.Process(c.pid).name()} (pid {c.pid})"
    except Exception:  # noqa: BLE001
        pass
    return ""


def loopback(port: int) -> str:
    """The address of this computer a server on `port` answers on: `php -S localhost:8000` and Vite listen on ::1 only, others
    on 127.0.0.1 only. Written for a URL ("[::1]")."""
    import socket
    for host in ("127.0.0.1", "::1"):
        try:
            with socket.create_connection((host, port), timeout=0.4):
                return "[::1]" if ":" in host else host
        except OSError:
            continue
    return "127.0.0.1"


def free(after: int) -> int:
    from .shell_tools import _port_busy
    mine = own()
    return next((p for p in range(after + 1, min(after + 60, 65535)) if p not in mine and not _port_busy(p)), after + 1)


def refusal_note(text: str, out: str) -> str:
    """A command failed to talk to a local port: who answers there."""
    if not _REFUSED.search(out or ""):
        return ""
    rows = []
    for port in dict.fromkeys(int(p) for p in _ADDR.findall((text or "") + "\n" + (out or ""))):
        who = owner(port)
        if who == APP:
            rows.append(f"port {port} belongs to {who}: a 403 from it is the app's answer, not your server's. Use a "
                        f"free port, e.g. {free(port)}")
        else:
            rows.append(f"port {port} is held by {who}" if who else f"nothing listens on port {port} right now")
    return "\n[App note: " + "; ".join(rows[:3]) + ".]" if rows else ""


def setting_note(new_text: str) -> str:
    """Text that sets a port to one the app itself uses."""
    found = {int(next(g for g in m.groups() if g)) for m in _SET.finditer(new_text or "")}
    hits = sorted(found & own()) if found else []
    return "".join(f"\n[App note: port {p} is in use by {APP}; a server cannot listen on it. If this sets your own "
                   f"server's port, use a free one, e.g. {free(p)}.]" for p in hits[:2])
