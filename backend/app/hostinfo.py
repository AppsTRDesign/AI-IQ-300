"""What this computer really is, so the model writes commands that exist here: the OS release and build, the
command shells with their versions, and the developer tools (git, Python, Node, ...) with their versions.
Detected once in the background at startup (each probe with a short timeout, all in parallel) and cached."""
from __future__ import annotations

import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_INFO: dict | None = None
_LOCK = threading.Lock()
MAC_NAMES = {"11": "Big Sur", "12": "Monterey", "13": "Ventura", "14": "Sonoma", "15": "Sequoia", "26": "Tahoe"}


def _out(argv: list[str], timeout: float = 4) -> str:
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace",
                           creationflags=0x08000000 if sys.platform == "win32" else 0)  # no console window
        return (r.stdout or r.stderr).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _version(text: str) -> str:
    m = re.search(r"(\d+\.\d+(?:\.\d+)?)", text or "")
    return m.group(1) if m else ""


def _os() -> dict:
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
                def val(*names: str) -> str:  # the first value that exists (DisplayVersion is 20H2+, ReleaseId older)
                    for n in names:
                        try:
                            return str(winreg.QueryValueEx(k, n)[0])
                        except OSError:
                            continue
                    return ""
                product, build = val("ProductName"), val("CurrentBuild")
                display, ubr = val("DisplayVersion", "ReleaseId"), val("UBR")
        except OSError:
            product, build, display, ubr = f"Windows {platform.release()}", platform.version().split(".")[-1], "", ""
        if build.isdigit() and int(build) >= 22000:  # Windows 11 still says "Windows 10" in ProductName
            product = product.replace("Windows 10", "Windows 11")
        return {"family": "Windows", "name": product, "release": display, "build": f"{build}.{ubr}" if ubr else build,
                "arch": platform.machine()}
    if sys.platform == "darwin":
        ver = platform.mac_ver()[0]
        return {"family": "macOS", "name": f"macOS {ver} {MAC_NAMES.get(ver.split('.')[0], '')}".strip(), "release": ver,
                "build": _out(["sw_vers", "-buildVersion"]), "arch": platform.machine()}
    pretty = ""
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                pretty = line.split("=", 1)[1].strip('"')
    except OSError:
        pass
    return {"family": "Linux", "name": pretty or "Linux", "release": platform.release(), "build": "", "arch": platform.machine()}


def git_bash() -> str | None:
    """Git for Windows' bash (never System32\\bash.exe, which is WSL)."""
    if sys.platform != "win32":
        return shutil.which("bash")
    git = shutil.which("git")
    candidates = []
    if git:  # git.exe lives in Git\cmd, Git\bin, Git\mingw64\bin or Git\ucrt64\bin: look upwards for Git\bin\bash.exe
        for up in list(Path(git).parents)[:3]:
            candidates += [up / "bin" / "bash.exe", up / "usr" / "bin" / "bash.exe"]
    candidates += [Path(r"C:\Program Files\Git\bin\bash.exe"), Path(r"C:\Program Files (x86)\Git\bin\bash.exe")]
    return next((str(p) for p in candidates if p.is_file()), None)


CLI_PROBES = {
    "git": ("git", "--version"), "node": ("node", "--version"), "npm": ("npm", "--version"),
    "pnpm": ("pnpm", "--version"), "yarn": ("yarn", "--version"), "bun": ("bun", "--version"),
    "python": ("python" if sys.platform == "win32" else "python3", "--version"), "php": ("php", "--version"),
    "java": ("java", "-version"), "dotnet": ("dotnet", "--version"), "go": ("go", "version"),
    "rustc": ("rustc", "--version"), "docker": ("docker", "--version"), "composer": ("composer", "--version"),
    "ffmpeg": ("ffmpeg", "-version"), "gh": ("gh", "--version"), "winget": ("winget", "--version"),
    "brew": ("brew", "--version"), "tesseract": ("tesseract", "--version"),
}


