"""Mobile app test environment (Android emulator, iOS simulator on macOS, Maestro UI flows), user-level installs only.

- status: what is there (Java, Android SDK: adb / emulator / AVDs, Flutter, Node/Expo, Maestro, Xcode simctl).
- setup: Android command-line tools -> platform-tools, emulator, one system image and an AVD, plus Maestro, into
  data/mobile/ (no admin rights; several GB, 5-20 minutes once). Java 17+ is needed (winget / brew / apt hint).
- start: boots the AVD headless-capable and waits until Android reports boot completed.
- install / launch / screenshot / flow: adb install, monkey launch, screencap, `maestro test flow.yaml`.
iOS: only on macOS with Xcode (`xcrun simctl`); Maestro drives iOS simulators too (tools/ios.py).
"""
from __future__ import annotations

import asyncio
import logging
import os
import platform
import re
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import httpx

from .. import aside, find_tools, tool_homes
from ..config import DATA_DIR
from ..connections import _kill_tree

ROOT = DATA_DIR / "mobile"
SDK = ROOT / "android-sdk"
log = logging.getLogger("aiiq.mobile")
AVD_NAME = "aiiq_pixel"
API = "36"  # compileSdk 36 (Android 16): the newest stable level, verified with AGP 8.11.1 (see COMPAT)
BUILD_TOOLS = "36.0.0"
IMAGE = f"system-images;android-{API};google_apis;" + ("arm64-v8a" if platform.machine().lower() in ("arm64", "aarch64") else "x86_64")
CMDLINE = {  # Google's command-line tools (sdkmanager / avdmanager)
    "win32": "https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip",
    "darwin": "https://dl.google.com/android/repository/commandlinetools-mac-11076708_latest.zip",
    "linux": "https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip",
}
EXE = ".exe" if sys.platform == "win32" else ""
BAT = ".bat" if sys.platform == "win32" else ""


PATHS_FILE = ROOT / "paths.json"  # the SDK / JDK / Gradle the installer found on this machine (used before searching)

# Rough download sizes (MB): the weights of the setup phases, so one overall bar moves at the real pace
PKG_MB = {"platform-tools": 10, "emulator": 300, "platforms": 70, "build-tools": 60, "system-images": 1600, "ndk": 750, "cmake": 15}


def _mb(n: float) -> str:
    return f"{n / 1e6:.0f} MB" if n < 1e9 else f"{n / 1e9:.2f} GB"


class Meter:
    """The overall progress of setup(): phases with weights (about their download size); each phase reports its own
    0..1 and a detail line. cb(fraction 0..1, detail) - the installer draws it as one bar with an ETA."""

    def __init__(self, cb, phases: dict[str, float]) -> None:
        self.cb, self.w = cb, {k: v for k, v in phases.items() if v}
        self.total = sum(self.w.values()) or 1.0
        self.done, self.cur, self.last = 0.0, None, -1.0

    def start(self, phase: str, detail: str = "") -> None:
        if self.cur:
            self.done += self.w.get(self.cur, 0)
        self.cur = phase
        self.emit(0.0, detail)

    def emit(self, frac: float, detail: str = "") -> None:
        if not self.cb:
            return
        overall = (self.done + self.w.get(self.cur, 0) * max(0.0, min(1.0, frac))) / self.total
        self.cb(min(1.0, overall), detail)

    def finish(self, detail: str = "") -> None:
        if self.cur:
            self.done += self.w.get(self.cur, 0)
            self.cur = None
        if self.cb:
            self.cb(1.0, detail)


async def _fetch(url: str, path: Path, on=None, label: str = "") -> None:
    """Downloads with live progress: on(fraction, 'label · 45 MB / 190 MB')."""
    async with httpx.AsyncClient(follow_redirects=True, timeout=httpx.Timeout(30, read=300)) as c:
        async with c.stream("GET", url) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length") or 0)
            got, shown = 0, 0.0
            with open(path, "wb") as f:
                async for chunk in r.aiter_bytes(1 << 16):
                    f.write(chunk)
                    got += len(chunk)
                    if on and (got - shown > 2e6 or (total and got >= total)):
                        shown = got
                        on(got / total if total else 0.0,
                           f"{label} · {_mb(got)}" + (f" / {_mb(total)}" if total else ""))


