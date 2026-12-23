"""Where a chat's commands run: this computer, a Linux distribution of WSL, a machine reached over SSH (a server in the
cloud too), a GitHub Codespace, or a machine behind a dev tunnel.

The chat's folder stays an ordinary folder of this computer, so every file tool, the Files page and the editor work the
same everywhere; only the commands go to the place:
    wsl                     the same folder, seen from Linux (/mnt/d/..., or /home/... for a folder inside the distro)
    ssh, codespace, tunnel  a folder of that machine, kept equal with the chat's folder: what changed here is sent before
                            a command, what the command changed comes back after it (tar over the same SSH connection)

The place belongs to the project (all its chats) or to a chat without one, like its environment variables. Keys stay
where they are: ssh uses the user's own keys and agent; a password is only used once, to put a key there (place_setup.py)."""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import io
import json
import logging
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tarfile
import threading
import time
import uuid
from pathlib import Path

from .config import DATA_DIR, load_settings, save_settings

log = logging.getLogger("aiiq.places")
FILE = DATA_DIR / "places.json"  # owner key -> {"id", "dir"}; "facts:<id>" -> what the last look at the place said
WORK = DATA_DIR / "places"  # known_hosts, the codespaces' ssh config, what was last equal on both sides
LOCAL = {"id": "local", "kind": "local", "name": ""}
KINDS = ("wsl", "ssh", "codespace", "tunnel")
# A Windows account name may hold spaces ("Jane Doe"); nothing may start with "-", which ssh would read as an option.
USER = re.compile(r"[\w.%+](?:[\w .%+-]{0,62}[\w.%+-])?")
HOST = re.compile(rf"(?:{USER.pattern}@)?(?!-)[\w.%:\[\]+-]{{1,200}}")
# Folders that belong to one machine or can be made again there: they are never carried over.
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", ".session", ".aiiq", ".next", ".nuxt", ".gradle", ".dart_tool",
        ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".trash", ".idea"}
MAX_FILE = 25_000_000
MAX_TOTAL = 400_000_000
MAX_FILES = 20_000
_LOCK = threading.RLock()
_SYNC: dict[str, asyncio.Lock] = {}
_TUNNELS: dict[str, dict] = {}
_CS_LOCK: dict[str, asyncio.Lock] = {}


class PlaceError(RuntimeError):
    """What the user or the model reads. code: hostkey | auth | password | off | missing | folder | '' """
    def __init__(self, text: str, code: str = "", extra: dict | None = None):
        super().__init__(text)
        self.code, self.extra = code, extra or {}


# --- which place a chat has ---------------------------------------------------------------------------------------
def _load() -> dict:
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _change(fn) -> None:
    with _LOCK:
        d = _load()
        fn(d)
        FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, FILE)


def saved() -> list[dict]:
    """The machines the user added (Settings of this feature: name, host, port, key file, folder)."""
    return [p for p in load_settings().get("places") or [] if isinstance(p, dict) and p.get("id")]


def add(kind: str, name: str = "", host: str = "", port: int = 0, identity: str = "", dir: str = "", tunnel: str = "") -> dict:  # noqa: A002
    host, tunnel = (host or "").strip(), (tunnel or "").strip()
    if kind == "ssh" and re.match(r"ssh\s|.*\s-[pi]\s", host):  # "ssh -p 2222 me@server" typed as one line
        words = shlex.split(host)
        rest = [w for w in words if w != "ssh"]
        while rest:
            w = rest.pop(0)
            if w in ("-p", "-i") and rest:
                port, identity = (int(rest.pop(0)), identity) if w == "-p" and rest[0].isdigit() else (port, rest.pop(0))
            elif not w.startswith("-"):
                host = w
                break
    if kind not in ("ssh", "tunnel") or (kind == "ssh" and not HOST.fullmatch(host)) \
            or (kind == "tunnel" and (not HOST.fullmatch(tunnel) or host and not USER.fullmatch(host))):
        raise PlaceError("give the machine as user@server (or the name of a host in ~/.ssh/config)")
    if identity and not Path(identity).expanduser().is_file():
        raise PlaceError(f"no such key file: {identity}")
    row = {"id": f"{kind}:{uuid.uuid4().hex[:8]}", "kind": kind, "name": (name or tunnel or host).strip()[:60], "host": host,
           "port": int(port or 0), "identity": identity.strip(), "dir": dir.strip(), "tunnel": tunnel}
    save_settings({"places": [*saved(), row]})
    return row


def remove(pid: str) -> bool:
    rows = saved()
    left = [p for p in rows if p["id"] != pid]
    if len(left) == len(rows):
        return False
    save_settings({"places": left})
    drop(pid)
    return True


def by_id(pid: str) -> dict | None:
    kind, _, name = (pid or "").partition(":")
    if kind == "wsl" and re.fullmatch(r"[\w.-]{1,80}", name):
        return {"id": pid, "kind": "wsl", "name": name}
    if kind == "codespace" and re.fullmatch(r"[\w-]{1,120}", name):
        facts = _load().get(f"facts:{pid}") or {}
        shown = next((r["name"] for r in (_GH["value"] or {}).get("list", []) if r["id"] == pid), "")
        return {"id": pid, "kind": "codespace", "name": shown or facts.get("name") or name, "host": name,
                # never the repository itself unless the user picks it: a chat's files would mix with it
                "base": f"{facts['dir'].rsplit('/', 1)[0]}/aiiq" if facts.get("dir") else "~/aiiq"}
    if kind == "sshconfig" and HOST.fullmatch(name):
        return {"id": pid, "kind": "ssh", "name": name, "host": name}
    row = next((dict(p) for p in saved() if p["id"] == pid), None)
    if row:
        row["base"] = row.pop("dir", "") or ""  # where the chats' folders go; a chat's own choice is an exact folder
    return row


def choose(key: str, pid: str, folder: str = "") -> dict:
    """The user's choice for a project (p:<id>) or a chat (s:<id>)."""
    if not key:
        raise PlaceError("no chat yet")
    if pid in ("", "local"):
        _change(lambda d: d.pop(key, None))
        return LOCAL
    if not (p := by_id(pid)):
        raise PlaceError("this place no longer exists", "missing")
    _change(lambda d: d.__setitem__(key, {"id": pid, "dir": (folder or "").strip()[:500]}))
    return p


def of(key: str) -> dict | None:
    """The place of a project or chat; None: this computer."""
    row = _load().get(key) if key else None
    p = by_id(row["id"]) if isinstance(row, dict) and row.get("id") else None
    if p and row.get("dir"):
        p["dir"] = row["dir"]
    return p


def key_of(ctx) -> str:
    from . import environment
    if ctx.project:
        return environment.owner_key(ctx.project, None)
    sid = (ctx.owner or "").split(":")[0]
    return ctx.__dict__.get("place_key") or environment.owner_key(None, sid)


