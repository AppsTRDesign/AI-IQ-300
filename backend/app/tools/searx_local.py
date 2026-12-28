"""A private SearXNG on this computer for web research (127.0.0.1:8888): in Docker, or as a small service inside the
WSL2 Ubuntu the PHP server already uses (no Docker, no administrator permission).

The installer (installer.py > backend/searxng_setup.py) and the app share this module: setup() installs it, ensure()
starts it again when it is down (WSL stops its distro a few seconds after the last client exits; Docker Desktop may be
closed), status() says what is there. web.py calls ensure() once when the configured local address refuses a search,
and the app's start warms it up in the background, so the first research of the day does not wait.
"""
from __future__ import annotations

import asyncio
import json
import os
import secrets
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

from ..config import DATA_DIR

PORT = int(os.environ.get("AIIQ_SEARXNG_PORT") or 8888)
URL = f"http://127.0.0.1:{PORT}"
STATE_FILE = DATA_DIR / "searxng" / "state.json"
SETTINGS_FILE = DATA_DIR / "searxng" / "settings.yml"  # read by the container (/etc/searxng) and by the WSL service
DOCKER_NAME = "aiiq-searxng"
DOCKER_IMAGE = "searxng/searxng:latest"
WSL_HOME = "/opt/aiiq-searxng"  # inside the distro: src/ (git), venv/, settings.yml, run.sh, searxng.log
REPO = "https://github.com/searxng/searxng"

# JSON output on (off by default: the app got 403), no bot limiter for one local user, its own secret, only this
# computer reaches it. Written once; the user's later edits stay.
SETTINGS = """use_default_settings: true
server:
  secret_key: "{secret}"
  limiter: false
  image_proxy: false
  port: {port}
  bind_address: "{bind}"
search:
  safe_search: 0
  formats:
    - html
    - json
engines:
  - name: bing
    disabled: false
  - name: yahoo
    disabled: false
"""
# Bing and Yahoo join the few general engines on by default (measured 2026-12-15 over WSL: bing 10 results in 0.2 s,
# yahoo 7 in 1.3 s; google answered "access denied", brave/qwant were suspended for too many requests)

# Build tools for lxml / msgspec wheels that have no prebuilt binary for the distro's Python, plus git and venv
WSL_PACKAGES = ["python3-venv", "python3-dev", "build-essential", "git", "libxslt1-dev", "zlib1g-dev", "libffi-dev",
                "libssl-dev", "curl"]


class SearxError(Exception):
    pass


