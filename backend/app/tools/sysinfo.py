"""The computer's hardware and OS as one structured report (Windows, Linux, macOS), for the system_info tool.
Weak models asked "find my PC's specs" wrote locale-dependent pipelines (systeminfo | findstr "İşlemci") that fail
on non-English Windows; this reads the same facts through locale-independent sources."""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import time
import subprocess
import sys

GB = 1024 ** 3


def _out(argv: list[str], timeout: float = 20) -> str:
    try:
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        p = subprocess.run(argv, capture_output=True, timeout=timeout, creationflags=flags)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _gb(n) -> str:
    try:
        return f"{int(n) / GB:.1f} GB"
    except (TypeError, ValueError):
        return "?"


WIN_QUERY = r"""
$ErrorActionPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$r=[ordered]@{}
$r.cpu=@(Get-CimInstance Win32_Processor | Select-Object Name,Manufacturer,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed,L2CacheSize,L3CacheSize)
$r.gpu=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,AdapterRAM,VideoModeDescription,CurrentRefreshRate)
$r.ram=@(Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer,PartNumber,Capacity,Speed,ConfiguredClockSpeed,DeviceLocator)
$r.board=Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product,Version
$r.bios=Get-CimInstance Win32_BIOS | Select-Object Manufacturer,SMBIOSBIOSVersion,ReleaseDate
$r.system=Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer,Model,SystemType,TotalPhysicalMemory
$r.os=Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,OSArchitecture,InstallDate,LastBootUpTime
$r.disks=@(Get-CimInstance Win32_DiskDrive | Select-Object Model,Size,InterfaceType,MediaType,SerialNumber)
$r.physical=@(Get-PhysicalDisk | Select-Object FriendlyName,MediaType,BusType,Size,HealthStatus)
$pds=@(Get-PhysicalDisk)
$r.letters=@(Get-Partition | Where-Object DriveLetter | ForEach-Object { $n=[string]$_.DiskNumber; $pd=$pds | Where-Object { [string]$_.DeviceId -eq $n } | Select-Object -First 1; [pscustomobject]@{Letter=[string]$_.DriveLetter; Disk=[string]$pd.FriendlyName; MediaType=[string]$pd.MediaType; BusType=[string]$pd.BusType} })
$r.net=@(Get-CimInstance Win32_NetworkAdapter -Filter 'PhysicalAdapter=True' | Select-Object Name,Speed,NetEnabled)
$r.monitors=@(Get-CimInstance -Namespace root\wmi WmiMonitorID | ForEach-Object { (($_.UserFriendlyName | Where-Object {$_ -ne 0} | ForEach-Object {[char]$_}) -join '') })
$r.battery=@(Get-CimInstance Win32_Battery | Select-Object Name,EstimatedChargeRemaining)
$r | ConvertTo-Json -Depth 4 -Compress
"""


def _windows() -> dict:
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        return {}
    raw = _out([exe, "-NoProfile", "-NonInteractive", "-Command", WIN_QUERY], 40)
    try:
        return json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}


def _linux() -> dict:
    d: dict = {}
    if lscpu := _out(["lscpu"]):
        d["cpu"] = {k.strip(): v.strip() for k, v in (ln.split(":", 1) for ln in lscpu.splitlines() if ":" in ln)
                    if k.strip() in ("Model name", "Vendor ID", "CPU(s)", "Core(s) per socket", "Socket(s)",
                                     "CPU max MHz", "L3 cache", "Architecture")}
    if lspci := _out(["lspci"]):
        d["gpu"] = [ln.split(": ", 1)[-1] for ln in lspci.splitlines() if "VGA" in ln or "3D controller" in ln]
    if lsblk := _out(["lsblk", "-d", "-J", "-o", "NAME,MODEL,SIZE,ROTA,TRAN"]):
        try:
            d["disks"] = json.loads(lsblk).get("blockdevices", [])
        except ValueError:
            pass
    for f, key in (("/sys/class/dmi/id/board_vendor", "board_vendor"), ("/sys/class/dmi/id/board_name", "board"),
                   ("/sys/class/dmi/id/product_name", "model"), ("/sys/class/dmi/id/bios_version", "bios")):
        try:
            d[key] = open(f, encoding="utf-8").read().strip()
        except OSError:
            pass
    return d