def for_ctx(ctx) -> dict | None:
    """The place of a tool call. A folder inside a distro (\\\\wsl.localhost\\Ubuntu\\...) runs in that distro by itself."""
    return of(key_of(ctx)) or _by_folder(ctx.root)


def of_chat(project: dict | None, sid: str | None, root=None) -> dict | None:
    from . import environment
    return of(environment.owner_key(project, sid)) or (_by_folder(root) if root else None)


def _unc(path) -> tuple[str, str] | None:
    m = re.match(r"^[\\/]{2}(?:wsl\.localhost|wsl\$)[\\/]([^\\/]+)(.*)$", str(path), re.I)
    return (m[1], m[2].replace("\\", "/") or "/") if m else None


def _by_folder(root) -> dict | None:
    return by_id(f"wsl:{u[0]}") if (u := _unc(root)) else None


def forget(key: str) -> None:
    _change(lambda d: d.pop(key, None))


# --- finding places -----------------------------------------------------------------------------------------------
async def _call(argv: list[str], data: bytes | None = None, timeout: float = 60, env: dict | None = None) -> tuple[int, bytes, str]:
    kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
    try:
        p = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.PIPE if data is not None else asyncio.subprocess.DEVNULL,
                                                 stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, env=env, **kw)
    except OSError as e:
        return 127, b"", str(e)
    try:
        out, err = await asyncio.wait_for(p.communicate(data), timeout)
    except asyncio.TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            p.kill()
        return -1, b"", f"no answer in {int(timeout)} s"
    except BaseException:
        with contextlib.suppress(ProcessLookupError):
            p.kill()
        raise
    return p.returncode or 0, out, err.decode("utf-8", "replace")


def config_hosts() -> list[str]:
    """The hosts of the user's own ~/.ssh/config (patterns with * are no machines)."""
    out: list[str] = []
    try:
        text = (Path.home() / ".ssh" / "config").read_text(encoding="utf-8", errors="replace")
        # the sample that VS Code writes into a new file (Host alias / HostName hostname / User user) is no machine
        for ln in re.sub(r"(?im)^Host alias\s+HostName hostname\s+User user\s*$", "", text).splitlines():
            if m := re.match(r"(?i)\s*Host\s+(.+?)\s*$", ln):
                out += [h for h in m[1].split() if not re.search(r"[*?!]", h) and HOST.fullmatch(h)]
    except OSError:
        pass
    return list(dict.fromkeys(out))[:50]


