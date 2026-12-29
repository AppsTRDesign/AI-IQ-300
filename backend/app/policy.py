"""Execution policy: classifies requested side effects and decides allow / ask / deny per permission mode.

This is controlled HOST execution, not an isolation sandbox. Textual classification is advisory:
arbitrary scripts can bypass it. The approval mode is the real gate; the fence below only raises the
bar for obviously destructive commands even in 'full' mode.
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

MODES = ("ask", "auto", "full")

# Never executed, regardless of mode or approval.
FORBIDDEN = [
    r"\bformat(\.com)?\s+[a-z]:", r"\bdiskpart\b", r"\bmkfs(\.\w+)?\b", r"\bdd\s+if=.*\bof=/dev/",
    r"\bbcdedit\b", r"\bvssadmin\s+delete\b", r"\bcipher\s+/w\b", r":\(\)\s*\{\s*:\|:&\s*\};:",
    r"\breg\s+delete\s+hk(lm|ey_local_machine)\b", r"Set-ExecutionPolicy\b.*-Scope\s+LocalMachine",
]
# Destructive / sensitive: approval in 'ask' and 'auto' modes; 'full' (Tam erişim) runs them without asking.
DANGEROUS = [
    r"\brm\s+(-\w*[rf]\w*\s+)+", r"\brmdir\s+/s\b", r"\brd\s+/s\b", r"\bdel\s+(/\w\s+)*.*(/s|/q)",
    r"Remove-Item\b.*-Recurse", r"\bos\.(remove|unlink|rmdir|removedirs)\b", r"\bshutil\.rmtree\b",
    r"\bgit\s+(push\s+.*--force|reset\s+--hard|clean\s+-\w*f)", r"\bshutdown\b", r"\bStop-Computer\b",
    r"\btaskkill\b", r"\bStop-Process\b", r"\breg\s+(add|delete)\b", r"\bnet\s+user\b", r"\bicacls\b",
    r"\btakeown\b", r"\bInvoke-Expression\b|\biex\b", r"\bcurl\b.*\|\s*(sh|bash|iex)", r"\bschtasks\b",
]
NETWORK = [
    r"\b(pip|pip3)\s+install\b", r"\bnpm\s+(i|install|ci|add)\b", r"\b(yarn|pnpm)\s+(add|install)\b",
    r"\bcomposer\s+(install|require)\b", r"\bgit\s+(clone|pull|push|fetch)\b", r"\bcurl\b", r"\bwget\b",
    r"Invoke-WebRequest|Invoke-RestMethod|\biwr\b|\birm\b", r"\bwinget\b|\bchoco\b|\bscoop\b",
]
READ_ONLY = [
    r"^\s*(ls|dir|pwd|cd|echo|type|cat|where|which|whoami|git\s+(status|log|diff|show|branch))\b",
    r"^\s*(python|node|npm|php|git|pip)\s+(-V|--version|-v)\s*$", r"^\s*Get-(ChildItem|Content|Location)\b",
]


# Killing processes BY NAME (every python.exe / node.exe on the machine) also kills this app (it runs on Python), its
# MCP servers and dev servers (node), the user's other programs - and the task with it. A model that wanted to free a
# port wrote "taskkill /f /im python.exe & python -m http.server 8080": the app died mid-task. Refused in every mode;
# stopping one process by its id (or the stop tool for servers started here) stays possible.
_RUNTIMES = r"(python[\d.]*w?|pythonw|py|pyw|node|nodejs|php|uvicorn|" + re.escape(Path(sys.executable).stem) + r")"
KILLS_APP = [
    rf"\btaskkill\b[^&|;\n]*/im\s+[\"']?{_RUNTIMES}(\.exe)?\b",
    rf"\b(Stop-Process|spps|kill)\b[^&|;\n]*-(Name|n|ProcessName)\s+[\"']?{_RUNTIMES}\*?\b",
    rf"\b(Get-Process|gps|ps)\s+(-Name\s+)?[\"']?{_RUNTIMES}\*?[\"']?[^|\n]*\|\s*(Stop-Process|spps|kill)\b",
    rf"\b(pkill|killall)\b[^&|;\n]*\b{_RUNTIMES}\b",
    rf"\bwmic\b[^&|;\n]*name\s*=\s*[\"']*{_RUNTIMES}(\.exe)?[\"']*[^&|;\n]*\b(delete|terminate)\b",
    rf"\bWhere-Object\b[^|\n]*\b{_RUNTIMES}\b[^|\n]*\|\s*(Stop-Process|spps|kill)\b",
]


def _own_pids() -> set[str]:
    """This app's process and its parents (the launcher): killing one of them by id ends the app too."""
    pids = {str(os.getpid())}
    try:
        pids.add(str(os.getppid()))
    except (AttributeError, OSError):
        pass
    return pids


