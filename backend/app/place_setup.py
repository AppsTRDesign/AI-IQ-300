"""Getting to a place for the first time, all from the picker: signing in to GitHub and to Dev Tunnels in the browser, making
or stopping a codespace, choosing one of the account's tunnels, and putting this computer's SSH key on a machine that only
knows a password. The password is used once, for that one connection: never written to a file, a log or the settings."""
from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import places
from .config import save_settings

PlaceError = places.PlaceError
REPO = re.compile(r"[\w.-]{1,100}/[\w.-]{1,100}")
CODESPACE = re.compile(r"[\w-]{1,120}")


# --- signing in -----------------------------------------------------------------------------------------------------
_LOGIN: dict[str, dict] = {}  # what -> {proc, code, url, lines, at}
LOGIN = {
    # a code the user types on GitHub's own page: no password passes through the app
    "tunnel": ("devtunnel", ["user", "login", "--github", "--use-device-code-auth"]),
    "gh": ("gh", ["auth", "login", "--hostname", "github.com", "--git-protocol", "https", "--web", "--scopes", "codespace"]),
    "scope": ("gh", ["auth", "refresh", "--hostname", "github.com", "--scopes", "codespace"]),
}


async def login(what: str) -> dict:
    """Starts the sign-in and returns the code and the page to type it on."""
    name, args = LOGIN[what]
    exe = places.program(name)
    if not exe:
        raise PlaceError(f"{name} is not installed", "missing")
    stop_login(what)
    kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
    # gh opens a browser by itself only at a terminal; the page is opened by the user's click in the app
    proc = subprocess.Popen([exe, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", env={**os.environ, "GH_PROMPT_DISABLED": "1", "GH_BROWSER": "echo"}, **kw)
    row = _LOGIN[what] = {"proc": proc, "code": "", "url": "", "lines": [], "at": time.time()}

    def read() -> None:
        for ln in proc.stdout:  # type: ignore[union-attr]
            row["lines"].append(ln.strip())
            if m := re.search(r"\b([A-Z0-9]{4}-[A-Z0-9]{4})\b", ln):
                row["code"] = m[1]
            if m := re.search(r"https://\S*device\S*", ln):
                row["url"] = m[0].rstrip(".,")
    threading.Thread(target=read, daemon=True).start()
    for _ in range(100):
        if row["code"] or proc.poll() is not None:
            break
        await asyncio.sleep(0.2)
    if not row["code"]:
        said = " ".join(row["lines"][-4:])[-300:]
        stop_login(what)
        raise PlaceError(f"the sign-in did not start: {said or 'no answer'}", "off")
    return {"code": row["code"], "url": row["url"] or "https://github.com/login/device"}


def login_state(what: str) -> dict:
    """{state: waiting | done | failed}"""
    row = _LOGIN.get(what)
    if not row:
        return {"state": "failed", "detail": ""}
    code = row["proc"].poll()
    if code is None:
        if time.time() - row["at"] > 900:
            stop_login(what)
            return {"state": "failed", "detail": "the code is no longer valid"}
        return {"state": "waiting"}
    _LOGIN.pop(what, None)
    places.forget_cloud()
    return {"state": "done"} if code == 0 else {"state": "failed", "detail": " ".join(row["lines"][-3:])[-300:]}


def stop_login(what: str) -> None:
    if row := _LOGIN.pop(what, None):
        with contextlib.suppress(OSError):
            row["proc"].kill()


# --- GitHub Codespaces ----------------------------------------------------------------------------------------------
async def _gh(*args: str, timeout: float = 60) -> bytes:
    exe = places.program("gh")
    if not exe:
        raise PlaceError("GitHub's command line program (gh) is not installed", "missing")
    code, out, err = await places._call([exe, *args], timeout=timeout)
    if code:
        raise PlaceError(" ".join(err.split())[-400:] or f"gh ended with {code}", "off")
    return out


async def repos() -> list[dict]:
    rows = json.loads(await _gh("repo", "list", "--limit", "200", "--json", "nameWithOwner,isPrivate") or b"[]")
    return [{"name": r["nameWithOwner"], "private": bool(r.get("isPrivate"))} for r in rows]


async def machines(repo: str) -> list[dict]:
    if not REPO.fullmatch(repo or ""):
        raise PlaceError("give the repository as owner/name", "off")
    d = json.loads(await _gh("api", f"/repos/{repo}/codespaces/machines") or b"{}")
    return [{"id": m["name"], "name": m.get("display_name") or m["name"]} for m in d.get("machines") or []]


async def create_codespace(repo: str, machine: str, branch: str = "") -> dict:
    """Only on the user's click: a codespace uses their quota. It stops by itself after 30 idle minutes."""
    if not REPO.fullmatch(repo or "") or not re.fullmatch(r"[\w.-]{1,80}", machine or "") or (branch and not re.fullmatch(r"(?!-)[\w./-]{1,200}", branch)):
        raise PlaceError("choose a repository and a machine", "off")
    out = await _gh("codespace", "create", "--repo", repo, "--machine", machine, "--idle-timeout", "30m", "--default-permissions",
                    *(["--branch", branch] if branch else []), timeout=600)
    name = out.decode("utf-8", "replace").strip().splitlines()[-1].strip()
    if not CODESPACE.fullmatch(name):
        raise PlaceError(f"GitHub gave no codespace: {name[:200]}", "off")
    places.forget_cloud()
    return {"id": f"codespace:{name}", "kind": "codespace", "name": name}


async def end_codespace(name: str, delete: bool = False) -> None:
    if not CODESPACE.fullmatch(name or ""):
        raise PlaceError("no such codespace", "missing")
    await _gh("codespace", *(["delete", "--force"] if delete else ["stop"]), "--codespace", name, timeout=120)
    places.forget_cloud()
    if delete:
        places.drop(f"codespace:{name}")


# --- Dev Tunnels ----------------------------------------------------------------------------------------------------
def _find(d, *keys):
    """The first of these keys in a JSON object, whatever the case of its letters."""
    low = {str(k).lower(): v for k, v in d.items()} if isinstance(d, dict) else {}
    return next((low[k.lower()] for k in keys if low.get(k.lower()) is not None), None)


async def tunnels() -> dict:
    """{state: missing | signin | ok | error, user, list}"""
    exe = places.program("devtunnel")
    if not exe:
        return {"state": "missing", "list": []}
    (code, out, err), listed, here = await asyncio.gather(places._call([exe, "user", "show"], timeout=30), places._call([exe, "list", "--json"], timeout=30),
                                                         asyncio.to_thread(places.hosted_here))
    said = out.decode("utf-8", "replace") + err
    if "not logged in" in said.lower() or "login required" in said.lower():
        return {"state": "signin", "list": []}
    who = re.search(r"(?i)logged in as\s+(\S+)", said)
    code, out, err = listed
    text = out.decode("utf-8", "replace")
    try:
        d = json.loads(text[re.search(r"[\[{]", text).start():])  # type: ignore[union-attr]
    except (ValueError, AttributeError):
        return {"state": "ok" if not code else "error", "user": who[1].rstrip(".") if who else "", "list": [], "detail": " ".join((err or text).split())[-300:]}
    rows = _find(d, "tunnels", "value") if isinstance(d, dict) else d
    got = []
    for r in rows or []:
        if tid := _find(r, "tunnelId", "id"):
            hosts = _find(r, "hostConnections", "hostConnectionCount")
            hosts = _find(hosts, "current") if isinstance(hosts, dict) else hosts
            got.append({"id": str(tid), "name": str(_find(r, "name", "description") or "") or str(tid), "on": bool(hosts),
                        "labels": [str(x) for x in _find(r, "labels", "tags") or []][:4]})
    return {"state": "ok", "user": who[1].rstrip(".") if who else "", "list": got, "here": here}


def _json(raw: bytes):
    text = raw.decode("utf-8", "replace")
    try:
        return json.loads(text[re.search(r"[\[{]", text).start():])  # type: ignore[union-attr]
    except (ValueError, AttributeError):
        return None


async def host_line() -> dict:
    """A tunnel of the app's own (label aiiq, port 22) and a token that may only host it, for 24 hours: the line for the
    other computer needs no sign-in there (a GitHub device code over there was the step users got stuck at)."""
    exe = places.program("devtunnel")
    if not exe:
        raise PlaceError("the devtunnel program is not on this computer", "missing")
    _, out, _ = await places._call([exe, "list", "--labels", "aiiq", "--json"], timeout=30)
    rows = _find(_json(out) or {}, "tunnels", "value") or []
    tid = next((str(_find(r, "tunnelId", "id")) for r in rows if not _find(r, "hostConnections") and _find(r, "portCount")), "")
    if not tid:
        code, out, err = await places._call([exe, "create", "--labels", "aiiq", "--json"], timeout=60)
        tid = str(_find(_find(_json(out) or {}, "tunnel") or {}, "tunnelId") or "")
        if not tid:
            raise PlaceError(f"no tunnel could be made: {' '.join((err or out.decode('utf-8', 'replace')).split())[-200:]}")
        code, out, err = await places._call([exe, "port", "create", tid, "-p", "22"], timeout=60)
        if code:
            raise PlaceError(f"the tunnel got no port: {' '.join((err or out.decode('utf-8', 'replace')).split())[-200:]}")
    code, out, err = await places._call([exe, "token", tid, "--scopes", "host", "--json"], timeout=30)
    d = _json(out) or {}
    if not _find(d, "token"):
        raise PlaceError(f"no token for the tunnel: {' '.join(err.split())[-200:]}")
    return {"id": tid, "token": _find(d, "token"), "expires": _find(d, "expiration") or ""}


INSTALL = {"tunnel": "Microsoft.devtunnel", "gh": "GitHub.cli"}


async def install(what: str) -> None:
    """The program this place needs, from Windows' own package source, on the user's click."""
    exe = shutil.which("winget")
    if not exe:
        raise PlaceError("winget is not on this computer", "missing")
    code, out, err = await places._call([exe, "install", "--exact", "--id", INSTALL[what], "--source", "winget", "--disable-interactivity",
                                         "--accept-source-agreements", "--accept-package-agreements"], timeout=600)
    if code and not places.program({"tunnel": "devtunnel", "gh": "gh"}[what]):
        raise PlaceError(" ".join((out.decode("utf-8", "replace") + err).split())[-300:] or f"winget ended with {code}")
    places.forget_cloud()


# --- an SSH key for a machine that only knows a password ------------------------------------------------------------
def key_file() -> Path:
    """This computer's key for the app, in the user's own .ssh folder (ssh ignores a key other users can read)."""
    f = Path.home() / ".ssh" / "aiiq_ed25519"
    if not f.is_file():
        f.parent.mkdir(mode=0o700, exist_ok=True)
        gen = Path(places.ssh_exe() or "").with_name("ssh-keygen.exe" if sys.platform == "win32" else "ssh-keygen")
        exe = str(gen) if gen.is_file() else shutil.which("ssh-keygen")
        if not exe:
            raise PlaceError("no ssh-keygen on this computer", "missing")
        kw = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
        r = subprocess.run([exe, "-q", "-t", "ed25519", "-N", "", "-C", "AI IQ 300", "-f", str(f)], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=60, **kw)
        if r.returncode or not f.is_file():
            raise PlaceError(f"the key could not be made: {(r.stderr or r.stdout).strip()[-200:]}")
    return f


def public_key() -> str:
    return key_file().with_suffix(".pub").read_text(encoding="utf-8").strip()


def _with_key(p: dict, user: str, identity: str) -> dict:
    """The saved row with its key (and user name); a machine of ~/.ssh/config gets a row of its own."""
    host = (p.get("host") or "").split("@")[-1]
    host = f"{user}@{host}" if user else p.get("host") or ""
    if p["kind"] == "ssh" and p["id"].startswith("sshconfig:"):
        return places.add("ssh", name=p["name"], host=host, identity=identity)
    if user and not (places.HOST.fullmatch(host) if p["kind"] == "ssh" else places.USER.fullmatch(user)):
        raise PlaceError("this user name cannot be used")
    rows = places.saved()
    for r in rows:
        if r["id"] == p["id"]:
            r["identity"] = identity
            if user:
                r["host"] = host if p["kind"] == "ssh" else user
    save_settings({"places": rows})
    return places.by_id(p["id"]) or p


async def give_key(p: dict, password: str = "", user: str = "", identity: str = "") -> dict:
    """identity: a key file the user already has. password: signs in once and adds the app's public key over there."""
    if identity:
        if not Path(identity).expanduser().is_file():
            raise PlaceError(f"no such key file: {identity}", "auth")
        return _with_key(p, user, identity)
    key = await asyncio.to_thread(key_file)
    if password:
        if user:
            p = {**p, "host": f"{user}@{(p.get('host') or '').split('@')[-1]}" if p["kind"] == "ssh" else user}
        pub = public_key()
        unix = (f"umask 077; mkdir -p ~/.ssh && touch ~/.ssh/authorized_keys && (grep -qxF '{pub}' ~/.ssh/authorized_keys || "
                  f"{{ [ -z \"$(tail -c1 ~/.ssh/authorized_keys)\" ] || echo; echo '{pub}'; }} >> ~/.ssh/authorized_keys); "
                "command -v restorecon >/dev/null && restorecon -F ~/.ssh ~/.ssh/authorized_keys; true")  # SELinux
        # One line for any machine: Windows runs the PowerShell form; Linux and macOS have no "powershell" and go on to sh.
        # PowerShell comes first: cmd.exe stops the whole line at a missing program inside a pipe. Only letters and digits
        # travel, so no shell reads anything else into it.
        from . import place_windows
        script = f"{place_windows.line(place_windows.add_key(pub))} || echo {base64.b64encode(unix.encode()).decode()}|base64 -d|sh"
        ask = places.WORK / ("ask.cmd" if sys.platform == "win32" else "ask.sh")  # holds no password: it reads ssh's own environment
        places.WORK.mkdir(parents=True, exist_ok=True)
        say = "import os,sys;sys.stdout.buffer.write((os.environ['AIIQ_ASK']+chr(10)).encode())"
        ask.write_text(f'@"{sys.executable}" -c "{say}"\r\n' if sys.platform == "win32" else f'#!/bin/sh\nexec "{sys.executable}" -c "{say}"\n', encoding="utf-8")
        ask.chmod(0o700)
        env = {**os.environ, "SSH_ASKPASS": str(ask), "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": os.environ.get("DISPLAY") or ":0", "AIIQ_ASK": password}
        argv = [*(await places._ssh({**p, "identity": ""}, password=True)), script]
        code, _, err = await places._call(argv, timeout=60, env=env)
        if code:
            ways = re.search(r"(?i)permission denied \(([\w,-]+)\)", err)
            if ways and not {"password", "keyboard-interactive"} & set(ways[1].split(",")):
                raise PlaceError(f"this machine takes no passwords, only: {ways[1]}", "nopassword")
            if "permission denied" in err.lower():
                raise PlaceError("the machine did not accept this user name and password (or it takes no passwords at all: then add the "
                                 "public key there yourself)", "password")
            raise await places._why(p, code, err)
        code, _, err = await places._call([*(await places._ssh({**p, "identity": str(key)})), "exit 0"], timeout=60)  # cmd has no "true"
        if code:
            raise PlaceError(f"the password was right and the key was added, but the machine refuses it: {' '.join(err.split())[-200:]}", "keyrefused")
    return _with_key(p, user, str(key))