def program(name: str) -> str | None:
    """A program installed while the app runs: Windows gives a running program the PATH of its start, so the user's
    devtunnel "was not there" right after winget had installed it (2026-12-21)."""
    if (exe := shutil.which(name)) or sys.platform != "win32":
        return exe
    import winreg
    paths = [str(Path(os.environ.get("LOCALAPPDATA") or "") / "Microsoft" / "WinGet" / "Links")]
    for root, sub in ((winreg.HKEY_CURRENT_USER, "Environment"), (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        with contextlib.suppress(OSError), winreg.OpenKey(root, sub) as k:
            paths.append(os.path.expandvars(str(winreg.QueryValueEx(k, "Path")[0])))
    return shutil.which(name, path=os.pathsep.join(paths))


_GH: dict = {"at": 0.0, "value": None}


def forget_cloud() -> None:
    _GH.update(at=0.0, value=None)


def drop(pid: str) -> None:
    """Nobody works at a place that is gone."""
    _change(lambda d: [d.pop(k) for k in [k for k, v in d.items() if k == f"facts:{pid}" or isinstance(v, dict) and v.get("id") == pid]])


async def codespaces(fresh: bool = False) -> dict:
    """{state: ok | missing | signin | scope | error, list, detail}"""
    if not fresh and _GH["value"] and time.time() - _GH["at"] < 60:
        return _GH["value"]
    gh = program("gh")
    if not gh:
        val: dict = {"state": "missing", "list": []}
    else:
        code, out, err = await _call([gh, "codespace", "list", "--json", "name,displayName,repository,state,machineName", "-L", "50"], timeout=25)
        if code == 0:
            rows = json.loads(out or b"[]")
            val = {"state": "ok", "list": [{"id": f"codespace:{r['name']}", "kind": "codespace", "name": r.get("displayName") or r["name"],
                                            "detail": r.get("repository") or "", "state": r.get("state") or ""} for r in rows]}
        else:
            low = err.lower()
            val = {"state": "scope" if "scope" in low or "admin rights" in low else "signin" if "auth login" in low or "gh_token" in low else "error",
                   "list": [], "detail": err.strip()[-300:]}
    _GH.update(at=time.time(), value=val)
    return val


async def listing(key: str, fresh: bool = False, cloud: bool = True) -> dict:
    """Everything the picker shows. The current place is always on the list, also when it is off."""
    from .tools import wsl
    distros, cs = await asyncio.gather(wsl.distros(), codespaces(fresh) if cloud else asyncio.sleep(0, {"state": "", "list": []}))
    facts = _load()
    rows = [{"id": f"wsl:{d['name']}", "kind": "wsl", "name": d["name"], "state": "running" if d["state"].lower() == "running" else "stopped"}
            for d in distros if d["version"] >= 1 and not d["name"].lower().startswith(("docker-desktop", "rancher-desktop", "podman"))]
    mine = saved()
    rows += [{"id": p["id"], "kind": p["kind"], "name": p["name"], "detail": p.get("host") or p.get("tunnel") or "", "saved": True, "dir": p.get("dir") or ""} for p in mine]
    known = {p.get("host") for p in mine}
    rows += [{"id": f"sshconfig:{h}", "kind": "ssh", "name": h, "detail": "~/.ssh/config"} for h in config_hosts() if h not in known]
    rows += cs["list"]
    for r in rows:
        if f := facts.get(f"facts:{r['id']}"):
            r["os"] = f.get("os") or ""
    cur = of(key)
    if cur and not any(r["id"] == cur["id"] for r in rows):
        rows.append({"id": cur["id"], "kind": cur["kind"], "name": cur["name"], "state": "missing"})
    return {"current": {"id": cur["id"], "kind": cur["kind"], "name": cur["name"], "dir": cur.get("dir") or ""} if cur else LOCAL,
            "places": rows, "codespaces": {"state": cs["state"], "detail": cs.get("detail") or ""},
            "tunnels": bool(program("devtunnel")), "ssh": bool(ssh_exe()), "wsl": bool(wsl.wsl_exe())}


# --- reaching a machine -------------------------------------------------------------------------------------------
def ssh_exe() -> str | None:
    if sys.platform == "win32":  # Windows' own ssh talks to the Windows key agent; Git's does not
        own = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh.exe"
        if own.is_file():
            return str(own)
    return shutil.which("ssh")


async def _codespace_config(p: dict) -> tuple[Path, str]:
    """The ssh settings of a codespace. GitHub's CLI knows its alias and user, but it writes paths without quotes: with a
    space in the user's folder (C:/Users/Jane Doe) ssh refused its file, and the key it names is not always made."""
    f = WORK / f"cs-{p['host']}.conf"
    text = f.read_text(encoding="utf-8") if f.is_file() and time.time() - f.stat().st_mtime < 3600 * 6 else ""
    if not text:
        gh = program("gh")
        if not gh:
            raise PlaceError("GitHub's command line program (gh) is not installed", "missing")
        code, out, err = await _call([gh, "codespace", "ssh", "--config", "-c", p["host"]], timeout=180)
        text = out.decode("utf-8", "replace")
        if code or "Host " not in text:
            raise _cloud_error(p, err or "no ssh server in it")
        from . import place_setup
        key = (await asyncio.to_thread(place_setup.key_file)).as_posix()
        alias, user = re.search(r"(?m)^\s*Host\s+(\S+)", text)[1], re.search(r"(?m)^\s*User\s+(\S+)", text)
        way = f'"{Path(gh).as_posix()}" codespace ssh -c {p["host"]} --stdio -- -i "{key}"'.replace("%", "%%")
        # the way there is GitHub's own signed-in connection, so the machine's key is not asked about
        text = "\n".join([f"Host {alias}", f"  User {user[1] if user else 'codespace'}", f"  ProxyCommand {way}", f'  IdentityFile "{key.replace("%", "%%")}"',
                          "  IdentitiesOnly yes", "  UserKnownHostsFile /dev/null", "  StrictHostKeyChecking no", "  LogLevel ERROR", ""])
        WORK.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return f, re.search(r"(?m)^\s*Host\s+(\S+)", text)[1]


_USED = "/tmp/.aiiq-used"  # its time is the last command there


def _cloud_error(p: dict, err: str) -> PlaceError:
    said = " ".join(err.split())[-300:]
    if re.search(r"(?i)invoke SSH RPC|server preface|connecting to codespace|tunnel", said):
        return PlaceError(f"GitHub's connection service does not answer for {p['name']} (GitHub's own tool fails the same way): {said}", "cloudstuck")
    return PlaceError(f"{p['name']} cannot be reached: {said}", "off")


async def _codespace_port(p: dict, conf: Path, alias: str) -> int:
    """The way through GitHub takes 4-5 s per connection, one command needs several, and GitHub sometimes takes no new
    ones (2026-12-21). One connection carries the codespace's SSH port here while the app works there; ten minutes after
    the last command it ends by itself, so an idle codespace is not kept awake on the user's quota."""
    key = "cs:" + p["host"]
    async with _CS_LOCK.setdefault(key, asyncio.Lock()):
        row = _TUNNELS.get(key)
        if row and row["proc"].poll() is None:
            return row["port"]
        base = [ssh_exe() or "ssh", "-T", "-F", str(conf), "-o", "BatchMode=yes"]
        if not (srv := (row or {}).get("srv")):
            code, out, err = await _call([*base, alias, 'echo "$SSH_CONNECTION"'], timeout=180)
            if code:
                raise _cloud_error(p, err or f"ssh ended with {code}")
            srv = int((out.split() or [b"2222"])[-1])
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
        proc = subprocess.Popen([*base, "-o", "ExitOnForwardFailure=yes", "-L", f"127.0.0.1:{port}:127.0.0.1:{srv}", alias,
                                 f"touch {_USED}; echo ready; while [ -n \"$(find {_USED} -mmin -10 2>/dev/null)\" ]; do sleep 30; done"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **kw)
        try:
            ready = await asyncio.wait_for(asyncio.to_thread(proc.stdout.readline), 60)  # type: ignore[union-attr]
        except asyncio.TimeoutError:
            ready = b""
        if not ready:
            proc.kill()
            return 0  # each command then takes the longer way
        _TUNNELS[key] = {"proc": proc, "port": port, "srv": srv}
        return port


def hosted_here(port: int = 22, tunnel: str = "") -> bool:
    """A tunnel is hosted on this computer and no server answers at its port: `devtunnel connect` would then listen on that
    port itself, and the tunnel would lead back into itself without an end."""
    import psutil
    found = False
    for q in psutil.process_iter(["name", "cmdline"]):
        args = (q.info["cmdline"] or [])[1:]
        if (q.info["name"] or "").lower().startswith("devtunnel") and args[:1] == ["host"]:
            found = found or bool({str(port), f"--port={port}", f"-p={port}", tunnel or "-"} & set(args[1:]))  # its other tunnels are fine
    if not found:
        return False
    with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", port), 1):
        return False
    return True


async def _tunnel_port(p: dict) -> int:
    """A dev tunnel brings the other machine's SSH port to this computer; one client per tunnel stays open."""
    row = _TUNNELS.get(p["tunnel"])
    if row and row["proc"].poll() is None:
        return row["port"]
    exe = program("devtunnel")
    if not exe:
        raise PlaceError("Microsoft's devtunnel program is not installed (winget install Microsoft.devtunnel)", "missing")
    # Without a host behind it the connection hangs; hosted on this very computer it would lead back to itself.
    for n in range(5):  # a tunnel opened a moment ago is still counted as closed for some seconds
        code, out, err = await _call([exe, "show", p["tunnel"]], timeout=30)
        said = out.decode("utf-8", "replace") + err
        if code or not re.search(r"(?i)host connections\s*:\s*0\b", said):
            break
        await asyncio.sleep(2 if n < 4 else 0)
    if code:
        raise PlaceError(f"dev tunnel {p['tunnel']}: {' '.join(said.split())[-300:]}", "tunnelgone")
    if (m := re.search(r"(?i)host connections\s*:\s*(\d+)", said)) and m[1] == "0":
        raise PlaceError(f"nobody hosts the dev tunnel {p['tunnel']} now", "tunneloff")
    if await asyncio.to_thread(hosted_here, int(p.get("port") or 22), p["tunnel"]):
        raise PlaceError("a dev tunnel is hosted on this very computer", "tunnelself")
    kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
    proc = subprocess.Popen([exe, "connect", p["tunnel"]], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", **kw)
    want, seen = int(p.get("port") or 22), []

    def port() -> int:
        for ln in proc.stdout:  # type: ignore[union-attr]
            seen.append(ln.strip())
            if (m := re.search(r"Forwarding from \S*?:(\d+) to host port (\d+)", ln)) and int(m[2]) == want:
                threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()  # keep its pipe drained
                return int(m[1])
        return 0
    try:
        got = await asyncio.wait_for(asyncio.to_thread(port), 30)
    except asyncio.TimeoutError:
        got = 0
    if not got:
        proc.kill()
        raise PlaceError(f"the dev tunnel does not offer port {want}: {' '.join(seen[-3:])[:300]}", "off")
    _TUNNELS[p["tunnel"]] = {"proc": proc, "port": got}
    return got


def release() -> None:
    for t in _TUNNELS.values():
        with contextlib.suppress(OSError):
            t["proc"].kill()
    _TUNNELS.clear()


async def _ssh(p: dict, *extra: str, trust: bool = False, password: bool = False) -> list[str]:
    exe = ssh_exe()
    if not exe:
        raise PlaceError("no ssh program on this computer", "missing")
    once = ["-o", "PreferredAuthentications=password,keyboard-interactive", "-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1"]
    argv = [exe, "-T", *(once if password else ["-o", "BatchMode=yes"]), "-o", "ServerAliveInterval=20", "-o", "ServerAliveCountMax=3"]
    if sys.platform != "win32":  # Windows' ssh with a ConnectTimeout gives up at a name's first refused address (::1 of localhost)
        argv += ["-o", "ConnectTimeout=15"]
    if p["kind"] == "codespace":
        conf, alias = await _codespace_config(p)
        port = await _codespace_port(p, conf, alias)
        near = ["-o", "ProxyCommand=none", "-o", "HostName=127.0.0.1", "-p", str(port)] if port else []
        return [*argv, "-F", str(conf), *near, *extra, alias]
    WORK.mkdir(parents=True, exist_ok=True)
    # Trusted machines go into the app's own list; the user's known_hosts is read, never written.
    hosts = " ".join(f'"{Path(x).as_posix()}"' for x in (WORK / "known_hosts", Path.home() / ".ssh" / "known_hosts"))
    argv += ["-o", f"UserKnownHostsFile={hosts}", "-o", f"StrictHostKeyChecking={'accept-new' if trust else 'yes'}"]
    if p.get("identity"):
        argv += ["-i", str(Path(p["identity"]).expanduser()), "-o", "IdentitiesOnly=yes"]
    host = p.get("host") or ""
    if p["kind"] == "tunnel":
        user = host.split("@")[0] if host else ""
        return [*argv, "-o", f"HostKeyAlias=tunnel-{p['tunnel']}", "-p", str(await _tunnel_port(p)), *extra, f"{user}@127.0.0.1" if user else "127.0.0.1"]
    if p.get("port"):
        argv += ["-p", str(p["port"])]
    return [*argv, *extra, host]


async def _why(p: dict, code: int, err: str) -> PlaceError:
    """ssh's own words, as something the user can act on."""
    low = err.lower()
    if "host key verification failed" in low or "no " in low and "host key is known" in low:
        if "changed" in low:
            return PlaceError("this machine shows another key than before: somebody may be in between, or it was set up again. "
                              "Nothing was sent. Remove its old key only when you know why it changed.", "hostchanged")
        return PlaceError("this machine is new here: compare its key with the one its owner gives, then trust it", "hostkey",
                          {"keys": await _fingerprints(p)})
    if "bad permissions" in low:
        return PlaceError("ssh ignores the key file because other users of this computer can read it; in the file's properties leave "
                          "access only to your own account", "auth")
    if "permission denied" in low:
        return PlaceError("the machine refused the sign-in: no fitting SSH key. The user can type the machine's password once in "
                          "the app (it puts a key there), or pick a key file", "auth", {"host": p.get("host") or "", "id": p["id"]})
    return PlaceError(f"{p['name']} cannot be reached: {' '.join(err.split())[-300:] or f'ssh ended with {code}'}", "off")


async def _fingerprints(p: dict) -> list[str]:
    """The key the machine shows, from ssh itself: ssh-keyscan knows no jump host or ProxyCommand and, on Windows, gives
    up at a name's first refused address."""
    _, _, err = await _call([*(await _ssh(p, "-v")), "true"], timeout=45)
    return list(dict.fromkeys(f"{m[2]} ({m[1].removeprefix('ssh-').upper()})" for m in re.finditer(r"Server host key: (\S+) (SHA256:\S+)", err)))[:4]


async def sh(p: dict, script: str, data: bytes | None = None, timeout: float = 120, trust: bool = False) -> bytes:
    """Runs a bash script at the place; what it prints. PlaceError when the machine or the script fails."""
    if p["kind"] == "wsl":
        from .tools import wsl
        exe = wsl.wsl_exe()
        if not exe:
            raise PlaceError("WSL is not on this computer", "missing")
        argv = [exe, "-d", p["name"], "-e", "bash", "-c", script]
        code, out, err = await _call(argv, data, timeout, {**os.environ, "WSL_UTF8": "1"})
        if code and not out:
            raise PlaceError(f"{p['name']} (WSL): {' '.join(err.split())[-300:] or f'ended with {code}'}", "off")
        if code:
            raise PlaceError(f"{p['name']} (WSL): {' '.join(err.split())[-300:] or out[-300:].decode('utf-8', 'replace')}")
        return out
    if known_facts(p).get("system") == "windows":
        raise PlaceError(f"{p['name']} is a Windows machine: this step has no PowerShell form")
    argv = await _ssh(p, trust=trust)
    if p["kind"] == "codespace":
        script = f"touch {_USED} 2>/dev/null\n{script}"
    code, out, err = await _call([*argv, f"bash -c {shlex.quote(script)}"], data, timeout)
    if code == 255 or code == -1:
        raise await _why(p, code, err)
    if code:
        raise PlaceError(f"{p['name']}: {' '.join(err.split())[-300:] or f'ended with {code}'}")
    return out


PROBE = r"""
. /etc/os-release 2>/dev/null
echo "os=${PRETTY_NAME:-$(sw_vers -productName 2>/dev/null || uname -s) $(sw_vers -productVersion 2>/dev/null || uname -r)}"
echo "arch=$(uname -m)"; echo "user=$(id -un)"; echo "home=$HOME"; echo "host=$(uname -n)"
echo "cpu=$(nproc 2>/dev/null || sysctl -n hw.ncpu)"
echo "ram=$(awk '/MemTotal/{printf "%d",$2/1048576+0.5}' /proc/meminfo 2>/dev/null || expr $(sysctl -n hw.memsize) / 1073741824)"
echo "sudo=$(sudo -n true 2>/dev/null && echo yes || echo no)"
echo "ws=$(ls -d /workspaces/*/ 2>/dev/null | grep -v '/\.' | head -1)"
[ -s "$HOME/.nvm/nvm.sh" ] && ! command -v node >/dev/null && . "$HOME/.nvm/nvm.sh" >/dev/null 2>&1
v(){ case "$(command -v "$1" 2>/dev/null)" in ""|/mnt/?/*) return;; esac; echo "t:$1=$("$@" 2>&1 | grep -oE '[0-9]+(\.[0-9]+)+' | head -1)"; }
v python3 --version; v node --version; v npm --version; v php --version; v composer --version; v git --version; v docker --version
v java -version; v go version; v cargo --version; v gcc --version; v make --version; v psql --version; v mysql --version; v sqlite3 --version
v ffmpeg -version; v uv --version; v dotnet --version; v ruby --version; true
"""


async def look(p: dict, trust: bool = False) -> dict:
    """Starts the place if needed and asks what it is. Kept, so a prompt can name its system without a connection."""
    limit = 240 if p["kind"] == "codespace" else 90
    win = False
    if p["kind"] in ("ssh", "tunnel"):  # a Windows machine may have WSL's bash too: ask which shell answers first
        from . import place_windows
        code, said, err = await _call([*(await _ssh(p, trust=trust)), place_windows.WHO], timeout=limit)
        if code in (255, -1):
            raise await _why(p, code, err)
        win = place_windows.said_windows(said.decode("utf-8", "replace"))
    if win:
        out = await place_windows.look(p, trust, limit)
    else:
        out = (await sh(p, PROBE, timeout=limit, trust=trust)).decode("utf-8", "replace")
    kv = dict(ln.split("=", 1) for ln in out.splitlines() if "=" in ln)
    facts = {k: kv.get(k, "").strip() for k in ("os", "arch", "user", "home", "host", "cpu", "ram", "sudo")}
    facts["tools"] = {k[2:]: v for k, v in kv.items() if k.startswith("t:")}
    facts["name"], facts["at"] = p["name"], time.time()
    if win:
        facts["system"] = "windows"
    if p["kind"] == "codespace" and kv.get("ws"):
        facts["dir"] = kv["ws"].strip().rstrip("/")
    if not facts["os"]:
        raise PlaceError(f"{p['name']} answered, but not like a Linux, macOS or Windows machine", "off")
    _change(lambda d: d.__setitem__(f"facts:{p['id']}", facts))
    return facts


async def facts_of(p: dict) -> dict:
    f = _load().get(f"facts:{p['id']}")
    return f if f and time.time() - f.get("at", 0) < 86400 * 7 else await look(p)


def known_facts(p: dict) -> dict:
    return _load().get(f"facts:{p['id']}") or {}


async def folders(p: dict, path: str = "") -> dict:
    """What is in a folder of a machine, for the picker."""
    want = path.strip() or "~"
    if known_facts(p).get("system") == "windows":
        from . import place_windows
        return await place_windows.folders(p, want)
    q = '"$HOME"' if want == "~" else '"$HOME"/' + shlex.quote(want[2:]) if want.startswith("~/") else shlex.quote(want)
    out = (await sh(p, f"cd {q} && pwd && for t in d f; do find -L . -maxdepth 1 -mindepth 1 -type $t ! -name '.*' 2>/dev/null | sort | head -300 | sed \"s/^/$t/\"; done",
                    timeout=60)).decode("utf-8", "replace").splitlines()
    here = out[0] if out else want
    return {"path": here, "parent": None if here == "/" else here.rsplit("/", 1)[0] or "/", "dirs": [x[3:] for x in out[1:] if x[0] == "d"],
            "files": [x[3:] for x in out[1:] if x[0] == "f"]}


async def new_folder(p: dict, path: str, name: str) -> dict:
    """Makes a folder there and returns what is in it (nothing yet)."""
    name = name.strip()
    if not name or name in (".", "..") or len(name.encode()) > 200 or re.search(r"[/\x00-\x1f]", name):
        raise PlaceError("this folder name cannot be used", "foldername")
    full = f"{path.rstrip('/')}/{name}"
    if known_facts(p).get("system") == "windows":
        from . import place_windows
        if place_windows.bad_name(name):
            raise PlaceError("this folder name cannot be used on Windows", "foldername")
        said = await place_windows.new_folder(p, full)
    else:
        said = (await sh(p, f"[ -e {_q(full)} ] && echo there || mkdir {_q(full)}", timeout=60)).decode("utf-8", "replace").strip()
    if said == "there":
        raise PlaceError(f"{full} is there already", "folderthere")
    return await folders(p, full)


# --- the folder at the place --------------------------------------------------------------------------------------
def remote_dir(p: dict, root) -> str:
    """The chat's folder as the place sees it. For SSH a ~ stays: the shell there puts the home folder in."""
    if p["kind"] == "wsl":
        from .tools import wsl
        u = _unc(root)
        return u[1] if u and u[0].lower() == p["name"].lower() else wsl.to_linux(root)
    if p.get("dir"):
        return p["dir"].rstrip("/") or "/"
    tag = hashlib.sha256(str(Path(root).resolve()).lower().encode()).hexdigest()[:4]  # two folders named "app" stay two
    return f"{(p.get('base') or '~/aiiq').rstrip('/')}/{Path(root).name}-{tag}"


def to_here(p: dict, root, text: str) -> str:
    """Paths of the place in a command's output or a tool's argument, as paths of the chat's folder here."""
    there = remote_dir(p, root)
    home = known_facts(p).get("home") or ""
    full = there.replace("~", home, 1) if there.startswith("~") and home else there
    win = known_facts(p).get("system") == "windows"
    for a in {there, full, *((full.replace("/", "\\"),) if win else ())}:
        if len(a) > 3:
            text = re.sub(re.escape(a) + r"(?=[/\\:\s'\")\],]|$)", lambda _m: str(root).replace("\\", "/"), text, flags=re.I if win else 0)
    return text


def _q(path: str) -> str:
    """A path for bash; a leading ~ still means the home folder."""
    return '"$HOME"' + (("/" + shlex.quote(path[2:])) if path[2:] else "") if path == "~" or path.startswith("~/") else shlex.quote(path)


def _state_file(p: dict, root) -> Path:
    return WORK / "sync" / (hashlib.sha256(f"{p['id']}|{remote_dir(p, root)}|{root}".encode()).hexdigest()[:20] + ".json")


def _here(root: Path) -> dict[str, list]:
    """rel path -> [mtime, size] of the files here that can be carried over."""
    out: dict[str, list] = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP and not os.path.islink(os.path.join(d, x))]
        for f in files:
            full = os.path.join(d, f)
            with contextlib.suppress(OSError):
                st = os.stat(full)
                if st.st_size <= MAX_FILE and not os.path.islink(full):
                    out[os.path.relpath(full, root).replace("\\", "/")] = [int(st.st_mtime), st.st_size]
        if len(out) > MAX_FILES:
            raise PlaceError(f"this folder has more than {MAX_FILES} files; work in a smaller one", "folder")
    return out


_PRUNE = " -o ".join(f"-name {shlex.quote(n)}" for n in sorted(SKIP))
_LIST = (f"find . \\( -type d \\( {_PRUNE} \\) -prune \\) -o -type f -size -{MAX_FILE // 1024}k "
         "-printf '%T@\\t%s\\t%m\\t%P\\0' 2>/dev/null || "
         f"find . \\( -type d \\( {_PRUNE} \\) -prune \\) -o -type f -size -{MAX_FILE // 1024}k -exec stat -f '%m%t%z%t%Lp%t%N' {{}} + | tr '\\n' '\\0'")


async def _there(p: dict, folder: str) -> dict[str, list]:
    """rel path -> [mtime, size, mode] at the place."""
    if known_facts(p).get("system") == "windows":
        from . import place_windows
        out = (await place_windows.there(p, folder)).decode("utf-8", "replace")
    else:
        out = (await sh(p, f"mkdir -p {_q(folder)} && cd {_q(folder)} && {{ {_LIST}; }}", timeout=120)).decode("utf-8", "replace")
    rows: dict[str, list] = {}
    for item in out.split("\0"):
        part = item.split("\t", 3)
        if len(part) == 4:
            rel = part[3].removeprefix("./")
            if ok_name(rel):
                rows[rel] = [int(float(part[0])), int(part[1]), part[2]]
    if len(rows) > MAX_FILES or sum(r[1] for r in rows.values()) > MAX_TOTAL:
        raise PlaceError(f"{folder} on {p['name']} is too big to work in ({len(rows)} files); choose the folder of one project", "folder")
    return rows


def ok_name(rel: str) -> bool:
    """A name of the other machine becomes a path here only when it stays inside the folder and Windows can hold it."""
    parts = rel.split("/")
    return bool(rel) and not rel.startswith("/") and ".." not in parts and "" not in parts and (
        sys.platform != "win32" or not re.search(r'[\\:*?"<>|\x00-\x1f]|[ .](?:/|$)', rel))


def _inside(root: Path, rel: str) -> Path:
    f = root / rel
    if not f.resolve().is_relative_to(root.resolve()):
        raise PlaceError(f"a name outside the folder came from the machine: {rel[:100]}")
    return f


def _keep_copy(root: Path, rel: str, state: Path) -> None:
    """The version that gives way stays in data/places/sync/<id>-old, so nothing is lost by carrying files over."""
    with contextlib.suppress(OSError):
        dst = state.with_suffix("") / "old" / time.strftime("%Y%m%d-%H%M%S") / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, dst)


async def _fetch(p: dict, root: Path, folder: str, rels: list[str], state: Path, there: dict) -> None:
    for i in range(0, len(rels), 2000):
        names = b"".join(b"./" + r.encode() + b"\0" for r in rels[i:i + 2000])
        if known_facts(p).get("system") == "windows":
            from . import place_windows
            got = await place_windows.fetch(p, folder, names)
        else:
            blob = await sh(p, f"cd {_q(folder)} && tar --null -czf - -T -", names, timeout=600)
            with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as t:
                got = [(m.name, t.extractfile(m).read()) for m in t if m.isfile()]  # type: ignore[union-attr]

        def unpack(got=got) -> None:
            for name, data in got:
                rel = name.removeprefix("./")
                if not ok_name(rel) or rel not in there:
                    continue
                dst = _inside(root, rel)
                if dst.is_file():
                    _keep_copy(root, rel, state)
                dst.parent.mkdir(parents=True, exist_ok=True)
                tmp = dst.with_name(dst.name + ".aiiq-part")
                tmp.write_bytes(data)
                os.replace(tmp, dst)
                os.utime(dst, (there[rel][0], there[rel][0]))
        await asyncio.to_thread(unpack)


def _pack(root: Path, rels: list[str], modes: dict, run: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=3) as t:
        for rel in rels:
            with contextlib.suppress(OSError):
                data = (root / rel).read_bytes()
                info = tarfile.TarInfo(f"files/{rel}")
                info.size, info.mtime = len(data), int((root / rel).stat().st_mtime)
                info.mode = int(modes[rel], 8) if modes.get(rel) else 0o755 if data[:2] == b"#!" else 0o644
                t.addfile(info, io.BytesIO(data))
        for name, text in run.items():
            data = text.encode("utf-8")
            info = tarfile.TarInfo(f"run/{name}")
            info.size, info.mode, info.mtime = len(data), 0o600, int(time.time())
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _state(f: Path) -> dict | None:
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write_state(f: Path, here: dict, there: dict) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"here": here, "there": there}), encoding="utf-8")
    os.replace(tmp, f)