def _mac() -> dict:
    raw = _out(["system_profiler", "-json", "SPHardwareDataType", "SPDisplaysDataType", "SPStorageDataType"], 40)
    try:
        return json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}


def _label_volumes(out: dict) -> None:
    """Each drive letter gets the physical disk it is on (model, SSD/HDD, bus), and the CPU its cache sizes in MB and
    the clock as the base clock: a report once called every volume an SSD (F: is a hard disk), wrote L2 7680 KB as
    "7.68 MB" and 2.5 GHz as the maximum speed."""
    d = out.get("details") or {}
    letters = {str(x.get("Letter") or "").upper(): x for x in d.pop("letters", None) or [] if isinstance(x, dict)}
    for v in out.get("volumes", []):
        x = letters.get(str(v.get("mount", ""))[:1].upper())
        if x and x.get("Disk"):
            kind = {"SSD": "SSD", "HDD": "HDD"}.get(str(x.get("MediaType")), "unknown type")
            v["disk"] = f"{x['Disk']} ({kind}, {x.get('BusType') or '?'})"
    for c in d.get("cpu") or []:
        if not isinstance(c, dict):
            continue
        for k in ("L2CacheSize", "L3CacheSize"):
            if isinstance(c.get(k), (int, float)) and c[k]:
                c[k] = f"{c[k] / 1024:g} MB"
        if isinstance(c.get("MaxClockSpeed"), (int, float)):
            c["BaseClock"] = f"{c.pop('MaxClockSpeed') / 1000:g} GHz (base; turbo is higher)"
    if any(isinstance(c, dict) and c.get("Name") for c in d.get("cpu") or []):
        out.pop("cpu_brand", None)  # "Intel64 Family 6 Model 151 Stepping 5": the real name is in details.cpu
    for g in d.get("gpu") or []:
        # "1920 x 1080 x 4294967296 renk" (Windows' colour count) -> "1920 x 1080, 75 Hz"
        if isinstance(g, dict) and (m := re.match(r"\s*(\d+)\s*x\s*(\d+)", str(g.pop("VideoModeDescription", "") or ""))):
            hz = g.pop("CurrentRefreshRate", None)
            g["Resolution"] = f"{m.group(1)} x {m.group(2)}" + (f", {hz} Hz" if hz else "")


def collect(details: bool = True) -> dict:
    """Everything known about this computer; each source may be missing (no permission, no tool). details=False:
    only the fast, live part (psutil), for hardware() which adds the cached details."""
    import psutil
    vm = psutil.virtual_memory()
    out: dict = {
        "os": f"{platform.system()} {platform.release()} ({platform.version()}) {platform.machine()}",
        "hostname": platform.node(),
        "cpu_brand": platform.processor(),
        "cores": psutil.cpu_count(logical=False), "threads": psutil.cpu_count(),
        "ram_total": _gb(vm.total), "ram_free": _gb(vm.available), "ram_used_pct": vm.percent,
        "volumes": [],
    }
    for p in psutil.disk_partitions(all=False):
        try:
            u = psutil.disk_usage(p.mountpoint)
        except (OSError, PermissionError):
            continue
        out["volumes"].append({"mount": p.mountpoint, "fs": p.fstype, "total": _gb(u.total), "free": _gb(u.free)})
    try:
        from ..llm import memguard
        if v := memguard.vram():
            out["vram"] = {k: (_gb(x) if isinstance(x, int) and x > 10_000_000 else x) for k, x in v.items()}
    except Exception:  # noqa: BLE001 - optional
        pass
    if not details:
        return out
    if sys.platform == "win32":
        out["details"] = _windows()
        _label_volumes(out)
    elif sys.platform == "darwin":
        out["details"] = _mac()
    else:
        out["details"] = _linux()
    return out


