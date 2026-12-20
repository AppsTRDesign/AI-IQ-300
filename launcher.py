"""AI IQ 300 launcher: starts the FastAPI backend on loopback and opens the browser.

The console shows a short banner and a readable log: time, a coloured level, and for requests the method, path,
status and a compact form. Frequent polling and static files are left out unless --verbose is given."""
import argparse
import logging
import os
import re
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

if sys.stdout is None:  # pythonw: launcher.py --keep has no console
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
TTY = sys.stdout.isatty()
if os.name == "nt":
    os.system("")  # ANSI colours in the Windows console
C = {"r": "\x1b[0m", "b": "\x1b[1m", "d": "\x1b[2m", "cy": "\x1b[36m", "gr": "\x1b[32m", "ye": "\x1b[33m", "re": "\x1b[31m",
     "mg": "\x1b[35m", "bl": "\x1b[34m"} if TTY else {k: "" for k in ("r", "b", "d", "cy", "gr", "ye", "re", "mg", "bl")}


def ui_lang() -> str:
    try:
        from installer import ui_lang as detect
        return detect()
    except Exception:  # noqa: BLE001
        return "en"


LANG = ui_lang()
TXT = {"tr": {"ready": "Hazır", "open": "Tarayıcıda aç", "data": "Veri klasörü", "stop": "Durdurmak için Ctrl+C",
              "log": "Kayıt", "quiet": "(sık yoklamalar gizli; tümü için: run.bat --verbose)",
              "bg": "AI IQ 300 arka planda bir görev üzerinde çalışıyor; sayfası açılıyor. Görev bitince yeniden başlatırsanız bu pencereye geçer.",
              "goes": "Bu pencereyi kapatırsanız arka planda çalışmaya devam eder",
              "old": "Açık olan eski AI IQ 300 kapatılıyor",
              "busy": "Port {port} başka bir program tarafından kullanılıyor. O programı kapatın ya da "
                      "başka bir port seçin: run.bat 8310"},
       "en": {"ready": "Ready", "open": "Open in the browser", "data": "Data folder", "stop": "Press Ctrl+C to stop",
              "log": "Log", "quiet": "(frequent polling hidden; everything: run.bat --verbose)",
              "bg": "AI IQ 300 is working on a task in the background; its page opens. Start again after the task to have it in this window.",
              "goes": "Closing this window leaves it running in the background",
              "old": "Closing the older AI IQ 300 that is still open",
              "busy": "Port {port} is used by another program. Close it or pick another port: run.bat 8310"}}[LANG]

# Requests that come every few seconds (health, active run, static files): hidden in the normal log
QUIET = re.compile(r'"(?:GET|HEAD) (?:/api/models/health|/api/sessions/[^/ ]+/active|/api/health|/assets/|/favicon|'
                   r'/api/context|/api/processes|/api/usage)')
ACCESS = re.compile(r'^(?P<client>\S+) - "(?P<method>[A-Z]+) (?P<path>\S+) HTTP/[\d.]+" (?P<status>\d{3})')


class Pretty(logging.Formatter):
    LEVEL = {"DEBUG": ("dbg", "d"), "INFO": ("info", "cy"), "WARNING": ("warn", "ye"), "ERROR": ("err", "re"),
             "CRITICAL": ("crit", "re")}

    def format(self, record: logging.LogRecord) -> str:
        msg = record.getMessage()
        name, col = self.LEVEL.get(record.levelname, (record.levelname.lower(), "r"))
        ts = time.strftime("%H:%M:%S", time.localtime(record.created))
        if record.name == "uvicorn.access" and (m := ACCESS.match(msg)):
            st = int(m["status"])
            sc = "gr" if st < 300 else "cy" if st < 400 else "ye" if st < 500 else "re"
            path = m["path"] if len(m["path"]) <= 70 else m["path"][:67] + "..."
            return (f"{C['d']}{ts}{C['r']}  {C[sc]}{st}{C['r']}  {C['b']}{m['method']:<6}{C['r']} {path}")
        out = f"{C['d']}{ts}{C['r']}  {C[col]}{name:<4}{C['r']}  {msg}"
        if record.exc_info:
            out += "\n" + self.formatException(record.exc_info)
        return out