def _detect(names: set[str] | None = None, include_shells: bool = True) -> dict:
    probes: dict[str, list[str]] = {}
    win = sys.platform == "win32"
    if include_shells:
        if win:
            if ps := shutil.which("powershell"):
                probes["powershell5"] = [ps, "-NoProfile", "-NonInteractive", "-Command", "$PSVersionTable.PSVersion.ToString()"]
            probes["cmd"] = ["cmd", "/d", "/c", "ver"]
        if pwsh := shutil.which("pwsh"):
            probes["pwsh"] = [pwsh, "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"]
        if bash := git_bash():
            probes["bash"] = [bash, "--version"]
    for name, (exe, arg) in CLI_PROBES.items():
        if (names is None or name in names) and (path := shutil.which(exe)):
            probes[name] = [path, arg]
    with ThreadPoolExecutor(8) as ex:
        found = dict(zip(probes, ex.map(lambda a: _out(a), probes.values())))
    shells, tools = {}, {}
    for name, text in found.items():
        v = _version(text) or ("?" if text else "")
        if not v:
            continue
        (shells if name in ("powershell5", "pwsh", "cmd", "bash") else tools)[name] = v
    if tools.get("python") and Path(shutil.which("python") or "").resolve().parent == Path(sys.executable).resolve().parent:
        tools.pop("python")  # that is the app's own venv, listed below
    if names is not None:
        return {"tools": tools, "shells": shells}
    return {"os": _os(), "shells": shells, "tools": tools, "app_python": platform.python_version(),
            "git_bash": git_bash() if win else None}


def selected(names: set[str], shells: bool = False) -> dict:
    """Reuse a warm inventory, or probe only the requested commands."""
    cached = _INFO
    return cached if cached is not None else _detect(names, shells)


def info() -> dict:
    global _INFO
    with _LOCK:
        if _INFO is None:
            _INFO = _detect()
        return _INFO


def warm() -> None:
    threading.Thread(target=info, daemon=True).start()


def refresh() -> None:
    """Detect again (after the toolchain added ffmpeg / composer to PATH)."""
    global _INFO
    with _LOCK:
        _INFO = None
    warm()


def clean_text(s: str) -> str:
    """Text Windows' C runtime gave back (time zone names, month / day names from strftime): after a library changed
    the process locale, "Türkiye Standart Saati" came back as "T\\udcfcrkiye..." and every model request with it in the
    prompt failed ("surrogates not allowed"). The bytes are decoded again in the system's code page, else dropped."""
    if not any(0xD800 <= ord(c) <= 0xDFFF for c in s or ""):
        return s
    raw = s.encode("utf-8", "surrogateescape")
    import locale
    for enc in (locale.getpreferredencoding(False), "cp1254", "cp1252"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", "replace")


def tz_name() -> str:
    """This computer's time zone name, safe to send anywhere (its UTC offset when the name is not readable)."""
    name = clean_text(time.strftime("%Z"))
    return name or time.strftime("%z")


_LOCALE: str | None = None
_REGION = ""


def region() -> str:
    """The language and country this computer is set to ('tr-TR'); '' when unknown."""
    locale_line()
    return _REGION


def locale_line() -> str:
    """'locale tr-TR, code page 1254' - F02 (FINDINGS3): Java's toUpperCase() without a locale turned 'i' into 'İ' on
    this Turkish Windows and cost every agent hundreds of thousands of tokens. Read once; '' when unknown."""
    global _LOCALE, _REGION
    if _LOCALE is None:
        name, page = "", ""
        try:
            if sys.platform == "win32":
                import ctypes
                buf = ctypes.create_unicode_buffer(85)
                if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
                    name = buf.value
                page = str(ctypes.windll.kernel32.GetACP() or "")
            else:
                import locale
                lang, enc = locale.getlocale()
                name, page = (lang or "").replace("_", "-"), enc or ""
        except (OSError, AttributeError, ValueError):
            pass
        _REGION = name if re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z]{4})?-[A-Z]{2}", name) else ""
        _LOCALE = ", ".join(x for x in (f"locale {name}" if name else "", f"code page {page}" if page else "") if x)
    return _LOCALE


def os_line() -> str:
    """'Windows 10 Pro (build 19045), AMD64, locale tr-TR, code page 1254': one short line for every prompt (also
    small talk). Case conversion and sorting without an explicit locale follow the locale."""
    o = _INFO["os"] if _INFO is not None else _os()
    loc = locale_line()
    return f"{o['name']}" + (f" {o['release']}" if o["release"] and o["release"] not in o["name"] else "") \
        + (f" (build {o['build']})" if o["build"] else "") + f", {o['arch']}" \
        + (f", {loc} (case conversion and sorting without an explicit locale follow it)" if loc else "")


PY_READY = ("python-docx, python-pptx, openpyxl, reportlab, Pillow, numpy, matplotlib, httpx, playwright, "
            "markdown-it, edge-tts, faster-whisper; any `pip install` always goes into this app Python (.venv): it "
            "may add packages but never change the app's own (a version-lock error there means: make a project venv "
            "with `python -m venv .venv` and install into it). A "
            "project with its own venv (or a requirements.txt / pyproject that asks for one) uses THAT venv for "
            "everything: first list what it already has with `<venv>/Scripts/python -m pip list --format=json` "
            "(bin/python on macOS/Linux), install only what is missing with `<venv>/Scripts/python -m pip install ...`, "
            "and run the project with that same python")


