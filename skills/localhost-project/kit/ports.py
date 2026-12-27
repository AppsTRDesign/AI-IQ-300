"""Ports and readiness for local servers: a free port, who holds a port, and waiting until a server answers.
Usage: free [first port, default 8000]
    who <port>                       (the process listening there: pid and name)
    wait <url> [--timeout 90]        (polls until the page answers; prints the status and the first lines)
"""
from __future__ import annotations

import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def busy(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def who(port: int) -> str:
    try:
        import psutil
        for c in psutil.net_connections("inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN:
                try:
                    p = psutil.Process(c.pid)
                    return f"pid {c.pid} {p.name()} ({' '.join(p.cmdline()[:4])[:160]})"
                except (psutil.Error, TypeError):
                    return f"pid {c.pid}"
    except Exception:  # noqa: BLE001 - no psutil or no rights: ask the system
        cmd = ["netstat", "-ano"] if sys.platform == "win32" else ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN"]
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout
            rows = [ln.strip() for ln in out.splitlines() if f":{port} " in ln and ("LISTEN" in ln.upper())]
            return rows[0] if rows else ""
        except (OSError, subprocess.SubprocessError):
            return ""
    return ""


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("free", "who", "wait"):
        print(__doc__)
        return 2
    if argv[0] == "free":
        port = int(argv[1]) if len(argv) > 1 else 8000
        while busy(port):
            port += 1
        print(port)
        return 0
    if argv[0] == "who":
        port = int(argv[1])
        print(who(port) or ("something answers there (no process name readable)" if busy(port) else f"nothing listens on {port}"))
        return 0
    url = argv[1] if len(argv) > 1 else ""
    limit = float(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 90
    end, last = time.time() + limit, ""
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                body = r.read(600).decode("utf-8", "replace")
                print(f"{r.status} {url} after {limit - (end - time.time()):.1f} s\n{body[:400]}")
                return 0
        except urllib.error.HTTPError as e:  # it answers, with an error page: the server runs, the page fails
            print(f"{e.code} {url}: the server answers with an error\n{e.read(400).decode('utf-8', 'replace')}")
            return 1
        except (urllib.error.URLError, OSError) as e:
            last = str(getattr(e, "reason", e))
        time.sleep(1)
    print(f"no answer from {url} in {limit:.0f} s ({last}); read the server's output for the reason")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