class Quiet(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return not QUIET.search(record.getMessage())


def banner(url: str, verbose: bool) -> None:
    ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip() if (ROOT / "VERSION").exists() else ""
    data = os.environ.get("AIIQ_DATA") or str(ROOT / "data")
    w = 64
    print(f"\n{C['cy']}╭{'─' * w}╮{C['r']}")
    rows = [(f"  AI IQ 300  v{ver}", C["b"]), (f"  {TXT['open']}: {url}", C["gr"]), (f"  {TXT['data']}: {data}", C["d"]),
            (f"  {TXT['goes' if wants_background() else 'stop']}", C["d"])]
    for text, style in rows:
        text = text if len(text) <= w else text[: w - 1] + "…"
        print(f"{C['cy']}│{C['r']}{style}{text}{C['r']}{' ' * (w - len(text))}{C['cy']}│{C['r']}")
    print(f"{C['cy']}╰{'─' * w}╯{C['r']}")
    if not verbose:
        print(f"  {C['d']}{TXT['log']} {TXT['quiet']}{C['r']}")
    print()


def open_when_ready(url: str, port: int, host: str = "127.0.0.1", limit: float = 180.0) -> None:
    """Open the browser only when the app answers (/api/health): a fixed delay opened it before the server was up
    on a slow or first start (database migration, model info), and the browser showed "can't reach this page"."""
    import urllib.request
    probe = f"http://{'127.0.0.1' if host in ('0.0.0.0', '::', '') else host}:{port}/api/health"
    end = time.time() + limit
    while time.time() < end:
        try:
            with urllib.request.urlopen(probe, timeout=2) as r:
                if r.status == 200:
                    webbrowser.open(url)
                    return
        except Exception:  # noqa: BLE001 - not listening yet / still starting
            pass
        time.sleep(0.4)
    webbrowser.open(url)  # very slow start: open anyway, the page retries by itself


def port_busy(host: str, port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1" if host in ("0.0.0.0", "::", "") else host, port)) == 0


def control_file() -> Path:
    return Path(os.environ.get("AIIQ_DATA") or ROOT / "data") / "app_control.json"


def older_app_pid(port: int) -> int | None:
    """The PID listening on this port, only when /api/health there answers as AI IQ 300; None for any other program."""
    import json
    import subprocess
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=3) as r:
            body = json.loads(r.read().decode("utf-8"))
        if not (body.get("ok") and "install_profile" in body and "processes" in body):
            return None
        if os.name == "nt":
            out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=8).stdout
            for line in out.splitlines():
                cols = line.split()
                if len(cols) >= 5 and cols[1].endswith(f":{port}") and cols[3].upper() in ("LISTENING", "DINLEME"):
                    return int(cols[4])
            return None
        out = subprocess.run(["lsof", "-t", "-sTCP:LISTEN", f"-iTCP:{port}"], capture_output=True, text=True, timeout=8).stdout
        return int(out.split()[0]) if out.split() else None
    except Exception:  # noqa: BLE001 - no answer, not ours, or no netstat / lsof: leave the port alone
        return None


def close_old(host: str, port: int) -> bool:
    """An older AI IQ 300 on this port (from this data folder) is asked to stop, then stopped by its PID; anything
    else on the port is left alone. True when the port is free."""
    import json
    import subprocess
    import urllib.request
    if not port_busy(host, port):
        return True
    try:
        ctl = json.loads(control_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ctl = {}
    if ctl.get("port") != port or not ctl.get("pid"):
        ctl = {"pid": older_app_pid(port), "port": port}  # an AI IQ 300 from before app_control.json (v1.4.1 and older)
        if not ctl["pid"]:
            return False
    print(f"  {TXT['old']} (PID {ctl['pid']})", flush=True)
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/app/quit", data=b"{}", method="POST",
                                     headers={"X-AIIQ-Control": ctl.get("token", ""), "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=5).read()
    except Exception:  # noqa: BLE001 - an app too old for /api/app/quit or one that does not answer: its PID below
        pass
    end = time.time() + (20 if ctl.get("token") else 0)  # no token: an older app without /api/app/quit
    while time.time() < end and port_busy(host, port):
        time.sleep(0.5)
    wait_gone(ctl["pid"])  # the port is free before the app has ended: two at a time wrote the same log and database
    if port_busy(host, port):  # still there: stop that process (it is the one our control file names)
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(int(ctl["pid"])), "/T", "/F"], capture_output=True)
        else:
            try:
                os.kill(int(ctl["pid"]), 15)
            except OSError:
                pass
        end = time.time() + 10
        while time.time() < end and port_busy(host, port):
            time.sleep(0.5)
    return not port_busy(host, port)


def wait_gone(pid, limit: float = 15.0) -> None:
    try:
        import psutil
        psutil.Process(int(pid)).wait(limit)
    except Exception:  # noqa: BLE001 - gone, no psutil, or still there: close_leftovers sees to it
        pass