def kills_app(text: str) -> list[str]:
    hits = _match(KILLS_APP, text)
    if not hits and re.search(r"\b(taskkill|Stop-Process|spps|kill)\b", text, re.I):
        hits = [f"pid {p}" for p in _own_pids() if re.search(rf"(?<![\d]){p}(?![\d])", text)]
    return hits


@dataclass
class Decision:
    action: str  # allow | ask | deny
    category: str
    reasons: list[str] = field(default_factory=list)


def _match(patterns: list[str], text: str) -> list[str]:
    return [p for p in patterns if re.search(p, text, re.IGNORECASE)]


# The app's own key store and chat database: a command naming them (type data\secrets.json, sqlite3 aiiq.db) would
# hand the user's API keys or every chat to the model and its provider. The file tools refuse them (resolve_in); a
# command did not, so it is refused in every mode too.
# the app's own two files: a project's client_secrets.json or config/secrets.json is the user's (2026-12-26)
PROTECTED = [r"(?:^|[^\w\\/.-]|(?:^|[\s\"'=(])\.{1,2}[\\/])secrets\.json",
             r"(?:\bdata|" + re.escape(Path(os.environ.get("AIIQ_DATA") or "data").name) + r")[\\/]+secrets\.json", r"aiiq\.db"]


def _without_own_stops(text: str) -> str:
    """`$p = Start-Process php ... -PassThru; ...; Stop-Process -Id $p.Id` ends only what the same command has started: that was
    asked about like the end of a stranger's program, and a tidy check was turned down (2026-12-25)."""
    for v in set(re.findall(r"\$(\w+)\s*=\s*Start-Process\b[^;|\n]*-PassThru", text, re.I)):
        if len(re.findall(rf"\b{v}\b", text, re.I)) != len(re.findall(rf"\$\{{?{v}\b", text, re.I)) or len(re.findall(rf"\$\{{?{v}\}}?(?:\.\w+)?\s*[-+*/]?=", text, re.I)) != 1:
            continue  # the name gets another process later on: nothing is taken for granted
        text = re.sub(rf"\bStop-Process\s+(?:-Force\s+)?(?:-Id\s+|-InputObject\s+)?\$\{{?{v}\}}?(?:\.Id)?(?![\w.,])|\${v}\s*\|\s*Stop-Process\b(?!\s+-(?:Id|Name))", " ", text, flags=re.I)
    return text


def classify_command(text: str) -> tuple[str, list[str]]:
    if hits := _match(FORBIDDEN, text):
        return "forbidden", hits
    if hits := _match(PROTECTED, text):
        return "protected", hits
    if hits := kills_app(text):
        return "kills_app", hits
    if hits := _match(DANGEROUS, _without_own_stops(text)):
        return "dangerous", hits
    if hits := _match(NETWORK, text):
        return "network", hits
    if _match(READ_ONLY, text):
        return "read", []
    return "exec", []