def _clean(x):
    """Drops empty values and turns byte counts into GB, so the report stays short and readable."""
    if isinstance(x, dict):
        r = {}
        for k, v in x.items():
            if k in ("SerialNumber", "AdapterRAM"):  # private / capped at 4 GB by WMI (the vram entry is right)
                continue
            v = _clean(v)
            if v in (None, "", [], {}):
                continue
            if isinstance(v, str) and (m := re.fullmatch(r"/Date\((\d+)\)/", v)):
                v = time.strftime("%Y-%m-%d %H:%M", time.localtime(int(m.group(1)) / 1000))
            if k in ("Capacity", "Size", "TotalPhysicalMemory") and str(v).isdigit():
                v = _gb(v)
            r[k] = v
        return r
    if isinstance(x, list):
        return [c for c in (_clean(v) for v in x) if c not in (None, "", [], {})]
    if isinstance(x, str):
        return x.strip()
    return x


def _python_packages() -> list[str]:
    """Packages of the app's own Python (the one shell=python and pip use)."""
    from importlib import metadata
    seen: dict[str, str] = {}
    for d in metadata.distributions():
        name = (d.metadata.get("Name") or "").strip()
        if name and name.lower() not in seen:
            seen[name.lower()] = f"{name} {d.version}"
    return sorted(seen.values(), key=str.lower)


def _npm_globals() -> list[str]:
    npm = shutil.which("npm")
    if not npm:
        return []
    raw = _out([npm, "ls", "-g", "--depth=0", "--json"], 25)
    try:
        deps = (json.loads(raw) if raw.strip() else {}).get("dependencies") or {}
    except ValueError:
        return []
    return [f"{k} {v.get('version', '')}".strip() for k, v in sorted(deps.items())]


SKIP_DIRS = {"node_modules", ".git", ".venv", "venv", "dist", "build", ".next", ".expo", "__pycache__", ".session"}


def _project_manifests(root) -> list[dict]:
    """Dependency files in the working folder (2 levels deep): what this project already uses."""
    from pathlib import Path
    root = Path(root)
    out: list[dict] = []
    if not root.is_dir():
        return out

    def walk(d: Path, depth: int) -> None:
        try:
            entries = sorted(d.iterdir())
        except OSError:
            return
        for p in entries:
            if p.is_dir():
                if depth < 2 and p.name not in SKIP_DIRS and not p.name.startswith("."):
                    walk(p, depth + 1)
                continue
            rel = p.relative_to(root).as_posix()
            try:
                if p.name == "package.json":
                    j = json.loads(p.read_text(encoding="utf-8", errors="replace"))
                    out.append({"file": rel, "name": j.get("name"), "scripts": list((j.get("scripts") or {}))[:15],
                                "dependencies": list((j.get("dependencies") or {}))[:60],
                                "devDependencies": list((j.get("devDependencies") or {}))[:40],
                                "installed": (p.parent / "node_modules").is_dir()})
                elif p.name in ("requirements.txt", "pyproject.toml", "composer.json", "go.mod", "Cargo.toml", "pubspec.yaml"):
                    lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="replace").splitlines()
                             if ln.strip() and not ln.strip().startswith("#")]
                    out.append({"file": rel, "lines": lines[:40]})
            except (OSError, ValueError):
                continue

    walk(root, 0)
    return out[:12]