def load() -> dict:
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(st: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")


def answers(timeout: float = 6.0, url: str = URL) -> bool:
    """A JSON search answers (the format the app asks for); blocking, for the installer and threads."""
    try:
        with urllib.request.urlopen(f"{url}/search?q=test&format=json", timeout=timeout) as r:
            return r.status == 200 and b"results" in r.read(400000)
    except Exception:  # noqa: BLE001 - not there (yet)
        return False


async def answers_async(timeout: float = 6.0) -> bool:
    return await asyncio.to_thread(answers, timeout)


# --- Docker -------------------------------------------------------------------------------------------------------
def docker_exe() -> str:
    found = shutil.which("docker")
    if found:
        return found
    if os.name == "nt":  # installed by this run: not on the PATH of this process yet
        p = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Docker" / "Docker" / "resources" / "bin" / "docker.exe"
        if p.is_file():
            return str(p)
    return ""


def docker_up(exe: str = "") -> bool:
    exe = exe or docker_exe()
    if not exe:
        return False
    try:
        return subprocess.run([exe, "info", "--format", "{{.ServerVersion}}"], capture_output=True, timeout=20,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def start_docker_desktop() -> bool:
    """Docker Desktop installed but closed (Windows): open it and wait up to 3 minutes for its engine."""
    app = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Docker" / "Docker" / "Docker Desktop.exe"
    if os.name != "nt" or not app.is_file():
        return False
    # through "start", whose cmd ends at once: as a child of the app, Docker ended with it when the app's process tree
    # was closed (2026-12-24)
    subprocess.run(f'start "" "{app}"', shell=True, creationflags=0x08000000, timeout=30)  # noqa: S602 - fixed command line
    for _ in range(60):
        if docker_up():
            return True
        time.sleep(3)
    return False


async def _run(argv: list[str], timeout: float = 900, on_line=None) -> tuple[int, str]:
    p = await asyncio.create_subprocess_exec(*argv, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    tail: list[str] = []

    async def pump():
        async for raw in p.stdout:  # type: ignore[union-attr]
            line = raw.decode("utf-8", "replace").rstrip()
            tail.append(line)
            del tail[:-80]
            if on_line and line:
                on_line(line)
    try:
        await asyncio.wait_for(asyncio.gather(pump(), p.wait()), timeout)
    except asyncio.TimeoutError:
        p.kill()
        return -1, "\n".join(tail) + f"\n(timed out after {int(timeout)} s)"
    return p.returncode or 0, "\n".join(tail)


def ensure_settings(backend: str) -> Path:
    """The settings file, written once for the way it runs (the container listens on 8080 inside, mapped to
    127.0.0.1:PORT; the WSL service listens on 127.0.0.1:PORT, which WSL forwards to Windows)."""
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not SETTINGS_FILE.is_file():
        port, bind = (8080, "0.0.0.0") if backend == "docker" else (PORT, "127.0.0.1")
        SETTINGS_FILE.write_text(SETTINGS.format(secret=secrets.token_hex(32), port=port, bind=bind), encoding="utf-8")
    else:
        repair_settings()
    return SETTINGS_FILE


def repair_settings() -> bool:
    """A settings file SearXNG's container wrote itself: Docker starts the container again on its own, and when the data
    folder was empty at that moment (a new install over an old container) SearXNG put its template there. JSON is off in
    it, so every search of the app was refused with 403 (2026-12-28). What the file already says stays."""
    import yaml
    conf = read_conf()
    if not conf or "json" in ((conf.get("search") or {}).get("formats") or []):
        return False
    ours = yaml.safe_load(SETTINGS.format(secret="", port=0, bind=""))
    conf["search"] = conf.get("search") or {}
    conf["server"] = {**(conf.get("server") or {}), "limiter": False}
    if not conf.get("engines"):
        conf["engines"] = ours["engines"]
    write_conf(conf)
    return True


async def _same_folder(exe: str, d: Path) -> bool:
    """The container reads this install's settings folder (not that of an older copy of the app)."""
    code, src = await _run([exe, "inspect", DOCKER_NAME, "--format",
                            '{{range .Mounts}}{{if eq .Destination "/etc/searxng"}}{{.Source}}{{end}}{{end}}'], 60)
    norm = lambda x: str(x).strip().replace("\\", "/").rstrip("/").lower()  # noqa: E731
    src, want = norm(src), norm(d.resolve())
    return code == 0 and (src == want or (want[1:2] == ":" and src.endswith(f"/{want[0]}{want[2:]}")))  # /run/desktop/mnt/host/d/...


async def _docker_setup(meter, note) -> dict:
    exe = docker_exe()
    if not exe:
        raise SearxError("Docker is not installed")
    if not docker_up(exe) and not await asyncio.to_thread(start_docker_desktop):
        raise SearxError("Docker is not running: open Docker Desktop (accept its terms the first time) and try again")
    d = ensure_settings("docker").parent
    meter(0.1, "docker")
    code, have = await _run([exe, "ps", "-a", "--filter", f"name=^{DOCKER_NAME}$", "--format", "{{.Names}}"], 60)
    if have.strip() and not await _same_folder(exe, d):
        await _run([exe, "rm", "-f", DOCKER_NAME], 120)  # only the container: its settings are files in that folder
        have = ""
    if have.strip():  # "restart", not "start": one that already runs reads its settings only when it starts
        code, out = await _run([exe, "restart", DOCKER_NAME], 120)
    else:
        meter(0.15, f"docker pull {DOCKER_IMAGE}")
        code, out = await _run([exe, "pull", DOCKER_IMAGE], 1800, on_line=lambda s: note(s[:120]))
        if code:
            raise SearxError(f"docker pull failed: {out[-400:]}")
        meter(0.8, "docker run")
        # only this computer reaches it; it starts again with Docker after a reboot
        code, out = await _run([exe, "run", "-d", "--name", DOCKER_NAME, "--restart", "unless-stopped",
                                "-p", f"127.0.0.1:{PORT}:8080", "-v", f"{d}:/etc/searxng",
                                "-e", f"SEARXNG_BASE_URL={URL}/", DOCKER_IMAGE], 300)
    if code:
        raise SearxError(f"docker failed: {out[-400:]}")
    return {"backend": "docker"}


# --- WSL2 Ubuntu --------------------------------------------------------------------------------------------------
def wsl_path(p: Path) -> str:
    """D:\\x\\y -> /mnt/d/x/y (the Windows drive as WSL mounts it)."""
    s = str(Path(p).resolve())
    return f"/mnt/{s[0].lower()}{s[2:]}".replace("\\", "/")


# SearXNG's requests look like a browser (curl-impersonate), and a browser's name lookup also asks for HTTPS records,
# which WSL's own DNS proxy never answers: almost every engine timed out ("Resolving timed out"), while the same request
# with 1.1.1.1 answered in 0.65 s (measured 2026-12-15). Only the SearXNG process gets its own resolv.conf (a private
# mount namespace); the distro and everything else keep WSL's DNS. Settings > Web and media > SearXNG changes the list.
DNS_FILE = DATA_DIR / "searxng" / "resolv.conf"
DEFAULT_DNS = ["1.1.1.1", "8.8.8.8", "9.9.9.9"]


def dns_servers() -> list[str]:
    return list(load().get("dns", DEFAULT_DNS))


def write_dns(servers: list[str]) -> None:
    import ipaddress
    clean = []
    for x in servers:
        try:
            clean.append(str(ipaddress.ip_address(str(x).strip())))
        except ValueError as e:
            raise SearxError(f"not an IP address: {x!r}") from e
    DNS_FILE.parent.mkdir(parents=True, exist_ok=True)
    # LF only: Linux reads it (a Windows CRLF made glibc's lookups fail while c-ares coped)
    DNS_FILE.write_bytes(("".join(f"nameserver {x}\n" for x in clean[:3]) + "options timeout:2 attempts:2\n").encode())
    st = load()
    st["dns"] = clean
    save(st)


def _run_script() -> str:
    # In the foreground: the wsl.exe client that runs it (held by the app) keeps the distro up, and the server ends
    # with the app. A server sent to the background was killed when its wsl.exe session closed (measured 2026-12-15).
    run = f"runuser -u searxng -- {WSL_HOME}/venv/bin/python -m searx.webapp"
    dns = wsl_path(DNS_FILE)
    return f"""#!/bin/sh
cd {WSL_HOME}/src || exit 1
export SEARXNG_SETTINGS_PATH="{wsl_path(SETTINGS_FILE)}"
if [ -s "{dns}" ]; then
  exec unshare -m sh -c 'mount --bind "{dns}" /etc/resolv.conf && exec {run}'
fi
exec {run}
"""


async def _wsl_setup(meter, note) -> dict:
    from . import wsl
    if not wsl.windows():
        raise SearxError("WSL is a Windows feature")
    distro = wsl.pick(await wsl.distros())
    if not distro:
        raise SearxError("no WSL2 Ubuntu: install the PHP/MySQL server (it brings Ubuntu) or Docker first")
    meter(0.05, f"{distro}: packages")
    code, out = await wsl.sh("dpkg-query -W -f='${Package} ${Status}\\n' " + " ".join(WSL_PACKAGES) +
                             " 2>/dev/null | grep -c 'install ok installed'", distro, timeout=120)
    if code or int((out.strip().splitlines() or ["0"])[-1] or 0) < len(WSL_PACKAGES):
        code, out = await wsl.sh("apt-get update -q && apt-get install -y -q " + " ".join(WSL_PACKAGES), distro,
                                 timeout=1800, on_line=lambda s: note(s[:120]))
        if code:
            raise SearxError(f"apt-get failed: {out[-500:]}")
    meter(0.35, "searxng source")
    code, out = await wsl.sh(
        f"id searxng >/dev/null 2>&1 || useradd -r -M -d {WSL_HOME} -s /usr/sbin/nologin searxng\n"
        f"mkdir -p {WSL_HOME}\n"
        f"if [ -d {WSL_HOME}/src/.git ]; then git -C {WSL_HOME}/src pull -q --ff-only || true; "
        f"else git clone -q --depth 1 {REPO} {WSL_HOME}/src; fi\n"
        f"[ -x {WSL_HOME}/venv/bin/python ] || python3 -m venv {WSL_HOME}/venv\n", distro, timeout=900,
        on_line=lambda s: note(s[:120]))
    if code:
        raise SearxError(f"git / venv failed: {out[-500:]}")
    meter(0.5, "python packages")
    pip = f"{WSL_HOME}/venv/bin/pip"
    code, out = await wsl.sh(
        f"cd {WSL_HOME}/src && {pip} install -q -U pip setuptools wheel pyyaml msgspec typing_extensions && "
        f"{pip} install -q --use-pep517 --no-build-isolation -e .", distro, timeout=1800,
        on_line=lambda s: note(s[:120]))
    if code:
        raise SearxError(f"pip install failed: {out[-600:]}")
    meter(0.85, "settings")
    ensure_settings("wsl")
    if not DNS_FILE.is_file():
        write_dns(dns_servers())
    code, out = await wsl.sh(
        f"cat > {WSL_HOME}/run.sh <<'SH'\n{_run_script()}SH\n"
        f"chmod 755 {WSL_HOME}/run.sh\nchown -R searxng:searxng {WSL_HOME}\n", distro, timeout=120)
    if code:
        raise SearxError(f"settings failed: {out[-400:]}")
    return {"backend": "wsl", "distro": distro}


# --- shared -------------------------------------------------------------------------------------------------------
async def pick_backend() -> str:
    """docker when its engine runs, else wsl when an Ubuntu is there (Windows), else docker (to be installed)."""
    if await asyncio.to_thread(docker_up):
        return "docker"
    if os.name == "nt":
        from . import wsl
        if wsl.pick(await wsl.distros()):
            return "wsl"
    return "docker"


async def setup(backend: str = "auto", meter=None, progress=None) -> dict:
    meter = meter or (lambda f, d: None)
    note = progress or (lambda s: None)
    if answers(3):
        st = load() or {"backend": "unknown"}
        save_url()
        return {**st, "url": URL, "ready": True}
    if backend == "auto":
        backend = await pick_backend()
    st = await (_docker_setup if backend == "docker" else _wsl_setup)(meter, note)
    st["installed"] = time.strftime("%Y-%m-%d %H:%M")
    save(st)
    meter(0.9, "starting")
    if not await ensure(wait=90):
        raise SearxError(f"{URL} does not answer" + (f" (log: {LOG_FILE})" if backend == "wsl" else
                                                      f" (docker logs {DOCKER_NAME})"))
    save_url()
    meter(1.0, "ready")
    return {**st, "url": URL, "ready": True}


def save_url() -> None:
    """Settings > Web and media gets the address (other settings untouched)."""
    from ..config import load_settings, save_settings
    if (load_settings().get("search") or {}).get("searxng_url") != URL:
        save_settings({"search": {"searxng_url": URL}})


_STARTING: asyncio.Task | None = None
_OPENED = False  # this app run saw it running or opened Docker Desktop for it


async def ensure(wait: float = 25, open_desktop: bool = False) -> bool:
    """Up again if it is ours and down: the WSL service is started (and the distro kept up), a stopped container
    started. Shared by concurrent searches; False when it is not installed here or did not come up in time."""
    global _STARTING, _OPENED
    if await answers_async(2):
        _OPENED = True
        return True
    st = load()
    if st.get("backend") not in ("wsl", "docker"):
        return False
    # Left closed at the app's start: the first search that needs it opens Docker Desktop, once. After that a closed
    # one was closed by the user and stays closed (Sorun 62).
    open_desktop, _OPENED = open_desktop or not _OPENED, True
    if _STARTING is None or _STARTING.done():
        _STARTING = asyncio.create_task(_start({**st, "open_desktop": open_desktop}))
    try:
        await asyncio.wait_for(asyncio.shield(_STARTING), 30)
    except (asyncio.TimeoutError, Exception):  # noqa: BLE001 - reported as "not answering" by the caller
        pass
    t_end = time.monotonic() + wait
    while time.monotonic() < t_end:
        if await answers_async(2):
            return True
        await asyncio.sleep(1)
    return False


LOG_FILE = DATA_DIR / "searxng" / "searxng.log"
_PROC: subprocess.Popen | None = None  # the WSL service: its wsl.exe client, owned by this process


async def _start(st: dict) -> None:
    global _PROC
    if st["backend"] == "docker":
        exe = docker_exe()
        # In a thread: `docker info` takes up to 20 s while Docker Desktop is closed or starting, and it ran on the event
        # loop - every other search, MCP call and page of the app stood still meanwhile.
        if exe and (await asyncio.to_thread(docker_up, exe)
                    or (st.get("open_desktop") and await asyncio.to_thread(start_docker_desktop))):
            fixed = await asyncio.to_thread(repair_settings)
            await _run([exe, "restart" if fixed else "start", DOCKER_NAME], 120)
        return
    from . import wsl
    distro = st.get("distro") or wsl.pick(await wsl.distros())
    exe = wsl.wsl_exe()
    if not distro or not exe or (_PROC is not None and _PROC.poll() is None):
        return
    if not DNS_FILE.is_file():
        write_dns(dns_servers())
    # the start script follows this app's version (and the data folder's place) at every start
    await wsl.sh(f"cat > {WSL_HOME}/run.sh <<'SH'\n{_run_script()}SH\nchmod 755 {WSL_HOME}/run.sh", distro, timeout=60)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    log = open(LOG_FILE, "ab")  # noqa: SIM115 - the child writes to it for its whole life
    # stdin is a pipe: when this app ends the client ends, and the server with it (nothing is left behind)
    _PROC = subprocess.Popen([exe, "-d", distro, "-u", "root", "--", "sh", f"{WSL_HOME}/run.sh"],
                             stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log.close()


def stop() -> None:
    """The WSL service this process started. Ending its wsl.exe client does not end the Linux process (measured
    2026-12-15: the server kept running), so the server is also stopped inside the distro - only SearXNG's own
    process (its module name under this app's folder), nothing else."""
    global _PROC
    st = load()
    # one left by an earlier run that was killed hard (no shutdown step) is stopped too - only when it answers, so a
    # stopped WSL distro is not booted just to be told there is nothing to stop
    if _PROC is None and not (st.get("backend") == "wsl" and answers(1)):
        return
    if st.get("backend") == "wsl" and st.get("distro"):
        from . import wsl
        exe = wsl.wsl_exe()
        if exe:
            try:
                subprocess.run([exe, "-d", st["distro"], "-u", "root", "--", "pkill", "-f",
                                f"{WSL_HOME}/venv/bin/python -m searx.webapp"], capture_output=True, timeout=20,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except (OSError, subprocess.TimeoutExpired):
                pass
    if _PROC is not None and _PROC.poll() is None:
        try:
            _PROC.stdin.close()  # type: ignore[union-attr]
            _PROC.terminate()
            _PROC.wait(10)
        except (OSError, subprocess.TimeoutExpired):
            pass
    _PROC = None


async def uninstall() -> str:
    """Removes what setup() made (module manager, FINDINGS5 E16): the Docker container, or in WSL only this app's
    folder (WSL_HOME) and its `searxng` user - the distro, its packages and other users' data stay. Then the state
    file, so the app no longer starts it. Returns a short note."""
    st = load()
    stop()
    note = "nothing installed"
    if st.get("backend") == "docker" and (exe := docker_exe()):
        code, out = await _run([exe, "rm", "-f", DOCKER_NAME], 120)
        if code and "No such container" not in out:
            raise SearxError(f"docker rm failed: {out[-300:]}")
        note = f"docker container {DOCKER_NAME} removed"
    elif st.get("backend") == "wsl" and st.get("distro"):
        from . import wsl
        code, out = await wsl.sh(f"pkill -f '{WSL_HOME}/venv/bin/python' || true\nrm -rf {WSL_HOME}\n"
                                 "id searxng >/dev/null 2>&1 && userdel searxng || true\n", st["distro"], timeout=180)
        if code:
            raise SearxError(f"WSL removal failed: {out[-300:]}")
        note = f"{st['distro']}: {WSL_HOME} removed"
    try:
        STATE_FILE.unlink()
    except OSError:
        pass
    return note


async def restart(wait: float = 60) -> bool:
    """New settings take effect: SearXNG reads its settings file only when it starts."""
    st = load()
    if st.get("backend") == "docker":
        exe = docker_exe()
        if exe:
            await _run([exe, "restart", DOCKER_NAME], 120)
    elif st.get("backend") == "wsl":
        stop()
        from . import wsl
        if distro := st.get("distro"):  # one started by an earlier app run
            await wsl.sh(f"pkill -f '{WSL_HOME}/venv/bin/python -m searx.webapp' ; true", distro, timeout=30)
        for _ in range(20):
            if not await answers_async(1):
                break
            await asyncio.sleep(0.5)
    return await ensure(wait=wait)


# --- the settings the app manages (Settings > Web and media > SearXNG) ---------------------------------------------
# key -> (section, field, type, default of SearXNG, allowed values or range)
OPTIONS = {
    "safe_search": ("search", "safe_search", int, 0, (0, 1, 2)),
    "default_lang": ("search", "default_lang", str, "auto", None),
    "autocomplete": ("search", "autocomplete", str, "", ("", "duckduckgo", "google", "brave", "qwant", "wikipedia",
                                                        "startpage", "yandex", "mwmbl", "seznam", "stract", "swisscows")),
    "request_timeout": ("outgoing", "request_timeout", float, 3.0, (1.0, 30.0)),
    "max_request_timeout": ("outgoing", "max_request_timeout", float, 10.0, (1.0, 60.0)),
    "retries": ("outgoing", "retries", int, 0, (0, 5)),
    "enable_http2": ("outgoing", "enable_http2", bool, True, None),
}


def read_conf() -> dict:
    import yaml
    try:
        data = yaml.safe_load(SETTINGS_FILE.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except (OSError, yaml.YAMLError):
        return {}


def write_conf(conf: dict) -> None:
    import yaml
    from ..config import atomic_write
    conf.setdefault("search", {})["formats"] = sorted(set((conf["search"].get("formats") or []) + ["html", "json"]))
    atomic_write(SETTINGS_FILE, yaml.safe_dump(conf, sort_keys=False, allow_unicode=True))


def options(conf: dict | None = None) -> dict:
    conf = read_conf() if conf is None else conf
    return {k: (conf.get(sec) or {}).get(field, default) for k, (sec, field, _t, default, _v) in OPTIONS.items()}


def set_options(conf: dict, values: dict) -> None:
    for k, v in (values or {}).items():
        if k not in OPTIONS:
            raise SearxError(f"unknown setting: {k}")
        sec, field, typ, _d, allowed = OPTIONS[k]
        try:
            v = typ(v) if typ is not bool else bool(v)
        except (TypeError, ValueError) as e:
            raise SearxError(f"{k}: {e}") from e
        if isinstance(allowed, tuple) and typ in (int, float) and len(allowed) == 2 and k not in ("safe_search",):
            v = min(max(v, allowed[0]), allowed[1])
        elif isinstance(allowed, tuple) and v not in allowed:
            raise SearxError(f"{k}: {v!r} is not one of {allowed}")
        if k == "default_lang" and not (v == "auto" or (2 <= len(v) <= 8 and v.replace("-", "").isalpha())):
            raise SearxError(f"default_lang: {v!r}")
        conf.setdefault(sec, {})[field] = v


def overrides(conf: dict) -> dict[str, bool]:
    """Engines the user switched on or off here: name -> enabled."""
    return {str(e["name"]): not e.get("disabled", False) for e in conf.get("engines") or []
            if isinstance(e, dict) and e.get("name")}


def set_engines(conf: dict, wanted: dict[str, bool]) -> None:
    """Only `disabled` of each named engine is written; SearXNG merges it into its default engine of that name."""
    rows = [e for e in conf.get("engines") or [] if isinstance(e, dict) and e.get("name")]
    by = {e["name"]: e for e in rows}
    for name, on in (wanted or {}).items():
        e = by.get(name)
        if e is None:
            e = by[name] = {"name": name}
            rows.append(e)
        e["disabled"] = not bool(on)
    conf["engines"] = rows


async def engines() -> list[dict]:
    """Every engine of the running SearXNG (its /config: name, categories, shortcut, on/off), the user's own changes
    applied. Empty when it does not answer."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            data = (await c.get(f"{URL}/config")).json()
    except (httpx.HTTPError, ValueError):
        return []
    mine = overrides(read_conf())
    out = []
    for e in data.get("engines") or []:
        name = str(e.get("name") or "")
        if not name:
            continue
        out.append({"name": name, "categories": list(e.get("categories") or []), "shortcut": e.get("shortcut") or "",
                    "enabled": mine.get(name, bool(e.get("enabled"))), "changed": name in mine})
    return sorted(out, key=lambda e: ((e["categories"] or ["~"])[0], e["name"]))


async def status() -> dict:
    st = load()
    running = await answers_async(3)
    return {"url": URL, "installed": bool(st.get("backend")), "backend": st.get("backend") or "",
            "distro": st.get("distro") or "", "running": running, "local": True, "options": options(),
            "dns": dns_servers() if st.get("backend") == "wsl" else [],
            "settings_file": str(SETTINGS_FILE) if SETTINGS_FILE.is_file() else "",
            "engines": await engines() if running else [], "docker": bool(docker_exe())}


async def apply(values: dict | None, wanted: dict[str, bool] | None, dns: list[str] | None = None) -> dict:
    """Saves the settings and engine switches into SearXNG's own settings file and restarts it."""
    if not SETTINGS_FILE.is_file():
        raise SearxError("SearXNG is not installed by this app")
    if dns is not None and load().get("backend") == "wsl":
        write_dns(dns or DEFAULT_DNS)
    conf = read_conf()
    set_options(conf, values or {})
    set_engines(conf, wanted or {})
    write_conf(conf)
    ok = await restart()
    from . import web
    web._CACHE.clear()  # searches from before the change
    return {**await status(), "restarted": ok}


def local_url(url: str) -> bool:
    return (url or "").rstrip("/") in (URL, f"http://localhost:{PORT}")


def wanted() -> bool:
    """Switched on in Settings, and the address in use is this computer's own one."""
    from ..config import load_settings
    cfg = load_settings().get("search") or {}
    return local_url(cfg.get("searxng_url", "")) and "searxng" not in (cfg.get("disabled") or [])


_FOLLOW: asyncio.Lock | None = None


async def _follow() -> None:
    """One after the other, and by what the switch says when its turn comes: quick on - off - on ends as it stands."""
    global _FOLLOW
    _FOLLOW = _FOLLOW or asyncio.Lock()
    async with _FOLLOW:
        if wanted():
            await warm()
        elif load().get("backend") == "docker":
            # the app's own container (by its name); Docker does not start it again until the switch is on
            if (exe := docker_exe()) and await asyncio.to_thread(docker_up, exe):
                await _run([exe, "stop", "-t", "5", DOCKER_NAME], 60)
        else:
            await asyncio.to_thread(stop)


def switched() -> None:
    """The user moved SearXNG's switch in Settings: this app's own one starts, or stops and gives its memory back (it
    went on running, in WSL until the app closed and in Docker for good)."""
    from .. import background
    loop = background.LOOP
    if loop is None or loop.is_closed() or load().get("backend") not in ("wsl", "docker"):
        return
    asyncio.run_coroutine_threadsafe(_follow(), loop)


async def warm(start: bool = False) -> None:
    """Started in the background, so the next search does not wait. At the app's start (start) only when the user wants
    programs up from the beginning: Docker Desktop and its Linux machine took 2.7 GB for a search that often never came
    (2026-12-23); the first search opens it and is answered by the other engines meanwhile."""
    from .. import mcp_client
    if start and mcp_client.lazy():
        return
    try:
        # switched off in Settings > Web and media: not started (2026-12-15 audit: it was started anyway)
        if wanted() and load().get("backend"):
            await ensure(wait=60, open_desktop=True)
    except Exception:  # noqa: BLE001 - research falls back to the other engines
        pass