def decide_command(text: str, mode: str) -> Decision:
    cat, reasons = classify_command(text)
    if cat in ("forbidden", "kills_app", "protected"):
        return Decision("deny", cat, reasons)
    if cat == "dangerous":
        # 'full' (Tam erişim) means the user does not want to be asked. Only the system-breaking commands
        # (FORBIDDEN) stay blocked in every mode.
        return Decision("allow" if mode == "full" else "ask", cat, reasons)
    if mode in ("full", "auto") or cat == "read":
        # 'auto': routine build/run/install inside the project are within the user's request.
        return Decision("allow", cat, reasons)
    return Decision("ask", cat, reasons)  # 'ask' mode: confirm anything non-read-only


def expand_vars(rel: str) -> str:
    """Sorun 45: an environment variable at the start of a path, as a shell writes it (%APPDATA%/x, $env:APPDATA/x,
    ${env:TEMP}/x; $VAR / ${VAR} on Linux and macOS). One that is not set is left as it is."""
    text = str(rel or "")
    m = re.match(r"%([\w()]+)%|\$\{?env:([\w()]+)\}?|\$\{(\w+)\}|\$([A-Za-z_]\w*)", text, re.I)
    if not m or not (m.group(1) or m.group(2) or os.name != "nt"):
        return rel
    value = os.environ.get(next(g for g in m.groups() if g))
    if not value or os.pathsep in value or not Path(value).is_absolute():
        return rel
    rest = text[m.end():]
    return value + (rest if os.name == "nt" else rest.replace("\\", "/"))


def shown(p: Path, download: bool = False):
    """A file of a chat or a workflow for the browser. A page or an SVG would run its script with the app's own address
    and could then give the app orders: it is shown shut off from it (finding 341). As a picture an SVG is unchanged;
    pages have their preview on an address of their own (preview_server.py)."""
    from fastapi.responses import FileResponse
    r = FileResponse(p, filename=p.name, content_disposition_type="attachment" if download else "inline",
                     headers={"X-Content-Type-Options": "nosniff"})
    if re.search(r"html|xml|svg", r.media_type or ""):
        r.headers["Content-Security-Policy"] = "sandbox allow-scripts allow-popups allow-forms allow-modals"
    return r


def _own_folder(target: Path, base: Path) -> Path | None:
    """The workspace's own long path, copied with a slip in it (...\\claude,s\\... for ...\\claude\\s\\...): the folder it
    names does not exist, but its last part is this workspace's name. The model repeated the same path four times and was
    turned away four times (finding 678); what stands behind the name is what it means."""
    parts = target.parts
    at = next((i for i in range(len(parts) - 1, 0, -1) if parts[i].lower() == base.name.lower()), 0)
    if not at or Path(*parts[:at + 1]).exists():
        return None
    mine = base.joinpath(*parts[at + 1:]).resolve()
    return mine if mine == base or base in mine.parents else None


def other_share(rel: str, *bases: Path | str) -> bool:
    """A network path (\\\\server\\share\\x) on another share than these folders. Only looking at it signs Windows in at that server
    with the user's name and password hash, so it is refused by its name, before anything asks the disk (finding 1505)."""
    if os.name != "nt" or not re.match(r"[\\/]{2}", rel := str(expand_vars(rel) or "").strip()) \
            or re.match(r"[\\/]+[A-Za-z]:[\\/]", rel):  # "//C:/x" is C:\x written like an address
        return False
    drive = Path(rel).drive.lower()
    if re.fullmatch(r"\\\\[?.]\\[a-z]:", drive):  # \\?\C:\x is a path of this computer
        return False
    return drive not in {Path(b).resolve().drive.lower() for b in bases}