def _mobile_summary() -> dict | str:
    """What the app installed for Android / Kotlin apps (read from folders, no tool started). A model asked "can a
    Kotlin app be built and tested here?" ran 'kotlinc -version' and 'gradle -version', found neither on PATH and
    reported "no" - while JDK, SDK, Gradle, an emulator and Maestro were all in data/mobile."""
    from pathlib import Path
    from . import mobile
    root = mobile.sdk_root()
    gradle = mobile.gradle_bin()
    if not root.is_dir() and not gradle:
        return ("not set up yet: mobile_env action=setup installs JDK, Android SDK, Gradle, an emulator and Maestro "
                "into the app's data folder (no admin rights)")
    inv = mobile.sdk_inventory(root) if root.is_dir() else {}
    jh = mobile.java_home()
    maestro = Path.home() / ".maestro" / "bin"
    return {
        "android_sdk": str(root) if root.is_dir() else None,
        "platforms": inv.get("platforms"), "build_tools": inv.get("build_tools"),
        "emulator": inv.get("emulator"), "system_images": inv.get("system_images"),
        "avds": sorted(p.stem for p in (Path.home() / ".android" / "avd").glob("*.ini")),
        "gradle": gradle, "jdk": str(jh) if jh else None, "maestro": maestro.is_dir(),
        "kotlin": f"through Gradle: the Kotlin Gradle plugin (verified set: AGP {mobile.COMPAT['36']['agp']}, Kotlin "
                  f"{mobile.COMPAT['36']['kotlin']}, Gradle {mobile.COMPAT['36']['gradle']}); a standalone kotlinc is not "
                  "needed for an Android app",
        "note": "These live in the app's data folder, not on the system PATH: the run tool adds them (gradle, adb, "
                "emulator, sdkmanager, avdmanager, maestro work in run commands; ANDROID_HOME and JAVA_HOME are set). "
                "mobile_env action=status gives every path, the verified version sets and the running devices."}