def _same(a: list | None, b: list | None) -> bool:
    return bool(a and b) and a[1] == b[1] and abs(a[0] - b[0]) <= 1


async def equal(p: dict, root: Path, run: dict[str, str] | None = None) -> dict:
    """Makes the two folders equal: what changed since they last were goes to the other side. Changed on both sides: the
    newer one stays, the other is kept in the old folder. run: files for this one command, outside the project's folder."""
    f, folder = _state_file(p, root), remote_dir(p, root)
    lock = _SYNC.setdefault(str(f), asyncio.Lock())
    async with lock:
        last = await asyncio.to_thread(_state, f)
        there = await _there(p, folder)
        here = await asyncio.to_thread(_here, root)
        was_h, was_t = (last or {}).get("here") or {}, (last or {}).get("there") or {}
        if not Path(root).is_dir():
            raise PlaceError(f"the chat's folder is gone: {root}", "folder")
        if not here or not there:  # one side is empty (a new machine, a folder set up again): filled, never emptied too
            was_h, was_t = {}, {}
        send, get, gone_here, gone_there = [], [], [], []
        for rel in sorted(here.keys() | there.keys()):
            h, t = here.get(rel), there.get(rel)
            new_h, new_t = not _same(h, was_h.get(rel)), not _same(t, was_t.get(rel))
            if h and t:
                if _same(h, t) or not (new_h or new_t):
                    continue
                (send if new_h and (not new_t or h[0] >= t[0]) else get).append(rel)
            elif h:  # not there: new here, or deleted there since
                (gone_here if rel in was_t and not new_h else send).append(rel)
            else:
                (gone_there if rel in was_h and not new_t else get).append(rel)
        if sum(here[r][1] for r in send) > MAX_TOTAL:
            raise PlaceError("the changed files are too big to send", "folder")
        if get:
            await _fetch(p, root, folder, sorted(get), f, there)
        for rel in gone_here:
            _keep_copy(root, rel, f)
            with contextlib.suppress(OSError):
                (root / rel).unlink()
        win = known_facts(p).get("system") == "windows"
        if (send or run) and win:
            from . import place_windows
            await place_windows.put(p, folder, await asyncio.to_thread(place_windows.pack, root, sorted(send), run or {}))
        elif send or run:
            blob = await asyncio.to_thread(_pack, root, sorted(send), {r: v[2] for r, v in there.items()}, run or {})
            await sh(p, "umask 077; set -e; T=$(mktemp -d); trap 'rm -rf \"$T\"' EXIT; tar -xzf - -C \"$T\"; umask 022; "
                     f"mkdir -p {_q(folder)} \"$HOME/.cache/aiiq\"; chmod 700 \"$HOME/.cache/aiiq\"; "
                     "find \"$HOME/.cache/aiiq\" -maxdepth 1 -type f -mtime +1 -delete; "
                     f"if [ -d \"$T/files\" ]; then cp -Rp \"$T/files/.\" {_q(folder)}/; fi; "
                     "if [ -d \"$T/run\" ]; then cp -Rp \"$T/run/.\" \"$HOME/.cache/aiiq/\"; fi", blob, timeout=900)
        if gone_there:
            names = b"".join(b"./" + r.encode() + b"\0" for r in gone_there)
            if win:
                from . import place_windows
                await place_windows.delete(p, folder, names)
            else:
                await sh(p, f"cd {_q(folder)} && xargs -0 rm -f --", names)
        if send or get or gone_here or gone_there or last is None:
            here = await asyncio.to_thread(_here, root)
            there = await _there(p, folder) if send else {r: v for r, v in there.items() if r not in gone_there}
            await asyncio.to_thread(_write_state, f, here, there)
    return {"sent": sorted(send), "got": sorted(get), "deleted": sorted(gone_here + gone_there)}