def resolve_in(base: Path, rel: str, allow_outside: bool = False) -> Path:
    """Resolve a path (following symlinks/junctions) and reject escapes from base unless allowed."""
    base = base.resolve()
    rel = expand_vars(rel)
    # The home folder as a shell writes it (~\.claude, $HOME\.claude\skills\x\SKILL.md, %USERPROFILE%): a file tool
    # took it for a folder named "$HOME" in the workspace and reported "not found".
    if m := re.match(r"(~|\$HOME|\$env:(?:USERPROFILE|HOME)|%USERPROFILE%|%HOME%)(?=[\\/]|$)", str(rel or ""), re.I):
        rest = str(rel)[m.end():]
        # Written the Windows way on Linux / macOS ($HOME\.claude\x.md): a backslash is a file-name character there,
        # so the path became one file named ".claude\x.md" in the home folder.
        rel = str(Path.home()) + (rest.replace("\\", "/") if os.name != "nt" else rest)
    # A WSL path on Windows (/mnt/e/Claude/x, what wsl_env itself reports): it became E:\mnt\e\Claude\x, "not a
    # folder", and the model guessed its way round it every time (live, wsl_env site / test).
    if os.name == "nt" and (m := re.match(r"^/mnt/([a-zA-Z])(?:/(.*))?$", str(rel or ""))):
        rel = f"{m.group(1).upper()}:/{m.group(2) or ''}"
    # A Windows path written URL-style ("/C:/Users/x", Nemotron 3.5 30B in wsl_env site): it became "C:Users\x",
    # a drive-relative path, and the site served nothing.
    if os.name == "nt" and re.match(r"^[\\/]+[A-Za-z]:[\\/]", str(rel or "")):
        rel = str(rel).lstrip("\\/")
    # Git Bash paths (what the run tool's bash prints): /c/Users/x is C:\Users\x and /tmp is the user's temp folder.
    # They became C:\c\Users\x and C:\tmp\... ("no such folder" for a folder the model had just listed).
    if os.name == "nt" and (m := re.match(r"^/([a-zA-Z])(?:/(.*))?$", str(rel or ""))):
        rel = f"{m.group(1).upper()}:/{m.group(2) or ''}"
    elif os.name == "nt" and (m := re.match(r"^/tmp(?:/(.*))?$", str(rel or ""))):
        import tempfile
        rel = str(Path(tempfile.gettempdir()) / (m.group(1) or ""))
    elif os.name == "nt" and (m := re.match(r"^/var/www/aiiq/([a-z0-9-]+)(?:/(.*))?$", str(rel or ""))):
        # The served copy of a WSL site (copy=true): the file belongs in the project folder it is copied from. Written
        # as is it became C:\var\www\aiiq\...\test_db.php, a file nothing served (550B, live 2026-12-04).
        from .tools import wsl as _wsl
        site = (_wsl.load().get("sites") or {}).get(m.group(1)) or {}
        if not site.get("windows_path"):
            raise PermissionError(f"{rel} is a Linux path inside WSL: write the file in the project folder, the site "
                                  "copy is refreshed from it")
        if not _wsl._inside(site["windows_path"], base):
            # another chat's site of the same name: its folder is not this chat's to write (2026-12-08)
            raise PermissionError(f"{rel} is the served copy of a site of another chat, not of this one: write the file "
                                  "in this chat's project folder")
        rel = str(Path(site["windows_path"]) / (m.group(2) or ""))
    elif os.name == "nt" and re.match(r"^/(var|etc|usr|home|opt|srv|root|bin|sbin|lib|proc|run|mnt)(/|$)", str(rel or "")):
        raise PermissionError(f"{rel} is a Linux path inside WSL, not a Windows file: read or change it with wsl_env "
                              "action=run (e.g. cat / tee), or work in the project folder")
    p = Path(rel)
    if not allow_outside and other_share(rel, base):
        raise PermissionError(f"Path escapes workspace: {rel}. Only {base} is open: write the path from there on, e.g. {p.name or 'index.html'}, for a trial file too")
    # The project folder's own name written in front ("Ofis-2-67af/duyuru.txt" inside Ofis-2-67af): the lead says where the
    # work is, the member writes it down as a path, and the files went into a second folder of the same name. A name that
    # can be a code package (mysite/mysite) is left alone, and so is a folder that is really there.
    if not p.is_absolute() and p.parts and p.parts[0].lower() == base.name.lower() and not base.name.isidentifier() \
            and not (base / p.parts[0]).exists():
        p = Path(*p.parts[1:])
    target = (p if p.is_absolute() else base / p).resolve()
    if p.is_absolute() and target != base and base not in target.parents:
        target = _own_folder(target, base) or target
    if not allow_outside and target != base and base not in target.parents:
        raise PermissionError(f"Path escapes workspace: {rel}. Only {base} is open: write the path from there on, e.g. {p.name or 'index.html'}, for a trial file too")
    from .config import DATA_DIR
    if target.name in ("secrets.json", "aiiq.db") and target.parent == DATA_DIR.resolve():
        raise PermissionError(f"Protected app file (API keys / chat database): {rel}")
    return target