def close_leftovers(port: int) -> None:
    """Older AI IQ 300 processes of this folder and data folder that no longer serve their own port: an app asked to
    quit before launcher.py ended its process (v1.4.6 and older) kept polling wsl.exe and agy in the background.
    An app that still serves its port (another port, on purpose) is left alone."""
    try:
        import psutil
    except ImportError:
        return
    me = {os.getpid(), os.getppid()}
    data = str(Path(os.environ.get("AIIQ_DATA") or ROOT / "data").resolve()).lower()
    for p in psutil.process_iter(["pid", "name", "cmdline", "cwd"]):
        try:
            cmd = p.info.get("cmdline") or []
            if p.pid in me or not any(Path(c).name == "launcher.py" for c in cmd[1:3]):
                continue
            if str(Path(p.info.get("cwd") or "").resolve()).lower() != str(ROOT.resolve()).lower():
                continue
            env = p.environ()
            if str(Path(env.get("AIIQ_DATA") or ROOT / "data").resolve()).lower() != data:
                continue
            own = int(cmd[cmd.index("--port") + 1]) if "--port" in cmd else 8300
            tree = [p, *p.children(recursive=True)]  # the venv's python.exe is a shim: the app is its child
            if any(t.pid in me for t in tree):
                continue
            if any(c.laddr and c.laddr.port == own and c.status == psutil.CONN_LISTEN
                   for t in tree for c in t.net_connections()):
                continue  # still serving: a real app, not a leftover
            # Only the app's own Python processes (the shim and the app). What it started stays: the user's tunnel
            # (cloudflared), Ollama, Docker Desktop and WSL are shared services, not part of the leftover.
            print(f"  {TXT['old']} (PID {p.pid})", flush=True)
            for t in tree:
                if any(Path(c).name == "launcher.py" for c in (t.cmdline() or [])[1:3]):
                    t.kill()
        except (psutil.Error, OSError, ValueError, IndexError):
            continue


def data_dir() -> Path:
    return Path(os.environ.get("AIIQ_DATA") or ROOT / "data")


def wants_background() -> bool:
    import json
    try:
        return bool((json.loads((data_dir() / "settings.json").read_text(encoding="utf-8")).get("app") or {}).get("background"))
    except (OSError, ValueError, AttributeError):
        return False


def busy_hidden(port: int) -> bool:
    """This app already works on a task without a window: bringing it into this one would cut the task."""
    import json
    import urllib.request
    try:
        ctl = json.loads(control_file().read_text(encoding="utf-8"))
        if ctl.get("port") != port or not ctl.get("background") or ctl.get("version") != version():
            return False
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=3) as r:
            return bool(json.loads(r.read().decode("utf-8")).get("runs"))
    except Exception:  # noqa: BLE001 - nothing there, or not ours
        return False


def version() -> str:
    try:
        return (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def only_keeper(limit: float):
    """The lock of the one --keep process per data folder (the open file holds it), None when another keeps it."""
    f = (data_dir() / "app_keep.lock").open("a+b")
    end = time.time() + limit
    while True:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except OSError:
            if time.time() > end:
                f.close()
                return None
            time.sleep(0.5)


def replaced(me: str) -> bool:
    """Another start took this app's place, or the user switched the background off: nothing to start again."""
    return control().get("keep", me) != me or not wants_background()


def control() -> dict:
    import json
    try:
        return json.loads(control_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"pid": 0, "keep": ""}


def window_closed(pid: int, port: int) -> bool:
    """Waits while the app works in its window. True when that window was closed and the switch is on: the app goes on
    from here. False when it was asked to quit, a newer start took its place, or the switch went off."""
    import psutil
    try:
        app = psutil.Process(pid)
        while True:
            try:
                app.wait(2)
                break
            except psutil.TimeoutExpired:
                if not wants_background():
                    return False
    except psutil.Error:
        pass
    time.sleep(1)
    now = control()
    return now.get("pid") == pid and not now.get("ended") and wants_background() and not port_busy("127.0.0.1", port)


def keep(port: int, after: int = 0) -> None:
    """The process that stays while the app runs without a window: starts it, and again when it ends by itself.
    Exit code 0 (quit), a newer start or another program on the port ends this one too."""
    import secrets
    import subprocess
    data_dir().mkdir(parents=True, exist_ok=True)
    if not after and port_busy("127.0.0.1", port):
        return  # started with the computer, and the app is already there
    lock = only_keeper(40)
    if lock is None or (after and not window_closed(after, port)):
        return
    me = secrets.token_hex(8)
    log = data_dir() / "logs" / "app.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    exe = Path(sys.executable)
    if os.name == "nt" and exe.name.lower() == "pythonw.exe":
        exe = exe.with_name("python.exe")  # with a hidden console, so that what the app starts opens no windows
    fails, first = 0, True
    while True:
        if not first and port_busy("127.0.0.1", port):
            return
        if log.is_file() and log.stat().st_size > 5_000_000:
            os.replace(log, log.with_suffix(".old.log"))
        began = time.time()
        with log.open("a", encoding="utf-8") as out:
            p = subprocess.Popen([str(exe), "-u", str(ROOT / "launcher.py"), "--port", str(port), "--no-browser"], cwd=str(ROOT),
                                 env={**os.environ, "AIIQ_BACKGROUND": "1", "AIIQ_KEEP": me, "PYTHONIOENCODING": "utf-8"}, stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                                 creationflags=0x08000000 if os.name == "nt" else 0)
            code = p.wait()
        first = False
        if code in (0, 3) or replaced(me):
            return
        fails = 0 if time.time() - began > 600 else fails + 1
        if fails > 5:
            return  # it cannot start at all: the reason is in the log
        time.sleep(min(60, 3 * 2 ** fails))
        if replaced(me):
            return


def write_control(port: int) -> None:
    import json
    import secrets
    token = secrets.token_urlsafe(24)
    os.environ["AIIQ_CONTROL_TOKEN"] = token
    try:
        f = control_file()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"pid": os.getpid(), "port": port, "token": token, "version": version(),
                                 "background": os.environ.get("AIIQ_BACKGROUND") == "1",
                                 "keep": os.environ.get("AIIQ_KEEP", "")}), encoding="utf-8")
    except OSError:
        pass