def environment(work_root=None, mobile: bool = True, query: str = "") -> dict:
    """The software side of this computer and of the app, so a model never has to guess: where it works, which
    runtimes / CLIs / packages exist, which MCP servers, web search engines, media services, skills, agents and
    commands the app has, and how to get a project from GitHub."""
    from ..config import DATA_DIR, ROOT, load_settings
    from .. import hostinfo
    env: dict = {}
    host = hostinfo.info()
    from ..agents.prompts import APP_REPO, APP_VERSION
    env["app"] = {"name": "AI IQ 300", "version": APP_VERSION, "repo": APP_REPO,
                  "app_folder": str(ROOT), "data_folder": str(DATA_DIR), "app_python": sys.executable,
                  "python_version": platform.python_version(),
                  "pip_rule": "pip install always goes into this app Python (.venv); a project's own venv uses its own pip"}
    if work_root:
        env["working_folder"] = {"path": str(work_root), "note": "relative paths of write_file / read_file / run are "
                                 "resolved here; this is the folder of this chat / project"}
        if manifests := _project_manifests(work_root):
            env["working_folder"]["manifests"] = manifests
    env["shells"] = host.get("shells") or {}
    env["cli_tools_on_path"] = host.get("tools") or {}
    try:  # 2026-12-15: the JDK 21 setup installs lives in the app's data folder, so only the system's Java 8 showed
        # and a model reported "Java 1.8" although every run command gets the app's JDK
        from . import mobile as _mob
        if jh := _mob.java_home():
            rel = (jh / "release").read_text(encoding="utf-8", errors="replace") if (jh / "release").is_file() else ""
            ver = (re.search(r'JAVA_VERSION="([^"]+)"', rel) or [None, "?"])[1]
            env["app_toolchain"] = {"jdk": {"version": ver, "home": str(jh), "note": (
                "installed by this app's setup; every run command has it (JAVA_HOME, and first on the PATH when the "
                "system's java has no javac). The system PATH's java may be an older runtime.")}}
            if g := _mob.gradle_bin():
                env["app_toolchain"]["gradle"] = {"path": str(g)}
            if _mob.sdk_root().is_dir():
                env["app_toolchain"]["android_sdk"] = {"path": str(_mob.sdk_root())}
    except Exception:  # noqa: BLE001 - optional
        pass
    # The whole package list (~6K characters) and every MCP tool went to the model on every call (P2-14,
    # 2026-12-09): a count and a few names by default, the matching ones with query=.
    q = (query or "").strip().lower()
    try:
        pkgs = _cached("pip", SW_TTL, _python_packages)
        env["python_packages"] = ({"query": q, "matching": [p for p in pkgs if q in p.lower()] or "none"} if q else
                                  {"count": len(pkgs), "note": "software_info query=<name> lists the matching packages"})
    except Exception:  # noqa: BLE001 - optional
        pass
    if g := _cached("npm", SW_TTL, _npm_globals):
        env["npm_global_packages"] = g
    try:  # MCP servers connected in Settings > MCP and the tools each one offers
        from .. import mcp_client
        def _tools(k, names):
            if q and (q == k.lower() or q in ("mcp", "all")):
                return names
            if q:
                return [n for n in names if q in n.lower()]
            return {"count": len(names), "first": names[:8]}
        env["mcp_servers"] = {k: {"enabled": v["enabled"], "running": v["running"], "error": v["error"],
                                  "tools": _tools(k, [t["name"] for t in v["tools"]])}
                              for k, v in mcp_client.status().items()} or "none connected (mcp_search finds one, mcp_add connects it)"
    except Exception:  # noqa: BLE001
        pass
    try:  # Android / Kotlin: the app keeps this toolchain in its data folder, not on the system PATH
        env["android_kotlin_toolchain"] = _mobile_summary() if mobile else "see mobile_info"
    except Exception:  # noqa: BLE001 - optional
        pass
    try:  # web research: the configured search APIs first, then the free engines, then the real browser
        from . import web
        cfg = load_settings().get("search", {})
        off = set(cfg.get("disabled") or [])
        apis = [n for n, _ in web.api_engines("x")]
        env["web_search"] = {
            "api_engines_with_keys": apis or "none (add keys in Settings > Web research)",
            "free_engines": [e for e in ["duckduckgo", "bing", "wikipedia", "wikidata",
                                         *(f"ddgs-{b}" for b in web.DDGS_BACKENDS)] if e not in off],
            "browser_fallback": "browser-duckduckgo / browser-bing / browser-brave when plain requests are blocked",
            "disabled": sorted(off),
            "tools": "web_search (fast results), research (search + read several pages), fetch_url (one page / file / "
                     "API), web_screenshot, browser_* (act in a real page)"}
    except Exception:  # noqa: BLE001
        pass
    try:  # image / stock photo services that are usable right now (a key, quota left)
        from . import services
        env["media_services"] = {"stock_photos": services.usable("stock"), "image_generation": services.usable("image")}
    except Exception:  # noqa: BLE001
        pass
    env["github"] = {
        "gh_cli": host.get("tools", {}).get("gh") or "not installed (winget install GitHub.cli / brew install gh)",
        "git": host.get("tools", {}).get("git") or "not installed",
        "find": "web_search 'site:github.com <topic>' or fetch_url https://api.github.com/search/repositories?q=<words>"
                "&sort=stars (JSON: full_name, description, stargazers_count, html_url)",
        "download": "git clone https://github.com/<owner>/<repo> (run), or without git: fetch_url "
                    "https://github.com/<owner>/<repo>/archive/refs/heads/<branch>.zip save=<file>.zip, then unzip; "
                    "never read a repository file by file",
        "read_one_file": "fetch_url https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>"}
    try:  # what the user can invoke: /skills, @agents
        from ..agents import catalog
        # Names only (they say the purpose) unless asked with query=: the 41 titles were ~1.5K tokens of every
        # software_info answer, re-read on a CPU at each later turn (2026-12-09).
        if query:
            env["skills"] = {k: v.get("title", "") for k, v in catalog.skills().items()}
            env["agents"] = {k: v.get("title", "") for k, v in catalog.agents().items()}
        else:
            env["skills"] = ", ".join(catalog.skills())
            env["agents"] = ", ".join(catalog.agents())
        env["commands"] = "/<skill> runs a skill, @<agent> adds an agent; the use_skill tool loads a skill's instructions"
    except Exception:  # noqa: BLE001
        pass
    try:  # model providers that are switched on, and the chosen model
        s = load_settings()
        env["models"] = {"active": s.get("active_model"),
                         "providers_on": [p for p, c in s.get("providers", {}).items() if c.get("enabled")]}
    except Exception:  # noqa: BLE001
        pass
    env["counts"] = app_counts()
    return env