async def _run_live(*argv: str, on_line, timeout: float = 3600, stdin: str | None = None) -> tuple[int, str]:
    """Like _run, but every output line (and every '\\r' progress redraw of sdkmanager) goes to on_line at once."""
    e = env()
    e.setdefault("JAVA_OPTS", "-Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8")
    p = await asyncio.create_subprocess_exec(*argv, env=e, stdin=asyncio.subprocess.PIPE if stdin else None,
                                             stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    if stdin:
        p.stdin.write(stdin.encode())
        await p.stdin.drain()
        p.stdin.close()
    tail, buf = [], ""

    async def pump() -> None:
        nonlocal buf
        while True:
            chunk = await p.stdout.read(4096)
            if not chunk:
                break
            buf += chunk.decode("utf-8", "replace")
            *parts, buf = re.split(r"[\r\n]", buf)
            for part in parts:
                if part.strip():
                    tail.append(part)
                    del tail[:-60]
                    on_line(part.strip())
    try:
        await asyncio.wait_for(asyncio.gather(pump(), p.wait()), timeout)
    except asyncio.TimeoutError:
        p.kill()
        return -1, "timed out"
    return p.returncode or 0, "\n".join(tail)[-4000:]


SDK_LINE = re.compile(r"(\d{1,3})%\s+(Downloading|Unzipping|Installing|Computing|Loading|Fetch\w*)?\s*(.*)", re.I)


def _pkg_of(text: str, wanted: list[str]) -> str | None:
    """Which wanted package a sdkmanager progress line is about (by the file / package name it prints)."""
    t = text.lower()
    keys = [("system-images", ("sys-img", "x86_64-", "arm64-v8a-", "system-images", "system image")),
            ("emulator", ("emulator",)), ("platform-tools", ("platform-tools",)),
            ("build-tools", ("build-tools", "build_tools")), ("platforms", ("platform-", "android sdk platform"))]
    for pkg, words in keys:
        if any(w in t for w in words) and any(x.startswith(pkg) for x in wanted):
            return pkg
    return None


def sdk_progress(wanted: list[str], on) -> callable:
    """A line handler for sdkmanager: the overall 0..1 over the wanted packages (weighted by size) and a detail."""
    sizes = {p.split(";")[0]: PKG_MB.get(p.split(";")[0], 50) for p in wanted} or {"all": 100}
    total = sum(sizes.values())
    state = {"done": set(), "cur": None, "pct": 0.0}

    def handle(line: str) -> None:
        m = SDK_LINE.search(line)
        pkg = _pkg_of(line, wanted) or state["cur"]
        if pkg and pkg != state["cur"]:
            if state["cur"]:
                state["done"].add(state["cur"])
            state["cur"], state["pct"] = pkg, 0.0
        if m:
            pct = int(m.group(1)) / 100
            phase = (m.group(2) or "").lower()
            state["pct"] = max(state["pct"], 0.8 * pct if phase.startswith("download") else
                               0.8 + 0.2 * pct if phase.startswith(("unzip", "install")) else state["pct"])
        done = sum(sizes.get(p, 0) for p in state["done"])
        cur = sizes.get(state["cur"], 0) * state["pct"] if state["cur"] else 0
        what = (m.group(3).strip(" .") if m and m.group(3) else line)[:70]
        on((done + cur) / total, f"{state['cur'] or 'sdkmanager'} · {int(state['pct'] * 100)}% · {what}")
    return handle


def _saved(key: str) -> Path | None:
    try:
        import json
        v = json.loads(PATHS_FILE.read_text(encoding="utf-8")).get(key)
        return Path(v) if isinstance(v, str) and v and Path(v).exists() else None
    except (OSError, ValueError):
        return None


def save_paths(**paths) -> None:
    import json
    try:
        old = json.loads(PATHS_FILE.read_text(encoding="utf-8")) if PATHS_FILE.exists() else {}
    except (OSError, ValueError):
        old = {}
    old.update({k: str(v) for k, v in paths.items() if v})
    ROOT.mkdir(parents=True, exist_ok=True)
    PATHS_FILE.write_text(json.dumps(old | _lists(), indent=1), encoding="utf-8")


def gradles() -> dict[str, str]:
    """Every Gradle on this computer, newest first: {"9.6.0": path, "8.13": path}."""
    out = {}
    for g in [*GRADLE_DIR.glob(f"gradle-*/bin/gradle{BAT}"), *find_tools.gradles()]:
        if m := re.fullmatch(r"gradle-([\d.]+)", Path(g).parents[1].name):
            out.setdefault(m[1], str(g))
    return dict(sorted(out.items(), key=lambda x: [int(n) for n in x[0].split(".") if n], reverse=True))


def level_facts(root: Path | None = None) -> dict[str, dict]:
    """Every Android level in the SDK with what a project of it needs: target SDK, platforms, build tools, Gradle and its path."""
    root = root or sdk_root()
    on = set(enabled_levels(root))
    out = {}
    for api in installed_levels(root):
        c = COMPAT.get(api) or {}
        g = c.get("gradle") or ""
        out[api] = {"target_sdk": int(api), "platforms": [p for p in _ls(root / "platforms") if _level_of(p) == api],
                    "build_tools": [b for b in _ls(root / "build-tools") if _level_of(b) == api], "agp": c.get("agp"), "gradle": g or None,
                    "gradle_path": str(cached_gradle(g) or "") or None if g else None, "jdk": c.get("jdk"), "on": api in on}
    return out


def _lists() -> dict:
    return {"gradles": gradles(), "levels": level_facts()}


def renew_paths(homes: dict[str, str]) -> None:
    """paths.json entries whose folder is gone get what was found now, or go; the lists of Gradles and levels are written anew."""
    import json
    try:
        old = json.loads(PATHS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    now = {"sdk": homes.get("AIQ_ANDROID_HOME"), "jdk": homes.get("AIQ_JAVA_HOME"), "gradle": gradle_bin()}
    new = {k: v if v and Path(v).exists() else now.get(k) for k, v in old.items() if isinstance(v, str)}
    if (new := {k: v for k, v in new.items() if v} | _lists()) != old:
        PATHS_FILE.write_text(json.dumps(new, indent=1), encoding="utf-8")


# ---- Android levels (Settings > Modules, 2026-12-22): the user switches each installed level (36, 37...) on or off;
# the Gradle and JDK its version set (COMPAT) names follow it, and only the levels that are on reach the models
# (mobile_info, mobile_env status, the Gradle the app picks). The SDK itself is not updated to a newer level.
LEVELS_FILE = ROOT / "levels.json"


def installed_levels(root: Path | None = None) -> list[str]:
    """Major levels with a platform in the SDK: android-36 and android-37.2 -> ["37", "36"] (newest first)."""
    root = root or sdk_root()
    out = {m.group(1) for p in _ls(root / "platforms") if (m := re.fullmatch(r"android-(\d+)(?:[.-].*)?", p))}
    return sorted(out, key=int, reverse=True)


def level_switches() -> dict[str, bool]:
    try:
        import json
        d = json.loads(LEVELS_FILE.read_text(encoding="utf-8"))
        return {str(k): bool(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def set_level(api: str, on: bool) -> None:
    import json
    d = level_switches()
    d[str(api)] = bool(on)
    ROOT.mkdir(parents=True, exist_ok=True)
    LEVELS_FILE.write_text(json.dumps(d, indent=1), encoding="utf-8")
    if PATHS_FILE.is_file():
        save_paths()


def enabled_levels(root: Path | None = None) -> list[str]:
    """Installed levels the user left on (a level never switched counts as on), newest first."""
    sw = level_switches()
    return [a for a in installed_levels(root) if sw.get(a, True)]


def primary_level(root: Path | None = None) -> str | None:
    """The level new projects use: the verified one (API) when it is on, else the newest level that is on."""
    on = enabled_levels(root)
    return API if API in on else (on[0] if on else None)


def level_gradle(api: str) -> str:
    return str((COMPAT.get(api) or {}).get("gradle") or "")


def _level_of(name: str) -> str:
    """android-37.2 / 37.0.0 / system-images;android-36;... -> "37" / "37" / "36"."""
    m = re.search(r"(?:android-)?(\d+)", name)
    return m.group(1) if m else ""


def existing_sdks() -> list[Path]:
    """Android SDKs already on this machine (Android Studio's, ANDROID_HOME, the app's own), best first."""
    home = Path.home()
    cands = [Path(os.environ[k]) for k in ("ANDROID_SDK_ROOT", "ANDROID_HOME") if os.environ.get(k)]
    if (h := tool_homes.hint("AIQ_ANDROID_HOME")):
        cands.insert(0, h)
    if (s := _saved("sdk")):
        cands.insert(0, s)
    if (c := tool_homes.chosen("AIQ_ANDROID_HOME")):
        cands.insert(0, c)
    local = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
    cands += [local / "Android/Sdk", home / "AppData/Local/Android/Sdk", home / "Library/Android/sdk", home / "Android/Sdk",
              Path("C:/Android/Sdk"), Path("C:/Android/android-sdk"), find_tools.first("sdk") or SDK, SDK]
    seen, out = set(), []
    for p in cands:
        key = str(p).lower()
        if key not in seen and p.is_dir() and any((p / d).is_dir() for d in ("platform-tools", "cmdline-tools", "platforms")):
            seen.add(key)
            out.append(p)
    return out


def sdk_root() -> Path:
    found = existing_sdks()
    return found[0] if found else SDK


def java_home() -> Path | None:
    """The newest Java 17+ installed in the usual places (a just-installed JDK is not on this process's PATH yet,
    and an old Java 8 often comes first on PATH)."""
    import glob
    import re
    pats = (["C:/Program Files/Eclipse Adoptium/jdk-*", "C:/Program Files/Java/jdk-*", "C:/Program Files/Microsoft/jdk-*",
             "C:/Program Files/Zulu/zulu-*", str(Path.home() / ".jdks/*")] if sys.platform == "win32" else
            ["/Library/Java/JavaVirtualMachines/*/Contents/Home", "/usr/lib/jvm/*", "/opt/homebrew/opt/openjdk*/libexec/openjdk.jdk/Contents/Home",
             str(Path.home() / ".jdks/*")])
    pats.append(str(JDK_DIR / "jdk-*" / ("Contents/Home" if sys.platform == "darwin" else "")))  # install_java()
    if (c := tool_homes.chosen("AIQ_JAVA_HOME")) and find_tools.java_major(c) >= 17:
        return c
    if (s := _saved("jdk") or tool_homes.hint("AIQ_JAVA_HOME")) and (s / "bin" / f"java{EXE}").exists() and find_tools.java_major(s) in (0, *find_tools.JDK_FITS):
        return s
    for d in glob.glob(pats[-1]):  # the app's own first
        if find_tools.java_major(Path(d)) in find_tools.JDK_ORDER and (Path(d) / "bin" / f"java{EXE}").exists():
            return Path(d)
    if (jdk := find_tools.first("jdk")):  # 21 or 17 before a newer one: Gradle 8.13 does not run on Studio's Java 25
        return jdk
    best = None
    # Android Studio's own runtime (jbr, Java 17 / 21): a machine with Studio needs no second JDK
    for jbr in ("C:/Program Files/Android/Android Studio/jbr", str(Path.home() / "AppData/Local/Programs/Android Studio/jbr"),
                "/Applications/Android Studio.app/Contents/jbr/Contents/Home", "/opt/android-studio/jbr"):
        if (Path(jbr) / "bin" / f"java{EXE}").exists() and (Path(jbr) / "release").exists():
            m = re.search(r'JAVA_VERSION="(\d+)', (Path(jbr) / "release").read_text(errors="replace"))
            if m and int(m.group(1)) >= 17:
                best = (int(m.group(1)), Path(jbr))
    for pat in pats:
        for d in glob.glob(pat):
            m = re.search(r"(?:jdk|zulu|openjdk|temurin)[-@]?(\d+)", Path(d).name + d, re.I)
            v = int(m.group(1)) if m else 0
            if v >= 17 and (Path(d) / "bin" / f"java{EXE}").exists() and (best is None or v > best[0]):
                best = (v, Path(d))
    if best:
        return best[1]
    jh = os.environ.get("JAVA_HOME")
    return Path(jh) if jh and (Path(jh) / "bin" / f"java{EXE}").exists() else None


_CXX_SCRIPT = """// Written by AI IQ 300. It does nothing in a build that AI IQ 300 did not start (AIIQ_CXX is not set there).
// The ninja of the Android SDK's CMake opens no path over 260 characters on Windows: the C++ parts are built in a short folder.
def base = System.getenv("AIIQ_CXX")
if (base) {
    allprojects { p ->
        p.pluginManager.withPlugin("com.android.base") {
            def id = Integer.toString((p.rootDir.path + p.path).hashCode() & 0x7fffffff, 36)
            p.extensions.getByName("android").externalNativeBuild.cmake.buildStagingDirectory = new File(base, id)
        }
    }
}
"""


def _short_objects(e: dict) -> None:
    """Every React Native build in a folder as deep as this app's projects failed on Windows ("Filename longer than 260
    characters", "build.ninja still dirty after 100 tries") and the model reported that no APK can be built here
    (2026-12-25). Two causes, both answered through the environment of the build, so no project file changes: Expo SDK 58
    raises CMake's limit for object paths to 1024 (0 is Expo's own switch for CMake's own limit, with which CMake shortens
    the names), and the C++ build folders lie deep inside node_modules (a Gradle init script moves them)."""
    if os.name != "nt" or e.get("AIIQ_CXX") or not sdk_root().is_dir():
        return
    e.setdefault("ORG_GRADLE_PROJECT_expo.android.cmakeObjectPathMax", "0")
    base = min((DATA_DIR / "mobile" / "cxx", Path(e.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "aiiq-cxx"),
               key=lambda d: len(str(d)))
    script = Path(e.get("GRADLE_USER_HOME") or Path.home() / ".gradle") / "init.d" / "aiiq-short-cxx.gradle"
    try:
        if not script.is_file() or script.read_text(encoding="utf-8") != _CXX_SCRIPT:
            script.parent.mkdir(parents=True, exist_ok=True)
            script.write_text(_CXX_SCRIPT, encoding="utf-8")
        for old in base.iterdir() if base.is_dir() else ():  # what no build has used for a month
            if time.time() - max((f.stat().st_mtime for f in old.glob("*/*")), default=old.stat().st_mtime) > 30 * 86400:
                shutil.rmtree(old, ignore_errors=True)
    except OSError:
        return
    e["AIIQ_CXX"] = str(base)


def _home(e: dict, name: str, folder: Path) -> None:
    """A tool's home folder, unless the user has set one that is there."""
    if folder.is_dir() and not Path(e.get(name) or "?").is_dir():
        e[name] = str(folder)


def maestro_home() -> Path:
    return find_tools.first("maestro") or Path.home() / ".maestro"


def env() -> dict:
    root = sdk_root()
    e = dict(os.environ)
    _short_objects(e)
    e["ANDROID_SDK_ROOT"] = e["ANDROID_HOME"] = str(root)
    jh = java_home()
    if jh:
        e["JAVA_HOME"] = str(jh)
    extra = ([jh / "bin"] if jh else []) + [root / "platform-tools", root / "emulator", find_tools.cmdline(root) / "bin",
                                            maestro_home() / "bin"]
    if (g := gradle_bin()):
        extra.append(Path(g).parent)
        _home(e, "GRADLE_HOME", Path(g).parents[1])
    if (fl := flutter_bin()):
        extra.append(Path(fl).parent)
        _home(e, "FLUTTER_HOME", Path(fl).parents[1])
        _home(e, "FLUTTER_ROOT", Path(fl).parents[1])
    e["PATH"] = os.pathsep.join([*(str(p) for p in extra), e.get("PATH", "")])
    e.update(tool_homes.homes())
    _avd_env(e)
    return e


def _avd_env(e: dict) -> None:
    """The emulator and avdmanager look only in ~/.android/avd: devices kept elsewhere are named to them."""
    home = find_tools.avd_home()
    if home.is_dir() and home != Path.home() / ".android" / "avd":
        _home(e, "ANDROID_AVD_HOME", home)


def add_to_run_env(e: dict) -> None:
    """The toolchain the app keeps under data/mobile (Gradle, adb, emulator, sdkmanager, Maestro, Flutter, the JDK) on the
    PATH of every run command, AFTER the user's own PATH (their tools win; one exception: a Java runtime without
    javac on that PATH, then the JDK goes first). Without it a model ran 'gradle -version',
    got "not recognized" and reported that Gradle was missing."""
    root = sdk_root()
    jh = java_home()
    _short_objects(e)
    extra = [root / "platform-tools", root / "emulator", find_tools.cmdline(root) / "bin",
             maestro_home() / "bin", *([Path(g).parent] if (g := gradle_bin()) else []),
             # `flutter` was missing here although the app had installed it: a model wrote "no Flutter" (2026-12-25)
             *([Path(fl).parent] if (fl := flutter_bin()) else []),
             *([jh / "bin"] if jh else [])]
    key = next((k for k in e if k.upper() == "PATH"), "PATH")
    cur = e.get(key, "")
    known = {p.lower().rstrip("\\/") for p in cur.split(os.pathsep) if p}
    add = [str(p) for p in extra if p.is_dir() and str(p).lower().rstrip("\\/") not in known]
    first = []
    if jh and str(jh / "bin") in add and shutil.which("java", path=cur) and not shutil.which("javac", path=cur):
        # the user's PATH has only a Java runtime (e.g. Oracle's Java 8 JRE shim, no javac): `java X.java` and
        # Gradle need a JDK 17+, so this app's JDK goes in front (2026-12-15: a JRE 8 answered `java` first)
        add.remove(str(jh / "bin"))
        first = [str(jh / "bin")]
    if add or first:
        e[key] = os.pathsep.join([*first, cur, *add] if cur else [*first, *add])
    _home(e, "ANDROID_HOME", root)
    _home(e, "ANDROID_SDK_ROOT", root)
    if jh:
        _home(e, "JAVA_HOME", jh)
    if g:
        _home(e, "GRADLE_HOME", Path(g).parents[1])
    if fl:
        _home(e, "FLUTTER_HOME", Path(fl).parents[1])
        _home(e, "FLUTTER_ROOT", Path(fl).parents[1])
    e.update(tool_homes.homes())  # the app's own names, whatever the user's ANDROID_HOME / JAVA_HOME say
    _avd_env(e)


def _which(name: str) -> str | None:
    return shutil.which(name, path=env()["PATH"])


async def _run(*argv: str, timeout: float = 600, stdin: str | None = None, cwd: str | None = None) -> tuple[int, str]:
    e = env()
    # Java tools (Maestro, sdkmanager, Gradle's client) print UTF-8 like the rest ("Tanmsz" for "Tanımsız" before)
    e.setdefault("JAVA_OPTS", "-Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8")
    p = await asyncio.create_subprocess_exec(*argv, env=e, stdin=asyncio.subprocess.PIPE if stdin else None, cwd=cwd,
                                             stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(p.communicate(stdin.encode() if stdin else None), timeout)
    except (TimeoutError, asyncio.CancelledError) as exc:
        _kill_tree(p)  # maestro.bat, gradlew.bat: the Java behind it went on tapping on the device after a stop
        if isinstance(exc, asyncio.CancelledError):
            raise
        try:
            await asyncio.wait_for(p.wait(), 2)
        except asyncio.TimeoutError:
            pass
        return -1, "timed out"
    # "cat /sdcard/ui.xml" is one word here: its last 4000 characters were no screen, and a failed flow never said what stood there
    limit = 2_000_000 if {a.split(" ", 1)[0] for a in argv} & {"uiautomator", "dumpsys", "cat"} else 60_000 if Path(argv[0]).name.lower().startswith("maestro") else 4000  # the steps of six flows are counted in it
    return p.returncode or 0, out.decode("utf-8", "replace")[-limit:]


GRADLE_DIR = ROOT / "gradle"
GRADLE_VERSION = "8.13"
# Version sets for compileSdk 36 / 37. 36 was BUILT here (BUILD SUCCESSFUL, installed and tested on the emulator with
# Maestro, 2026-11-20): pinning it saves the minutes models spent reading Maven metadata and second-guessing.
COMPAT = {
    "35": {"status": "verified on this app (BUILD SUCCESSFUL)",
           "agp": "8.11.1", "kotlin": "2.1.21", "gradle": "8.13", "jdk": "17 or 21", "build_tools": "35.0.0 or 36.0.0",
           "plugins": 'id("com.android.application") version "8.11.1" apply false; '
                      'id("org.jetbrains.kotlin.android") version "2.1.21" apply false',
           "notes": "compileSdk = 35, targetSdk = 35, minSdk 24; otherwise as 36. Prefer 36 unless the user or the project needs 35."},
    "36": {"status": "verified on this app (BUILD SUCCESSFUL, APK installed and tested)",
           "agp": "8.11.1", "kotlin": "2.1.21", "gradle": "8.13", "jdk": "17 or 21", "build_tools": "36.0.0 or 37.0.0",
           "plugins": 'id("com.android.application") version "8.11.1" apply false; '
                      'id("org.jetbrains.kotlin.android") version "2.1.21" apply false',
           "notes": "compileSdk = 36, targetSdk = 36, minSdk 24; set buildToolsVersion to an INSTALLED one (see "
                    "build_tools) or Gradle downloads another (33.0.1 was pulled in silently); kotlinOptions jvmTarget "
                    "= \"17\" with compileOptions VERSION_17; plain Views / AppCompat need no Compose compiler plugin. From target "
                    "35 on an app draws behind the status bar, the navigation bar and the keyboard: pad the root by the systemBars "
                    "AND ime insets on every screen, android:windowLightStatusBar true in the light theme and false in values-night "
                    "(windowLightNavigationBar only in values-v27: lint stops the build at minSdk 24)."},
    "37": {"status": "verified on this app (BUILD SUCCESSFUL with unit tests, APK installed and opened)",
           "agp": "9.5.0", "kotlin": "built into AGP 9 (no org.jetbrains.kotlin.android plugin)", "gradle": "9.6.0",
           "jdk": "17 or 21", "build_tools": "37.0.0",
           "plugins": 'id("com.android.application") version "9.5.0" apply false (nothing for Kotlin)',
           "notes": "for platform android-37.2: compileSdk { version = release(37) { minorApiLevel = 2 } }, "
                    "targetSdk = 37, buildToolsVersion \"37.0.0\", compileOptions VERSION_17; no kotlinOptions block "
                    "(built-in Kotlin follows compileOptions). Prefer compileSdk 36 unless the user needs 37."},
}
RULES = [
    "The run tool already sets ANDROID_HOME, JAVA_HOME, GRADLE_HOME, FLUTTER_HOME, and the app's own names for the same tools "
    "(AIQ_ANDROID_HOME, AIQ_JAVA_HOME, AIQ_ADB ...: right even when this computer has another Java or SDK). A build that takes "
    "the wrong one: set JAVA_HOME from AIQ_JAVA_HOME in the same command. Use the gradle from 'paths.gradle' (or a "
    "wrapper made with it: gradle wrapper --gradle-version 8.13) instead of downloading a new one per project.",
    "Screenshots: mobile_env action=screenshot path=shots/NAME.png (a PNG in the working folder). Never 'adb shell "
    "screencap -p > file' in PowerShell: the redirection breaks the binary file.",
    "Maestro: write all flows first, then mobile_env action=flow path=flows runs the whole folder in one go (by name; path=flows/x.yaml one of them) in the working folder, so '- takeScreenshot: shots/NAME' "
    "lands in shots/NAME.png there. Assert on texts the UI really shows (a NoActionBar app has no title text).",
    "UI text check without OCR: mobile_env action=adb args=\"shell uiautomator dump /sdcard/ui.xml\", then action=adb "
    "args=\"pull /sdcard/ui.xml ui.xml\" and read_file ui.xml (UTF-8).",
    "Emulator: start it once with action=start and leave it running until the task is done; it is not closed by the "
    "app. Close it only if the user asks (action=adb args=\"emu kill\").",
    "Never leave temporary files in the project (*.tmp, tmp*.txt, *.bak): write the real file directly.",
]


def _ls(d: Path) -> list[str]:
    try:
        return sorted(x.name for x in d.iterdir() if x.is_dir())
    except OSError:
        return []


def gradle_bin() -> str | None:
    """A Gradle the app installed (data/mobile/gradle/gradle-X/bin), else one on PATH / GRADLE_HOME."""
    import glob
    if (c := tool_homes.chosen("AIQ_GRADLE_HOME")) and (c / "bin" / f"gradle{BAT}").is_file():
        return str(c / "bin" / f"gradle{BAT}")
    # the Gradle of the level new projects use (primary_level: 36 -> 8.13, 37 -> 9.6.0) first: a Gradle installed for
    # another level must not replace it; else the verified one, else the newest by number (9 > 10 as text)
    found = glob.glob(str(GRADLE_DIR / "gradle-*" / "bin" / f"gradle{BAT}"))
    # the user's own Gradle folders count too: a 9.6.0 fetched for level 37 stood in for their 8.13 (2026-12-28)
    every = [*found, *(str(g) for g in find_tools.gradles())]
    if every:
        def num(p):
            return tuple(int(x) for x in re.findall(r"\d+", Path(p).parents[1].name))
        try:
            want = level_gradle(primary_level() or API) or GRADLE_VERSION
        except Exception:  # noqa: BLE001 - no SDK yet
            want = GRADLE_VERSION
        for v in (want, GRADLE_VERSION):
            pref = [p for p in every if Path(p).parents[1].name == f"gradle-{v}"]
            if pref:
                return pref[0]
        if found:
            return max(found, key=num)
    gh = tool_homes.hint("AIQ_GRADLE_HOME") or os.environ.get("GRADLE_HOME")
    if gh and (Path(gh) / "bin" / f"gradle{BAT}").exists():
        return str(Path(gh) / "bin" / f"gradle{BAT}")
    if (s := _saved("gradle")):
        return str(s)
    if (g := find_tools.first("gradle")):
        return str(g)
    return shutil.which("gradle")  # (not _which: env() asks gradle_bin for its folder)


def gradle_dir() -> Path:
    """Where a new Gradle goes: beside the ones the user keeps next to their Android SDK (<x>/gradle/gradle-8.13), else data/mobile."""
    for sdk in find_tools.sdks():
        for folder in (sdk.parent / "gradle", sdk.parent):
            if ROOT not in sdk.parents and any(folder.glob(f"gradle-*/bin/gradle{BAT}")):
                try:
                    with tempfile.TemporaryFile(dir=folder):
                        return folder
                except OSError:  # not writable for this user
                    continue
    return GRADLE_DIR


def cached_gradle(version):
    local = GRADLE_DIR / f"gradle-{version}" / "bin" / f"gradle{BAT}"
    if local.is_file():
        return local
    if (mine := next((g for g in find_tools.gradles() if g.parents[1].name == f"gradle-{version}"), None)):
        return mine
    home = Path(os.environ.get("GRADLE_USER_HOME") or Path.home() / ".gradle")
    for kind in ("bin", "all"):
        name = f"gradle-{version}-{kind}"
        for exe in (home / "wrapper/dists" / name).glob(f"*/gradle-{version}/bin/gradle{BAT}"):
            if exe.is_file() and (exe.parents[2] / (name + ".zip.ok")).is_file():
                return exe
    return None


async def install_gradle(version: str = GRADLE_VERSION, on=None) -> str:
    """Gradle X into gradle_dir() once (shared by every project), instead of a 130 MB download per chat."""
    home = gradle_dir()
    target = home / f"gradle-{version}" / "bin" / f"gradle{BAT}"
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version):
        raise ValueError("Expected a numeric Gradle version")
    if cached := cached_gradle(version):
        return str(cached)
    status = await build_status()
    if status["gradle"] == version and status["gradle_path"]:
        return status["gradle_path"]
    GRADLE_DIR.mkdir(parents=True, exist_ok=True)
    zpath = GRADLE_DIR / f"gradle-{version}-bin.zip"
    await _fetch(f"https://services.gradle.org/distributions/gradle-{version}-bin.zip", zpath,
                 (lambda f, d: on(f * 0.9, d)) if on else None, f"Gradle {version}")
    if on:
        on(0.92, f"Gradle {version} · unzipping")
    with zipfile.ZipFile(zpath) as z:
        if f"gradle-{version}/bin/gradle{BAT}" not in z.namelist():
            raise ValueError(f"Archive missing Gradle {version} launcher")
    await aside.unpack(zpath, home)
    zpath.unlink(missing_ok=True)
    if sys.platform != "win32":
        target.chmod(0o755)
    if PATHS_FILE.is_file():
        save_paths()
    return str(target)


def sdk_inventory(root: Path, fields: set[str] | None = None) -> dict:
    """Read only the requested SDK directories, without starting sdkmanager."""
    inv = {}
    for key in ("platforms", "build_tools", "cmdline_tools", "platform_tools", "emulator"):
        if fields is None or key in fields:
            path = root / key.replace("_", "-")
            inv[key] = path.is_dir() if key in ("platform_tools", "emulator") else _ls(path)
    if fields is None or "system_images" in fields:
        images = []
        for api in _ls(root / "system-images"):
            for tag in _ls(root / "system-images" / api):
                images += [f"system-images;{api};{tag};{abi}" for abi in _ls(root / "system-images" / api / tag)]
        inv["system_images"] = images
    return inv


async def build_status() -> dict:
    """Build-only status. No adb server, AVD enumeration, Gradle project evaluation or downloads."""
    e = await asyncio.to_thread(env)
    sdk = Path(e["ANDROID_HOME"])
    javac = shutil.which("javac", path=e["PATH"])
    gradle = await asyncio.to_thread(gradle_bin)

    async def version(exe, flag, pattern):
        if exe:
            try:
                code, text = await _run(exe, flag, timeout=6)
                if not code and (match := re.search(pattern, text)):
                    return match[1]
            except OSError:
                pass
        return None

    # Read the launcher of the installed distribution when possible. The configured
    # installation target and a project's wrapper may both differ from this version.
    launcher = None
    if gradle:
        lib = Path(gradle).resolve().parent.parent / "lib"
        launcher = next((p.stem.removeprefix("gradle-launcher-") for p in lib.glob("gradle-launcher-*.jar")), None)
    jdk, gradle_version = await asyncio.gather(
        version(javac, "-version", r"\bjavac\s+([\w.+-]+)"),
        version(None if launcher else gradle, "--version", r"(?m)^Gradle\s+([\w.+-]+)"))
    installed = sdk_inventory(sdk, {"platforms", "build_tools"})
    return {"jdk": jdk, "javac": javac, "JAVA_HOME": e.get("JAVA_HOME"),
            "gradle": launcher or gradle_version, "gradle_path": gradle,
            "ANDROID_HOME": str(sdk) if sdk.is_dir() else None, "flutter": flutter_bin(),
            "variables": [k for k in tool_homes.homes() if k in e], **installed,
            **({} if sdk.is_dir() else {"missing": SETUP_HINT})}


async def status() -> dict:
    root = sdk_root()
    java = _which("java")
    jv = (await _run(java, "-version", timeout=20))[1].splitlines()[0] if java else ""
    adb = _which("adb")
    emulator = _which("emulator")
    avds = []
    if emulator:
        # One AVD name per line; the emulator also prints log lines ("INFO    | ...", "WARNING | ...").
        avds = [ln.strip() for ln in (await _run(emulator, "-list-avds", timeout=30))[1].splitlines()
                if ln.strip() and "|" not in ln and " " not in ln.strip()]
    devices = []
    if adb:
        devices = [ln.split()[0] for ln in (await _run(adb, "devices", timeout=20))[1].splitlines()[1:] if "\tdevice" in ln]
    jh = java_home()
    tools = find_tools.cmdline(root) / "bin"
    inv = sdk_inventory(root)
    gradle = gradle_bin()
    from . import ios
    return {"os": sys.platform, "android_studio": [find_tools.studio_info(p) for p in find_tools.studios()], "ios": await ios.status(), "java": jv or None, "java_ok": _java_major(jv) >= 17, "sdk": str(root),
            "adb": bool(adb), "emulator": bool(emulator),
            "avds": avds, "devices": devices, "maestro": bool(_which("maestro")), "flutter": bool(_which("flutter")),
            "node": bool(_which("node")),
            "gradle": bool(gradle),
            # Every path a build or test needs, so no model has to search the disk for them (it used to, every task)
            "paths": {"ANDROID_HOME": str(root), "JAVA_HOME": str(jh) if jh else None, "java": java, "adb": adb,
                      "emulator": emulator, "gradle": gradle,
                      "sdkmanager": str(tools / f"sdkmanager{BAT}") if (tools / f"sdkmanager{BAT}").exists() else None,
                      "avdmanager": str(tools / f"avdmanager{BAT}") if (tools / f"avdmanager{BAT}").exists() else None,
                      "maestro": _which("maestro"), "avd_home": str(find_tools.avd_home()),
                      "jdk_dir": str(JDK_DIR), "gradle_dir": str(gradle_dir())},
            "installed": inv,
            # only the Android levels the user left on (Settings > Modules); "gradle" per level
            "gradles": gradles(), "levels_on": {a: f for a, f in level_facts(root).items() if f["on"]},
            "for_a_new_kotlin_project": {a: v for a, v in COMPAT.items() if a in enabled_levels(root)}, "rules": RULES,
            "hint": (None if _java_major(jv) >= 17 else JAVA_HINT) or (
                None if gradle else "No Gradle yet: mobile_env action=gradle installs Gradle 8.13 once for all projects.")}


JAVA_HINT = ("Java 17+ is needed (the Android tools and Maestro refuse older ones): call mobile_env action=java - a "
             "portable Temurin 17 into the app's data folder, no installer, no admin, no MSI lock (winget / MSI often "
             "fails with 1618 'another installation is in progress'); setup does it by itself. If the user did not "
             "ask for an emulator / APK test, test the app in the browser first")
JDK_DIR = ROOT / "jdk"


async def install_java(major: int = 17, on=None) -> str:
    """A portable JDK (Eclipse Temurin, Adoptium API) unpacked into data/mobile/jdk: no MSI, no admin, works while
    another installer holds the Windows Installer lock. java_home() finds it."""
    if (jh := java_home()) and _java_major((await _run(str(jh / "bin" / f"java{EXE}"), "-version", timeout=20))[1]) in find_tools.JDK_FITS:
        return str(jh)
    osname = {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux")
    arch = "aarch64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    url = f"https://api.adoptium.net/v3/binary/latest/{major}/ga/{osname}/{arch}/jdk/hotspot/normal/eclipse"
    JDK_DIR.mkdir(parents=True, exist_ok=True)
    archive = JDK_DIR / ("jdk.zip" if osname == "windows" else "jdk.tar.gz")
    await _fetch(url, archive, (lambda f, d: on(f * 0.9, d)) if on else None, f"JDK {major}")
    if on:
        on(0.92, f"JDK {major} · unzipping")
    await aside.unpack(archive, JDK_DIR)
    archive.unlink(missing_ok=True)
    jh = java_home()
    if not jh:
        raise RuntimeError("the portable JDK was unpacked but no bin/java was found in " + str(JDK_DIR))
    return str(jh)


def _java_major(version_line: str) -> int:
    import re
    m = re.search(r'version "(\d+)(?:\.(\d+))?', version_line or "")
    if not m:
        return 0
    major = int(m.group(1))
    return int(m.group(2) or 0) if major == 1 else major  # "1.8.0" is Java 8


MOBILE_PARTS = ("sdk", "emulator", "maestro", "flutter")
FLUTTER_DIR = ROOT / "flutter"


# "ANDROID_HOME: -" alone was read as "no APK can be built here": the model looked in winget, gave up and called the app done
SETUP_HINT = ("the Android SDK is not installed yet, and that is no reason to stop: mobile_env action=setup installs the SDK, an emulator, "
              "Maestro, Flutter and Gradle into the app's own folder (no admin rights, several GB, 10-30 minutes; it asks the user "
              "when the mode wants that). Then build and test")


def flutter_bin() -> str | None:
    """The Flutter the app installed (data/mobile/flutter/bin), else the user's (FLUTTER_HOME / FLUTTER_ROOT, PATH)."""
    name = "flutter.bat" if sys.platform == "win32" else "flutter"
    for base in (*([c] if (c := tool_homes.chosen("AIQ_FLUTTER_HOME")) else []), FLUTTER_DIR, *([h] if (h := tool_homes.hint("AIQ_FLUTTER_HOME")) else []), *(Path(os.environ[k]) for k in ("FLUTTER_HOME", "FLUTTER_ROOT") if os.environ.get(k))):
        if (base / "bin" / name).is_file():
            return str(base / "bin" / name)
    if (mine := find_tools.first("flutter")):
        return str(mine)
    return shutil.which("flutter", path=os.environ.get("PATH", ""))


def flutter_needs() -> list[str]:
    """The SDK packages this Flutter builds with and the SDK does not have yet, read from Flutter's own files. Its NDK came with
    the first build of an app: six minutes without a word in the middle of a task (2026-12-25)."""
    import re
    root, fl = sdk_root(), flutter_bin()
    if not fl or not root.is_dir():
        return []
    try:
        text = (Path(fl).parents[1] / "packages/flutter_tools/lib/src/android/gradle_utils.dart").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    want = {}
    if m := re.search(r"\bndkVersion = '([\d.]+)'", text):
        want[f"ndk;{m.group(1)}"] = root / "ndk" / m.group(1) / "source.properties"
        want["cmake;3.22.1"] = root / "cmake" / "3.22.1" / "source.properties"
    if m := re.search(r"\bcompileSdkVersionInt = (\d+)", text):
        want[f"platforms;android-{m.group(1)}"] = root / "platforms" / f"android-{m.group(1)}" / "android.jar"
    return [k for k, there in want.items() if not there.is_file()]


async def flutter_parts(on=None) -> str:
    """Those packages, installed; what went wrong, else "". Without them the first build still fetches them itself."""
    need = await asyncio.to_thread(flutter_needs)
    sdkm = find_tools.cmdline(sdk_root()) / "bin" / f"sdkmanager{BAT}"
    if not need or not sdkm.is_file():
        return ""
    code, out = await _run_live(str(sdkm), f"--sdk_root={sdk_root()}", *need, timeout=3600, stdin="y\n" * 10,
                                on_line=sdk_progress(need, on or (lambda _f, _d: None)))
    return out[-400:] if code else ""


async def install_flutter(on=None) -> str:
    """Flutter SDK, stable channel, from Google's release list for this OS and processor, checked against the SHA-256
    it publishes; unpacked into data/mobile/flutter (no admin). It uses the app's Android SDK and JDK."""
    import hashlib
    osname = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    async with httpx.AsyncClient(follow_redirects=True, timeout=60) as c:
        rel = (await c.get(f"https://storage.googleapis.com/flutter_infra_release/releases/releases_{osname}.json")).json()
    arm = platform.machine().lower() in ("arm64", "aarch64")
    stable = [r for r in rel["releases"] if r["hash"] == rel["current_release"]["stable"]]
    pick = next((r for r in stable if (r.get("dart_sdk_arch") == "arm64") == arm), stable[0])
    ROOT.mkdir(parents=True, exist_ok=True)
    archive = ROOT / Path(pick["archive"]).name
    await _fetch(f"{rel['base_url']}/{pick['archive']}", archive, (lambda f, d: on(f * 0.85, d)) if on else None,
                 f"Flutter {pick['version']}")
    sha = hashlib.sha256()
    with open(archive, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            sha.update(chunk)
    if sha.hexdigest() != pick["sha256"]:
        archive.unlink(missing_ok=True)
        raise RuntimeError("Flutter download does not match its published SHA-256")
    if on:
        on(0.9, f"Flutter {pick['version']} · unpacking")
    tmp = ROOT / "_flutter_tmp"
    await aside.remove(tmp)
    await aside.unpack(archive, tmp)
    await aside.remove(FLUTTER_DIR)
    (tmp / "flutter").rename(FLUTTER_DIR)
    await aside.remove(tmp)
    archive.unlink(missing_ok=True)
    if sys.platform != "win32":
        for x in (FLUTTER_DIR / "bin").iterdir():
            if x.is_file():
                x.chmod(0o755)
    fl = flutter_bin()
    await _run(fl, "config", "--no-analytics", timeout=300)
    await _run(fl, "config", f"--android-sdk={sdk_root()}", timeout=300)
    if (jh := java_home()):
        await _run(fl, "config", f"--jdk-dir={jh}", timeout=300)
    await _run(fl, "precache", "--android", timeout=1800)  # the Android engine once, not at the first build
    return fl


async def _cmdline_tools(tools: Path, on) -> None:
    """Google's command-line tools (sdkmanager, avdmanager) into tools = <sdk>/cmdline-tools/latest."""
    url = CMDLINE["win32" if sys.platform == "win32" else "darwin" if sys.platform == "darwin" else "linux"]
    ROOT.mkdir(parents=True, exist_ok=True)
    zpath = ROOT / "cmdline-tools.zip"
    await _fetch(url, zpath, lambda f, d: on(f * 0.9, d), "Android command-line tools")
    on(0.93, "Android command-line tools · unzipping")
    tmp = tools.parent / "_tmp"
    await aside.remove(tmp)
    await aside.unpack(zpath, tmp)
    await aside.remove(tools)
    (tmp / "cmdline-tools").rename(tools)
    await aside.remove(tmp)
    zpath.unlink(missing_ok=True)
    if sys.platform != "win32":
        for x in (tools / "bin").iterdir():
            x.chmod(0o755)


async def install_level(api: str, on=None) -> str:
    """One Android level (Settings > Modules switch) with everything it needs: a JDK and the SDK tools when this
    computer has none, the newest stable platform and build tools of that level, platform-tools. on(0..1, detail)."""
    on = on or (lambda f, d="": None)
    sdk = sdk_root()
    sdk.mkdir(parents=True, exist_ok=True)
    jh = java_home()
    if not jh or find_tools.java_major(jh) > max(find_tools.JDK_FITS):  # only Studio's Java 25 here: Gradle 8.13 needs an older one
        jh = Path(await install_java(21, on=lambda f, d="": on(f * 0.2, d)))
    tools = find_tools.cmdline(sdk)
    if not (tools / "bin" / f"sdkmanager{BAT}").exists():
        await _cmdline_tools(tools, lambda f, d="": on(0.2 + f * 0.25, d))
    save_paths(sdk=sdk, jdk=jh)
    sdkm = str(tools / "bin" / f"sdkmanager{BAT}")
    on(0.46, "sdkmanager")
    await _run(sdkm, f"--sdk_root={sdk}", "--licenses", timeout=300, stdin="y\n" * 30)
    names: set[str] = set()  # line by line: the list is long and _run keeps only the end of an output
    code, out = await _run_live(sdkm, f"--sdk_root={sdk}", "--list", timeout=300,
                                on_line=lambda ln: names.add(ln.split("|")[0].strip()) if "|" in ln else None)
    key = lambda p: tuple(int(x) for x in re.findall(r"\d+", p))  # noqa: E731
    plats = sorted((p for p in names if re.fullmatch(rf"platforms;android-{api}(?:\.\d+)?", p)), key=key)
    tools_ = sorted((p for p in names if re.fullmatch(rf"build-tools;{api}\.\d+\.\d+", p)), key=key)
    if not plats:
        raise RuntimeError(f"Android {api}: no stable platform in Google's list" + ("" if not code else f" ({out[-300:]})"))
    want = [plats[-1], *tools_[-1:], *([] if (sdk / "platform-tools").is_dir() else ["platform-tools"])]
    code, out = await _run_live(sdkm, f"--sdk_root={sdk}", *want, timeout=3600, stdin="y\n" * 10,
                                on_line=sdk_progress(want, lambda f, d="": on(0.5 + min(f, 1.0) * 0.35, d)))
    if code or api not in installed_levels(sdk):
        raise RuntimeError(f"sdkmanager: {out[-500:]}")
    return " ".join(want)


async def setup(progress=None, meter=None, parts=None) -> dict:
    """Android SDK + emulator + system image + AVD, Gradle and Maestro. Idempotent and frugal: an SDK already on the
    machine (Android Studio's, ANDROID_HOME) is used as it is - only missing packages are added and installed ones
    updated; a JDK 17+ already there (also Android Studio's jbr) is used; nothing is downloaded twice. The paths found
    are saved (data/mobile/paths.json) so `mobile_env status` reports them.
    progress(message): one line per phase. meter(fraction 0..1, detail): the live overall progress of the whole setup
    (downloads by bytes, sdkmanager by its own percentages, weighted by size).
    parts: which of MOBILE_PARTS (default all) - the SDK (JDK, command-line tools, platform, build tools, Gradle) is
    always there; "emulator" adds the emulator, the system image (~1.6 GB) and the AVD; "maestro" the test runner."""
    from .. import toolchain
    parts = set(parts or MOBILE_PARTS) | {"sdk"}
    emu = "emulator" in parts
    def say(msg):
        if progress:
            progress(msg)
    found = existing_sdks()
    sdk = found[0] if found else SDK
    jh = java_home()
    jdk_ok = bool(jh) and _java_major((await _run(str(jh / "bin" / f"java{EXE}"), "-version", timeout=20))[1]) in find_tools.JDK_FITS
    sdk.mkdir(parents=True, exist_ok=True)
    pre = sdk_inventory(sdk)
    tools = find_tools.cmdline(sdk)
    want = {"platform-tools": pre["platform_tools"],
            f"platforms;android-{API}": f"android-{API}" in pre["platforms"],
            f"build-tools;{BUILD_TOOLS}": any(b.startswith(("36.", "37.")) for b in pre["build_tools"])}
    # Studio brings the image with the Play Store: it runs the apps just as well, no second 1.6 GB
    image = next((i for i in (IMAGE, IMAGE.replace(";google_apis;", ";google_apis_playstore;")) if i in pre["system_images"]), IMAGE)
    if emu:
        want.update({"emulator": pre["emulator"], image: image in pre["system_images"]})
    missing = [p for p, have in want.items() if not have]
    avd_there = bool(find_tools.avds())  # the user's own virtual device does as well: default_avd() takes it
    # The plan with weights ~ download size in MB, so the bar moves at the real pace (the system image is ~1.6 GB)
    m = Meter(meter, {"jdk": 0 if jdk_ok else 190, "cmdline": 0 if (tools / "bin" / f"sdkmanager{BAT}").exists() else 150,
                      "licenses": 4, "packages": sum(PKG_MB.get(p.split(";")[0], 50) for p in missing),
                      "update": 120 if found else 0, "gradle": 0 if gradle_bin() else 135,
                      "avd": 0 if avd_there or not emu else 8,
                      "maestro": 0 if _which("maestro") or "maestro" not in parts else 60,
                      "flutter": 0 if flutter_bin() or "flutter" not in parts else 2600, "kotlinc": 0 if toolchain.kotlin_home() else 91})
    say(f"Android SDK: {sdk} ({'found on this machine' if found else 'new, user-level'})")
    if jdk_ok:
        say(f"JDK: {jh} (found, kept)")
    else:
        say("JDK 21 (LTS, portable, no admin)")
        m.start("jdk", "JDK 21")
        jh = Path(await install_java(21, on=m.emit))
    SDK_ = sdk  # noqa: N806 - the SDK this setup works on
    if not (tools / "bin" / f"sdkmanager{BAT}").exists():
        say("downloading Android command-line tools")
        m.start("cmdline", "Android command-line tools")
        await _cmdline_tools(tools, m.emit)
    sdkm = str(tools / "bin" / f"sdkmanager{BAT}")
    say("accepting licences")
    m.start("licenses", "Android SDK licences")
    await _run(sdkm, f"--sdk_root={SDK_}", "--licenses", timeout=300, stdin="y\n" * 30)
    if missing:
        say("installing " + ", ".join(missing) + (" (several GB, once)" if image in missing else ""))
        m.start("packages", ", ".join(x.split(";")[0] for x in missing))
        code, out = await _run_live(sdkm, f"--sdk_root={SDK_}", *missing, timeout=3600, stdin="y\n" * 10,
                                    on_line=sdk_progress(missing, m.emit))
        if code:
            raise RuntimeError(f"sdkmanager failed: {out[-600:]}")
    else:
        say("all SDK packages present")
    if found:
        say("updating the installed SDK packages (only newer versions are downloaded)")
        m.start("update", "SDK update")
        await _run_live(sdkm, f"--sdk_root={SDK_}", "--update", timeout=3600, stdin="y\n" * 10,
                        on_line=sdk_progress(list(want), m.emit))
    if not gradle_bin():
        say(f"installing Gradle {GRADLE_VERSION} (shared by every project)")
        m.start("gradle", f"Gradle {GRADLE_VERSION}")
        await install_gradle(on=m.emit)
    else:
        say(f"Gradle: {gradle_bin()} (found, kept)")
    save_paths(sdk=SDK_, jdk=jh, gradle=gradle_bin())
    avdm = str(tools / "bin" / f"avdmanager{BAT}")
    if emu and not avd_there:
        say("creating the emulator (AVD)")
        m.start("avd", f"emulator {AVD_NAME}")
        code, out = await _run(avdm, "create", "avd", "-n", AVD_NAME, "-k", image, "-d", "pixel_6", "--force",
                               timeout=300, stdin="no\n")
        if code:
            raise RuntimeError(f"avdmanager failed: {out[-600:]}")
        await asyncio.to_thread(new_avd)
    if "maestro" in parts and not _which("maestro"):
        say("installing Maestro (UI test flows)")
        m.start("maestro", "Maestro")
        await install_maestro(on=m.emit)
    if "flutter" in parts and not flutter_bin():
        say("installing Flutter (stable, uses this Android SDK and JDK)")
        m.start("flutter", "Flutter")
        await install_flutter(on=lambda f, d: m.emit(f * 0.7, d))
        if why := await flutter_parts(lambda f, d: m.emit(0.7 + f * 0.3, d)):
            say(f"Flutter's NDK is not there yet, the first build fetches it: {why}")
    # the code check of Kotlin files (Android = Kotlin) comes with the SDK: the JDK is here now
    m.start("kotlinc", "Kotlin compiler (code check)")
    toolchain.ON_BYTES = lambda label, got, size: m.emit(got / size * 0.9, f"{label} · {_mb(got)} / {_mb(size)}")
    try:
        say(f"Kotlin compiler (code check): {await toolchain._kotlinc()}")
    except Exception as e:  # noqa: BLE001 - the app tries again at its next start
        say(f"Kotlin compiler (code check) not installed now: {e}")
    finally:
        toolchain.ON_BYTES = None
    await asyncio.to_thread(tool_homes.publish)
    m.finish("ready")
    return await status()


async def install_maestro(on=None) -> str:
    if sys.platform == "win32":
        # The official script is bash; on Windows the release zip is unpacked into ~/.maestro.
        url = "https://github.com/mobile-dev-inc/maestro/releases/latest/download/maestro.zip"
        dest = Path.home() / ".maestro"
        ROOT.mkdir(parents=True, exist_ok=True)
        zpath = ROOT / "maestro.zip"
        await _fetch(url, zpath, (lambda f, d: on(f * 0.9, d)) if on else None, "Maestro")
        await aside.unpack(zpath, dest.parent / "_maestro_tmp")
        inner = dest.parent / "_maestro_tmp" / "maestro"
        await aside.remove(dest)
        inner.rename(dest)
        await aside.remove(dest.parent / "_maestro_tmp")
        zpath.unlink(missing_ok=True)
        return str(dest / "bin")
    code, out = await _run("bash", "-c", "curl -fsSL https://get.maestro.mobile.dev | bash", timeout=600)
    return out[-300:]


async def sdk_install(packages: list[str]) -> tuple[int, str]:
    """sdkmanager for any package by its exact name (platforms;android-37.2, build-tools;37.0.0, system-images;...),
    or '--list' (the available names, filtered to the newer levels so the answer stays short)."""
    tools = find_tools.cmdline(sdk_root()) / "bin"
    sdkm = tools / f"sdkmanager{BAT}"
    if not sdkm.exists():
        raise RuntimeError("no sdkmanager: call mobile_env action=setup first")
    if packages == ["--list"]:
        keep: list[str] = []  # line by line: _run keeps only the last 4000 characters of this long list
        code, _out = await _run_live(str(sdkm), f"--sdk_root={sdk_root()}", "--list", timeout=300, on_line=lambda ln: keep.append(
            re.sub(r"\s{2,}", " ", ln)) if re.search(r"platforms;android-3[4-9]|build-tools;3[4-9]|Installed|Available", ln) else None)
        return code, "\n".join(keep)
    await _run(str(sdkm), f"--sdk_root={sdk_root()}", "--licenses", timeout=300, stdin="y\n" * 30)
    return await _run(str(sdkm), f"--sdk_root={sdk_root()}", *packages, timeout=3600, stdin="y\n" * 10)


class NoDevice(ValueError):
    """Nothing is connected at all: no phone, and the emulator is closed."""


def default_avd() -> str:
    """The app's own virtual device, else the first one the user made in Android Studio."""
    names = [a["name"] for a in find_tools.avds()]
    return AVD_NAME if AVD_NAME in names or not names else names[0]


async def device(serial="", avd=""):
    """The device for a call that needs one. With nothing connected the app's emulator is opened: the call used to fail with the advice to open it."""
    try:
        return await select_device(serial, avd)
    except NoDevice:
        name = avd or default_avd()
        if not _which("emulator") or name not in (await _run(_which("emulator"), "-list-avds", timeout=8))[1].splitlines():
            raise
        return (await start(name))["serial"]


async def select_device(serial="", avd=""):
    code, out = await adb("devices", timeout=8)
    if code:
        raise RuntimeError(out[-300:])
    devices = [line.split()[0] for line in out.splitlines() if line.endswith("\tdevice")]
    if serial:
        devices = [d for d in devices if d == serial]
    if avd:
        matches = []
        for d in devices:
            if d.startswith("emulator-"):
                rc, name = await adb("-s", d, "emu", "avd", "name", timeout=4)
                if not rc and name.splitlines()[:1] == [avd]:
                    matches.append(d)
        devices = matches
    if len(devices) != 1:
        if devices:
            raise ValueError(f"Several devices are connected: give serial= one of {', '.join(devices)}")
        there = [line for line in out.splitlines()[1:] if line.strip()]
        state = "; ".join(there) if there else "none connected - the emulator is closed"
        raise (ValueError if there else NoDevice)(f"no Android device is ready now ({state})."
                         + (" Boot the emulator with mobile_env action=start, then repeat this call." if not there else
                            " 'offline' is still booting (action=ready waits for it), 'unauthorized' needs the user's OK "
                            "on the phone."))
    return devices[0]


async def ready(serial, avd="", timeout=120):
    last = "device not online"

    async def poll():
        nonlocal last
        while True:
            try:
                await select_device(serial, avd)
                code, out = await adb("-s", serial, "shell", "getprop", "sys.boot_completed", timeout=5)
                if not code and out.strip() == "1":
                    return {"serial": serial, "avd": avd, "devices": [serial]}
                last = out.strip()[-300:] or "boot in progress"
            except (ValueError, RuntimeError) as exc:
                last = str(exc)
            await asyncio.sleep(1)
    try:
        return await asyncio.wait_for(poll(), timeout)
    except TimeoutError:
        raise RuntimeError(f"ready {serial} timed out ({timeout}s). Last: {last}") from None


def _avd_file(avd: str, name: str) -> Path:
    place = next((a["path"] for a in find_tools.avds() if a["name"] == avd), None)
    return (Path(place) if place else find_tools.avd_home() / f"{avd}.avd") / name


def new_avd(avd: str = AVD_NAME) -> None:
    """A new emulator fits this computer (user, 2026-12-25). avdmanager writes hw.keyboard = no: neither the computer's keyboard nor
    the back / home / overview buttons beside the window reached the device. And it speaks English with an English keyboard, so ş,
    ğ, ı were dropped: the region is noted here and set at the first start. What the user changes later is left alone."""
    from .. import hostinfo
    f = _avd_file(avd, "config.ini")
    old = f.read_bytes().decode("utf-8")
    new, n = re.subn(r"(?m)^hw\.keyboard\s*=.*?$", "hw.keyboard = yes", old)
    f.write_bytes((new if n else old.rstrip() + "\nhw.keyboard = yes\n").encode("utf-8"))
    if (tag := hostinfo.region()) and tag != "en-US":
        _avd_file(avd, "aiiq-region.txt").write_text(f"{tag} new", encoding="utf-8")


async def _in_region(serial: str, avd: str) -> None:
    """The first start of a new emulator: Android in the language of this computer's region; its keyboard layout follows the
    language, and with -use-keycode-forwarding the keys arrive as they are pressed."""
    note = _avd_file(avd, "aiiq-region.txt")
    tag, _, state = note.read_text(encoding="utf-8").partition(" ") if note.is_file() else ("", "", "")
    if state != "new":
        return
    here = ("-s", serial)
    await adb(*here, "root", timeout=20)
    await adb(*here, "wait-for-device", timeout=20)
    # the settings are written to disk a moment later; a restart at once lost them
    await adb(*here, "shell", f"settings put system system_locales {tag},en-US; setprop persist.sys.locale {tag}; sleep 3; sync; stop; start", timeout=40)
    said, spoken = "", None
    for _ in range(30):
        await asyncio.sleep(1.5)
        said = (await adb(*here, "shell", "am get-config | head -1", timeout=15))[1]  # answers again when Android is back
        if spoken := re.search(rf"[-+]{tag.partition('-')[0]}\b.*?[-+]r?{tag[-2:]}\b", said):
            break
    if spoken:
        note.write_text(f"{tag} set", encoding="utf-8")
    else:  # an image without root: English with an English keyboard, as it comes
        log.info("emulator %s not set to %s: %s", avd, tag, said[-200:])
        note.unlink(missing_ok=True)


async def start(avd="", headless=False, serial="", timeout=120):
    avd = avd or default_avd()
    emulator = _which("emulator")
    if not emulator or not re.fullmatch(r"[\w.-]+", avd):
        raise RuntimeError("Specify an installed AVD and emulator")
    if serial and not re.fullmatch(r"emulator-\d{4}", serial):
        raise ValueError("Expected emulator-PORT")
    try:
        serial = await select_device(serial, avd)
    except ValueError:
        code, out = await adb("devices", timeout=5)
        if code:
            raise RuntimeError(out)
        if serial and serial in out.split():
            raise ValueError(f"{serial} already present. Check AVD or use ready")
        if not serial:
            if sum(line.startswith("emulator-") for line in out.splitlines()) > 1:
                raise ValueError("Choose a serial before starting another emulator")
            serial = next((f"emulator-{p}" for p in range(5554, 5683, 2) if f"emulator-{p}" not in out), "")
        port = int(serial.partition("-")[2] or 0)
        if not 5554 <= port <= 5682 or port % 2:
            raise ValueError("Use an even emulator port 5554..5682")
        code, names = await _run(emulator, "-list-avds", timeout=8)
        if code or avd not in names.splitlines():
            raise ValueError(f"Unknown AVD {avd}. Available: {names[:300]}")
        args = [emulator, "-avd", avd, "-port", str(port), "-no-snapshot-save", "-no-boot-anim"]
        if _avd_file(avd, "aiiq-region.txt").is_file():
            args.append("-use-keycode-forwarding")
        if headless or not _screen():
            args += ["-no-window", "-gpu", "swiftshader_indirect"]
        proc = await asyncio.wait_for(asyncio.create_subprocess_exec(
            *args, env=env(), stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL), 10)
        await asyncio.sleep(0.5)
        if proc.returncode:
            raise RuntimeError(f"start {avd} exited {proc.returncode}")
    up = await ready(serial, avd, timeout)
    try:
        await _in_region(serial, avd)
    except Exception as e:  # noqa: BLE001 - it runs, in English
        log.info("emulator %s: region not set: %s", avd, str(e)[:200])
    return up


def _screen() -> bool:
    """This computer has a desktop an emulator window can open on."""
    return os.name == "nt" or sys.platform == "darwin" or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


async def close_hidden() -> bool:
    """An emulator of this app that runs without a window is closed, so that the next start opens one the user sees."""
    import psutil

    def hidden() -> str:
        for p in psutil.process_iter(["name", "cmdline"]):
            argv = p.info["cmdline"] or []
            if "qemu" in (p.info["name"] or "").lower() and "-no-window" in argv and AVD_NAME in argv and "-port" in argv:
                return f"emulator-{argv[argv.index('-port') + 1]}"
        return ""
    if not _screen() or not (serial := await asyncio.to_thread(hidden)):
        return False
    await adb("-s", serial, "emu", "kill", timeout=15)
    for _ in range(40):
        if not await asyncio.to_thread(hidden):
            return True
        await asyncio.sleep(0.5)
    return False


def show_window() -> bool:
    """The emulator's window in front of the others (it opens behind the browser the user clicked in)."""
    if os.name != "nt":
        return _screen()
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        buf = ctypes.create_unicode_buffer(200)
        u.GetWindowTextW(hwnd, buf, 200)
        if buf.value.startswith("Android Emulator") and u.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True
    u.EnumWindows(each, 0)
    for hwnd in found:
        u.ShowWindow(hwnd, 9)  # SW_RESTORE
        for after in (-1, -2):  # topmost and back: a window of another program may not take the focus, it may come up
            u.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(after), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0040)
        u.SetForegroundWindow(hwnd)
    return bool(found)


_ADB_UP = False


async def adb(*args: str, timeout: float = 300, cwd: str | None = None) -> tuple[int, str]:
    global _ADB_UP
    a = _which("adb")
    if not a:
        raise RuntimeError("adb not found: call mobile_env action=setup first")
    if not _ADB_UP:  # its server stays in the background and holds the folder it was started from: never the app's or a project's
        await _run(a, "start-server", timeout=30, cwd=str(Path(a).parent))
        _ADB_UP = True
    return await _run(a, *args, timeout=timeout, cwd=cwd or str(Path(a).parent))


async def screenshot(target: Path, serial="", timeout=60) -> Path:
    a = _which("adb")
    if not a:
        raise RuntimeError("adb not found")
    serial = await select_device(serial)
    p = await asyncio.create_subprocess_exec(a, "-s", serial, "exec-out", "screencap", "-p", env=env(), stdout=asyncio.subprocess.PIPE)
    try:
        data, _ = await asyncio.wait_for(p.communicate(), timeout)
    except (TimeoutError, asyncio.CancelledError) as exc:
        _kill_tree(p)  # maestro.bat, gradlew.bat: the Java behind it went on tapping on the device after a stop
        if isinstance(exc, asyncio.CancelledError):
            raise
        raise RuntimeError(f"no screenshot in {timeout}s") from None
    if not data.startswith(b"\x89PNG"):
        raise RuntimeError("no screenshot (is a device or emulator running?)")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target