def main() -> None:
    for s in (sys.stdout, sys.stderr):  # Windows consoles (cp1254 / cp437) cannot print every log line's symbols
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="AI IQ 300")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (loopback by default)")
    parser.add_argument("--port", type=int, default=8300)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--verbose", action="store_true", help="Log every request, also the frequent polling")
    parser.add_argument("--keep", action="store_true", help="Run without a window and start again after a crash")
    parser.add_argument("--after", type=int, default=0, help="With --keep: only when the app with this PID has lost its window")
    args = parser.parse_args()
    if args.keep:
        return keep(args.port, args.after)
    windowed = os.environ.get("AIIQ_BACKGROUND") != "1"
    if windowed and busy_hidden(args.port):
        print(f"  {C['gr']}{TXT['bg']}{C['r']}", flush=True)
        if not args.no_browser:
            webbrowser.open(f"http://127.0.0.1:{args.port}")
            time.sleep(6)  # time to read it: the window closes with this process
        return None
    if not close_old(args.host, args.port):
        print(f"{C['re']}  {TXT['busy'].format(port=args.port)}{C['r']}", flush=True)
        sys.exit(3)
    close_leftovers(args.port)
    write_control(args.port)
    if windowed and wants_background() and args.host == "127.0.0.1":
        from app import background
        background.follow()

    import uvicorn

    url = f"http://{args.host}:{args.port}"
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(url, args.port, args.host), name="aiiq-open-browser", daemon=True).start()
    banner(url, args.verbose)
    handler = {"class": "logging.StreamHandler", "formatter": "pretty", "stream": "ext://sys.stdout"}
    log_config = {
        "version": 1, "disable_existing_loggers": False,
        "formatters": {"pretty": {"()": Pretty}},
        "filters": {"quiet": {"()": Quiet}},
        "handlers": {"default": handler, "access": {**handler, **({} if args.verbose else {"filters": ["quiet"]})}},
        "loggers": {"uvicorn": {"handlers": ["default"], "level": "INFO", "propagate": False},
                    "uvicorn.error": {"handlers": ["default"], "level": "INFO", "propagate": False},
                    "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
                    "app": {"handlers": ["default"], "level": "INFO", "propagate": False}},
    }
    # WebSocket: a ping every 20 s, but 60 s to answer (a busy moment on the server or a tab the browser throttles
    # must not drop the event stream; the app also pings every 15 s and the page reconnects by itself).
    code = 0
    try:
        uvicorn.run("app.main:app", host=args.host, port=args.port, log_level="info", log_config=log_config,
                    ws_ping_interval=20.0, ws_ping_timeout=60.0, timeout_keep_alive=30,
                    timeout_graceful_shutdown=3)  # an open page must not hold the app back when it ends
    except KeyboardInterrupt:
        pass
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 1
    except BaseException:  # noqa: BLE001 - shown, then the process still ends below
        import traceback
        traceback.print_exc()
        code = 1
    # The process ends with the server. Before, threads that never end (the agent bridge, WSL keep-alive) kept an app
    # that had been asked to quit alive for a day without a port, still running wsl.exe and agy every few seconds
    # (found 2026-12-17: PID from the 14:39 install still polling at 01:53).
    for s in (sys.stdout, sys.stderr):
        try:
            s.flush()
        except (OSError, ValueError):
            pass
    os._exit(code)


if __name__ == "__main__":
    main()