def app_counts() -> dict:
    """The real numbers of skills, agents, MCP servers and MCP tools (the tool lists above are cut at 40 per server:
    counting them gave wrong totals). P1-12, 2026-12-09: a report said "29 skill, 11 ajan" from a cut list."""
    out = {}
    try:
        from ..agents import catalog
        out["skills"], out["agents"] = len(catalog.skills()), len(catalog.agents())
    except Exception:  # noqa: BLE001
        pass
    try:
        from .. import mcp_client
        st = mcp_client.status()
        out["mcp_servers"] = len(st)
        out["mcp_servers_running"] = sum(1 for v in st.values() if v.get("running"))
        out["mcp_tools"] = sum(len(v.get("tools") or []) for v in st.values())
    except Exception:  # noqa: BLE001
        pass
    return out


_COUNT_WORDS = {
    "skills": r"skill|beceri|yetenek paketi",
    "agents": r"ajan|agent",
    "mcp_servers": r"mcp(?:\s*-?\s*)(?:sunucu|server)\w*|mcp\b(?!\s*(?:ara[çc]|tool))",
    "mcp_tools": r"mcp\s*(?:ara[çc]\w*|tool\w*)",
}


def count_claims(text: str, counts: dict) -> list[str]:
    """'N skill / N ajan / N MCP' in a text that differ from the real counts: '29 skills (real: 30)'."""
    out = []
    for key, words in _COUNT_WORDS.items():
        real = counts.get(key)
        if real is None:
            continue
        allowed = {real} | ({counts["mcp_servers_running"]} if key == "mcp_servers" and "mcp_servers_running" in counts
                            else set())
        for m in re.finditer(rf"(?<![\d.,])(\d{{1,4}})\s*(?:adet\s+|tane\s+)?(?:{words})", text or "", re.I):
            n = int(m.group(1))
            # a total, not a part ("2 skill ile yapılır"): only numbers near the real total are claims about it
            if n not in allowed and n >= max(2, real // 2):
                out.append(f"'{m.group(0).strip()}' (real: {real})")
    return list(dict.fromkeys(out))


def now_info() -> dict:
    """The computer's current date and time (local clock and time zone), so a model never guesses today's date."""
    import datetime as _dt
    now = _dt.datetime.now().astimezone()
    days_tr = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
    months_tr = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    try:
        from ..hostinfo import clean_text
    except ImportError:  # an app started before an update (the old module is still loaded): the text as it is
        clean_text = lambda s: s  # noqa: E731
    return {"date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H:%M:%S"), "weekday": clean_text(now.strftime("%A")),
            "day": now.day, "month": now.month, "month_name": clean_text(now.strftime("%B")), "year": now.year,
            "timezone": clean_text(now.tzname() or ""), "utc_offset": now.strftime("%z"), "iso": now.isoformat(timespec="seconds"),
            "tr": f"{now.day} {months_tr[now.month - 1]} {now.year} {days_tr[now.weekday()]}, {now.strftime('%H:%M')}"}


# --- cache -------------------------------------------------------------------------------------------------
# The full hardware query (PowerShell CIM: CPU, GPU, RAM modules, board, BIOS, disks, network, monitors) took 3-7 s
# on every call, and the package lists ~1 s more. Hardware does not change while the app runs: it is read once in
# the background at start-up and kept; only the live values (free RAM, free disk space, VRAM use) are read anew.
import threading
import time as _time

HW_TTL = 1800  # s
SW_TTL = 600
_cache: dict[str, tuple[float, object]] = {}
_lock = threading.Lock()


def _cached(key: str, ttl: float, make):
    with _lock:
        hit = _cache.get(key)
    if hit and _time.time() - hit[0] < ttl:
        return hit[1]
    val = make()
    with _lock:
        _cache[key] = (_time.time(), val)
    return val


def _details() -> dict:
    if sys.platform == "win32":
        return _windows()
    return _mac() if sys.platform == "darwin" else _linux()


def hardware(live_only: bool = False) -> dict:
    """collect() with the slow, fixed part (details) from the cache."""
    import copy
    out = collect(details=False)
    out["details"] = copy.deepcopy(_cached("details", HW_TTL, _details))
    if sys.platform == "win32":
        _label_volumes(out)
    return out