# --- a command ----------------------------------------------------------------------------------------------------
INTERP = {"python": ("python3", "py"), "node": ("node", "mjs"), "php": ("php", "php")}
ENTER = ('[ -s "$HOME/.nvm/nvm.sh" ] && ! command -v node >/dev/null && . "$HOME/.nvm/nvm.sh" >/dev/null 2>&1\n'
         "export PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 DEBIAN_FRONTEND=noninteractive\n"
         'export AIIQ_TASK_TEMP="${TMPDIR:-/tmp}/aiiq-$(id -u)"; mkdir -p "$AIIQ_TASK_TEMP"\n'
         'command -v python >/dev/null || { python(){ python3 "$@"; }; export -f python; }\n')
VENV = '[ -z "$VIRTUAL_ENV" ] && [ -f .venv/bin/activate ] && . .venv/bin/activate\n'
PY_FILE = re.compile(r"(?:(?:python3?|py)\s+)?([\w./-]+\.py)((?:[ \t]+[^\n]*)?)")
PORT = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\]|\d+\.\d+\.\d+\.\d+):(\d{2,5})")
PS_ONLY = re.compile(r"(?i)(?:^|[;|&(]\s*)(?:Get|Set|New|Remove|Start|Stop|Test|Invoke|Write|Select|Where|ForEach|Copy|Move|Out|Import|Export|ConvertTo|ConvertFrom)-[A-Z]\w+|\$env:")