SCRATCH: set[Path] = set()  # the temporary folders the app gave to running tasks (tools/task_scratch.py)


def decide_file_write(target: Path, workspace: Path, mode: str) -> Decision:
    if any(s in target.parents for s in SCRATCH):
        return Decision("ask" if mode == "ask" else "allow", "write")
    if ".session" in target.parts:  # the chat's own record (messages, summaries): written by the app only
        return Decision("deny", "session-record", [str(target)])
    ws = workspace.resolve()
    if target == ws or ws in target.parents:
        return Decision("ask" if mode == "ask" else "allow", "write")
    return Decision("allow" if mode == "full" else "ask", "external-write", [str(target)])


SAFE_ENV_KEYS = {"PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "TEMP", "TMP",
                 "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA", "PROGRAMFILES",
                 "PROGRAMFILES(X86)", "PROGRAMDATA", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
                 "HOME", "LANG", "TERM", "OS", "PHPRC", "NODE_PATH",  # PHPRC / NODE_PATH: set by toolchain.py
                 # the C# module (toolchain.setup_paths): without them every first dotnet command printed its welcome and
                 # telemetry text to the model, and a built .exe did not find the app's own runtime
                 "DOTNET_ROOT", "DOTNET_NOLOGO", "DOTNET_CLI_TELEMETRY_OPTOUT"}


VENV_BIN = str(Path(sys.executable).parent) if sys.prefix != sys.base_prefix else ""


def _fresh_windows_path() -> str | None:
    """The machine + user PATH as stored now (registry), not as it was when the app started: a program installed by
    an earlier command (winget, an installer) is found by the next one without restarting the app."""
    try:
        import winreg
    except ImportError:
        return None
    parts = []
    for hive, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, r"Environment")):
        try:
            with winreg.OpenKey(hive, key) as k:
                parts.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
        except OSError:
            pass
    return os.pathsep.join(p for p in parts if p) or None


def minimal_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Child processes get a minimal environment; host API keys are not inherited."""
    env = {k: v for k, v in os.environ.items() if k.upper() in SAFE_ENV_KEYS}
    if sys.platform == "win32" and (fresh := _fresh_windows_path()):
        known = {p.lower().rstrip("\\") for p in fresh.split(os.pathsep)}
        old = [p for p in env.get("PATH", "").split(os.pathsep) if p and p.lower().rstrip("\\") not in known]
        env["PATH"] = os.pathsep.join([fresh, *old])  # registry first, then anything only this process had
    env["PYTHONIOENCODING"] = "utf-8"
    if VENV_BIN:  # python/pip in commands use the app's environment (Pillow, docx, openpyxl... are there)
        env["PATH"] = VENV_BIN + os.pathsep + env.get("PATH", "")
        env["VIRTUAL_ENV"] = sys.prefix
    env.update(extra or {})
    return env