def shell_line() -> str:
    """Keep shell syntax in the stable prefix; project versions belong to the task."""
    shells = selected(set(), shells=True)["shells"]
    if sys.platform == "win32":
        version = shells.get("pwsh") or shells.get("powershell5", "")
        rule = "" if "pwsh" in shells else " (Windows PowerShell syntax, no && or ||)"
        shell = f"PowerShell {version}{rule}"
    else:
        shell = "bash " + shells.get("bash", "")
    return "# This computer\nDefault shell: " + shell.strip()


def tools_line(short: bool = False) -> str:
    """The installed tools and their versions. Apart from prompt_section: the toolchain adds ffmpeg / composer in the
    background after start, so this line can change between the first tasks; kept out of the chat-wide prompt it no
    longer changes the cached prefix (F4-11, 2026-12-13)."""
    tools = info()["tools"]
    if short:
        return f"Installed: {', '.join(tools) or 'nothing detected'} (anything else: install it first)."
    return (f"Tools on PATH: {', '.join(f'{k} {v}' for k, v in tools.items()) or 'none detected'}. Tools not listed are "
            "not installed: check or install them first.")


def here_line() -> str:
    """What this computer has, for the request's context: a model looked for javac, mysql or a second PHP by trial.
    '' until the inventory taken at start is ready."""
    if _INFO is None:
        return ""
    have = [f"{k} {'.'.join(v.split('.')[:2])}" for k, v in _INFO["tools"].items()]
    if "bash" in _INFO["shells"] and sys.platform == "win32":
        have.append("Git Bash (shell=bash)")
    try:
        from .tools import mobile
        if (mobile.sdk_root() / "platform-tools").is_dir():
            have.append("Android SDK, Gradle and emulator (mobile_env; gradle and adb also in run)")
    except Exception:  # noqa: BLE001 - optional
        pass
    return ("Installed here: " + ", ".join(have) + ". Another compiler, server or database is not on PATH.") if have else ""


def _own_ports() -> str:
    from .tools import ports
    mine = sorted(ports.own())
    return (f"\nPorts in use by this app itself: {', '.join(map(str, mine))}. Never give them to a server you write or "
            "start." if mine else "")


def prompt_section(short: bool = False, with_tools: bool = True) -> str:
    return _section(short, with_tools) + _own_ports()


def _section(short: bool, with_tools: bool) -> str:
    i = info()
    osline = os_line()
    if short:  # the lean prompt: what decides how a command is written, in two lines
        sh = i["shells"]
        ps = (("PowerShell 7 (pwsh)" if "pwsh" in sh else "Windows PowerShell 5.1 (no && / ||, no ternary)")
              if sys.platform == "win32" else "bash")
        extra = (", cmd" + (", Git Bash" if "bash" in sh else "")) if sys.platform == "win32" else ""
        return (f"# This computer\nDefault shell: {ps}{extra}; shell=python is the app's Python {i['app_python']} "
                f"({PY_READY}: already installed, never pip install them)."
                + (" " + tools_line(True) if with_tools else ""))
    sh = i["shells"]
    shells = []
    if sys.platform == "win32":
        if "pwsh" in sh:
            shells.append(f'shell="powershell" = PowerShell {sh["pwsh"]} (pwsh)')
            if "powershell5" in sh:
                shells.append(f'shell="powershell5" = Windows PowerShell {sh["powershell5"]}')
        elif "powershell5" in sh:
            shells.append(f'shell="powershell" = Windows PowerShell {sh["powershell5"]} (no && / ||, no ternary, '
                          'no ?? ; Unix-style rm -rf / mkdir -p / ls -la are accepted)')
        shells.append(f'shell="cmd" = cmd.exe {sh.get("cmd", "")}'.rstrip())
        shells.append(f'shell="bash" = Git Bash {sh["bash"]}' if "bash" in sh else 'shell="bash": not installed (no Git Bash)')
    else:
        shells.append(f'shell="bash" = bash {sh.get("bash", "")}'.rstrip())
        if "pwsh" in sh:
            shells.append(f'shell="pwsh" = PowerShell {sh["pwsh"]}')
    shells.append(f'shell="python" = Python {i["app_python"]} (the app\'s own; already installed, never pip install '
                  f'them again: {PY_READY})')
    return ("# This computer (detected)\n"
            f"OS: {osline}\nShells: " + "; ".join(shells) + ("\n" + tools_line() if with_tools else "") + "\n"
            "Write commands for exactly these versions. "
            "When unsure whether a command or flag exists in this version, check `<tool> --help` or the vendor docs for "
            "this exact version (the host-commands skill) instead of guessing.")