async def command(ctx, p: dict, shell: str, text: str, cwd: Path, env: dict[str, str]) -> dict:
    """What starts the command at its place: {argv, env, kill, after}. kill ends it there too; after brings back what it changed."""
    root = Path(ctx.root)
    try:
        rel = Path(cwd).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel = "" if p["kind"] != "wsl" else None
        if rel is not None and Path(cwd) != root:
            raise PlaceError(f"cwd must be inside the chat's folder: only that folder is on {p['name']}") from None
    if p["kind"] in ("ssh", "tunnel"):
        await facts_of(p)
    if known_facts(p).get("system") == "windows":
        from . import place_windows
        made = await place_windows.command(ctx, p, shell, text, root, rel, env)
        ways_: list = []

        async def after_() -> None:
            for w in ways_:
                with contextlib.suppress(OSError):
                    w.kill()
            await equal(p, root)
        return {**made, "env": dict(os.environ), "after": after_, "ways": ways_, "place": p, "root": root}
    if shell in ("powershell", "powershell5", "pwsh", "cmd", "") and PS_ONLY.search(text):
        raise PlaceError(f"commands run on {p['name']} ({known_facts(p).get('os') or 'Linux'}) in bash; write this one for bash")
    folder = remote_dir(p, cwd if rel is None else root)
    where = _q(folder if rel in (None, "", ".") else f"{folder.rstrip('/')}/{rel}")
    rid = uuid.uuid4().hex[:10]
    base = "$HOME/.cache/aiiq"
    text = text.replace("\r\n", "\n")
    files: dict[str, str] = {}
    if shell == "python" and "\n" not in text.strip():  # a command line sent with shell=python, as on this computer
        if m := PY_FILE.fullmatch(text.strip()):
            shell, text = "bash", f"python3 {m[1]}{m[2]}"
        elif re.match(r"\s*(?:python3?|py|pip3?)\s+\S", text):
            shell = "bash"
        elif re.match(r"\s*-{1,2}[A-Za-z]", text):
            shell, text = "bash", "python3 " + text.strip()
    if shell in INTERP:
        prog, ext = INTERP[shell]
        files[f"{rid}.{ext}"] = text + "\n"
        line = f'{prog} "{base}/{rid}.{ext}"'
        if shell == "node":  # imports are looked up from the script's own folder
            line = f'NODE_PATH="$PWD/node_modules" {line}'
        if shell == "python":
            line = f'PYTHONPATH="$PWD${{PYTHONPATH:+:$PYTHONPATH}}" {line}'
    else:
        line = text
    exports = "".join(f"export {k}={shlex.quote(v)}\n" for k, v in env.items())
    # The script (it may hold the project's variables) is removed as soon as bash has opened it.
    files[f"{rid}.sh"] = (f'rm -f "{base}/{rid}.sh"; ps -o pgid= -p $$ | tr -d " " > "{base}/{rid}.pid"\n'
                          f'trap \'rm -f "{base}/{rid}".*\' EXIT\n{ENTER}{exports}'
                          f"cd {where} || exit 97\n{VENV}{line}\n")
    if p["kind"] == "wsl":
        from .tools import wsl
        await _put_wsl(p, files)
        wsl.keep_alive(p["name"])
        argv = [wsl.wsl_exe(), "-d", p["name"], "-e", "setsid", "-w", "bash", "-lc", f'exec bash "{base}/{rid}.sh"']
    else:
        await equal(p, root, files)
        argv = [*(await _ssh(p)), f"bash -lc {shlex.quote(f'exec bash {base}/{rid}.sh')}"]
    ways: list = []  # what brings its ports here

    async def after() -> None:
        for w in ways:
            with contextlib.suppress(OSError):
                w.kill()
        if p["kind"] != "wsl":
            await equal(p, root)

    async def kill() -> None:  # its own process group: the command and everything it started
        with contextlib.suppress(PlaceError):
            await sh(p, f'g=$(cat "{base}/{rid}.pid" 2>/dev/null); rm -f "{base}/{rid}".*; [ "${{g:-0}}" -gt 1 ] || exit 0; '
                        'kill -TERM -- "-$g" 2>/dev/null; for i in 1 2 3 4 5 6; do kill -0 -- "-$g" 2>/dev/null || exit 0; '
                        'sleep 0.3; done; kill -KILL -- "-$g" 2>/dev/null; true', timeout=20)
    return {"argv": argv, "env": {**os.environ, "WSL_UTF8": "1"}, "kill": kill, "after": after, "ways": ways, "place": p, "root": root}