def warm() -> None:
    """Read the slow parts once in the background (at app start), so the first system_info call is instant."""
    def go():
        try:
            _cached("details", HW_TTL, _details)
            _cached("pip", SW_TTL, _python_packages)
            _cached("npm", SW_TTL, _npm_globals)
        except Exception:  # noqa: BLE001 - a warm-up must never break the app
            pass
    threading.Thread(target=go, name="sysinfo-warm", daemon=True).start()


def summary(work_root=None) -> dict:
    """The quick overview (no slow query when the cache is warm): OS, CPU, RAM, GPU/VRAM, drives with their disk
    type, the app (name, version, repo, folders, model). Enough for most questions; the details are in the other
    tools."""
    hw = hardware()
    d = hw.get("details") or {}
    cpu = (d.get("cpu") or [{}])[0] if isinstance(d.get("cpu"), list) else {}
    osd = d.get("os") or {}
    from ..config import DATA_DIR, ROOT, load_settings
    from ..agents.prompts import APP_REPO, APP_VERSION
    s = load_settings()
    return {
        "os": osd.get("Caption") and f"{osd.get('Caption')} {osd.get('Version', '')} ({osd.get('OSArchitecture', '')})" or hw.get("os"),
        "computer": hw.get("hostname"),
        "cpu": cpu.get("Name") or hw.get("cpu_brand"),
        "cores_threads": f"{hw.get('cores')} / {hw.get('threads')}",
        "ram": f"{hw.get('ram_total')} total, {hw.get('ram_free')} free",
        "gpu": [g.get("Name") for g in d.get("gpu") or [] if isinstance(g, dict)] or d.get("gpu"),
        "vram": hw.get("vram"),
        "drives": hw.get("volumes"),
        "app": {"name": "AI IQ 300", "version": APP_VERSION, "repo": APP_REPO, "app_folder": str(ROOT),
                "data_folder": str(DATA_DIR), "working_folder": str(work_root) if work_root else None,
                "active_model": s.get("active_model")},
        "more": "hardware_info: every hardware detail (RAM modules, board, BIOS, disks, network, monitors) | "
                "software_info: CLIs, packages, MCP servers, search engines, skills, agents | mobile_info: the "
                "Android / Kotlin / iOS toolchain",
    }


def report(part: str = "summary", work_root=None, query: str = "") -> str:
    """One JSON answer; the overview, `all` and the date question start with `now` (date, time, weekday, time zone).
    The detail parts leave it out: four tools called together repeated the same ~150-token block four times
    (2026-12-09), and the date is in the system prompt anyway."""
    part = (part or "summary").lower().strip()
    detail = part in ("hardware", "hardware-extra", "hw", "donanım", "software", "sw", "environment", "env", "yazılım",
                      "mobile", "android", "ios", "mobil")
    data: dict = {} if detail else {"now": now_info()}
    if part in ("now", "date", "time", "tarih", "saat"):
        return json.dumps(data, ensure_ascii=False, indent=1)
    if part == "hardware-extra":  # after system_info: only what the overview does not hold
        hw = _clean(hardware())
        for k in ("os", "hostname", "cores", "threads", "ram_total", "ram_free", "ram_used_pct", "volumes", "vram"):
            hw.pop(k, None)
        data["hardware"] = {**hw, "overview": "OS, CPU cores, RAM totals, drives and VRAM: in the system_info result above"}
    elif part in ("hardware", "hw", "donanım"):
        data["hardware"] = _clean(hardware())
    elif part in ("software", "sw", "environment", "env", "yazılım"):
        data["software"] = environment(work_root, mobile=False, query=query)
    elif part in ("mobile", "android", "ios", "mobil"):
        data["mobile"] = _mobile_summary()
    elif part in ("all", "full", "tümü", "hepsi"):
        data["hardware"] = _clean(hardware())
        data["software"] = environment(work_root)
    else:
        data["system"] = summary(work_root)
    return json.dumps(data, ensure_ascii=False, indent=1, default=str)[:30000]


if __name__ == "__main__":  # manual check
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    print(report())