async def _put_wsl(p: dict, files: dict[str, str]) -> None:
    await sh(p, 'umask 077; mkdir -p "$HOME/.cache/aiiq" && tar -xzf - -C "$HOME/.cache/aiiq" --strip-components=1',
             _pack(Path("."), [], {}, files), timeout=90)


def printed_port(info) -> int | None:
    """The port of the address a server printed (npm run dev names none in its command)."""
    return next((int(m[1]) for ln in reversed(list(info.tail)) if (m := PORT.search(re.sub(r"\x1b\[[\d;]*m", "", ln)))), None)


async def reach(info, port: int, limit: float = 30) -> None:
    """A server at a machine reached over SSH: once it listens there, its port is open on this computer too, so the
    browser and the user open localhost. WSL does that by itself."""
    there = info.__dict__.get("there") or {}
    p = there.get("place")
    if not p or p["kind"] == "wsl" or port in there.setdefault("ports", set()):
        return
    with contextlib.suppress(PlaceError):
        if known_facts(p).get("system") == "windows":
            from . import place_windows
            if not await place_windows.listens(p, port, limit):
                return
        else:
            got = await sh(p, f"for i in $(seq {int(limit * 2)}); do (exec 3<>/dev/tcp/127.0.0.1/{port}) 2>/dev/null && {{ echo up; exit; }}; "
                              "sleep 0.5; done; echo no", timeout=limit + 30)
            if got.strip() != b"up":
                return
        argv = await _ssh(p, "-N", "-o", "ExitOnForwardFailure=yes", "-L", f"127.0.0.1:{port}:127.0.0.1:{port}")
        kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
        there["ways"].append(subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw))
        there["ports"].add(port)


async def follow(info) -> None:
    """While a server or watcher runs at a machine reached over SSH, the files changed here reach it at once (a dev
    server reloads), and what it writes comes back now and then."""
    there = info.__dict__.get("there") or {}
    p, root = there.get("place"), there.get("root")
    if not p or p["kind"] == "wsl":
        return
    seen, turns = None, 0
    while not info.done.is_set():
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(asyncio.shield(info.done.wait()), 2)
            return
        turns += 1
        try:
            now = await asyncio.to_thread(_here, root)
            if now != seen or turns % 15 == 0:
                await equal(p, root)
                now = await asyncio.to_thread(_here, root)
            seen = now
        except (PlaceError, OSError) as e:
            log.warning("following %s: %s", p["name"], e)


# --- what the models are told -------------------------------------------------------------------------------------
KIND_TEXT = {"wsl": "a Linux system on the user's Windows computer (WSL)", "ssh": "a machine reached over SSH", "codespace": "a GitHub Codespace (cloud)",
             "tunnel": "a machine reached through a dev tunnel"}


def section(p: dict, root) -> str:
    """The part of a prompt that says where the commands run; the same for every model, member and program."""
    f = known_facts(p)
    tools = ", ".join(f"{k} {v}".strip() for k, v in (f.get("tools") or {}).items())
    synced = p["kind"] != "wsl"
    w = {}
    if f.get("system") == "windows":
        from . import place_windows
        w = place_windows.section_bits(f)
    return (f"# Where the work runs\nThe user chose {p['name']}: {KIND_TEXT[p['kind']]}. Every command (run, start, shell=python/node/php) runs THERE, "
            f"in {w.get('shell', 'bash')}"
            + (f", on {f['os']} ({f.get('arch')}), user {f.get('user')}, {f.get('cpu')} CPUs, {f.get('ram')} GB RAM" if f.get("os") else "")
            + f". Its folder {remote_dir(p, root)} is this chat's working directory: read_file, write_file, edit_file, search_code and list_dir work on the "
            "same files with relative paths" + (" (changed files are carried over before and after each command; .git, node_modules and virtual "
                                                  "environments stay on their own side)" if synced else "")
            + w.get("write", ". Write commands for that system: no PowerShell, no cmd, no Windows paths")
            + (f". Installed there: {tools or 'no common language or tool'}; anything else is missing: " + (w.get("install") or (
                "install it there first" if f.get("user") == "root" or f.get("sudo") == "yes" else
                "there is no sudo without a password, so install into the home folder, or tell the user the exact command to run there")) if f.get("os") else "")
            + w.get("venv", ". Python packages go into a .venv in the folder (python3 -m venv .venv; every command uses it by itself)")
            + ". A server started there opens at http://localhost:PORT in the app's browser. system_info, hardware_info and "
            "software_info describe this place when called without a machine; the document / media tools run on the user's own computer. "
            "The place can change during a chat: an answer given earlier about 'this machine' may be about another one, so read it again here.")


def moved_note(session_id: str, before_id: int | None, p: dict | None) -> str:
    """Said with the first message after the place changed. The answers above it are about the other machine, and models
    copied them as if nothing had changed (2026-12-22: "which system is this?" got the Windows answer inside WSL, with
    no tool call, even with the prompt section saying so)."""
    from . import db
    rows = db.query("SELECT json_extract(meta,'$.place') p FROM messages WHERE session_id=? AND role='assistant' AND id<? "
                    "AND json_extract(meta,'$.place') IS NOT NULL ORDER BY id DESC LIMIT 1", (session_id, before_id or 1 << 60))
    now = (p or {}).get("id") or "local"
    if not rows or rows[0]["p"] == now:
        return ""
    was = None if rows[0]["p"] == "local" else by_id(rows[0]["p"])
    return (f"[App note] Since your last answer the user moved this chat's work from {line(was)} to {line(p)}. What the answers above "
            "say about 'this machine' (system, name, processor, disks, installed programs, paths, running servers) is about the "
            "earlier one: read it again with the tools before you state it.")


def line(p: dict | None) -> str:
    """One line for a list or a tool result."""
    if not p:
        return "this computer"
    os_ = known_facts(p).get("os")
    return f"{p['name']} ({KIND_TEXT[p['kind']]}{', ' + os_ if os_ else ''})"
