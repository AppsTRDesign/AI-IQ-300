"""Finds the tools people installed themselves: Android SDK, emulator, virtual devices, JDK, Gradle, Flutter, Kotlin, Maestro, Android Studio, Xcode.

Only reads (settings files, registry, folders), starts no program, standard library only: the app and the installer
can both use it. Every answer is checked on disk; an old setting that points nowhere is skipped.

  python find_tools.py        prints what it found as JSON
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
EXE, BAT = (".exe", ".bat") if WIN else ("", "")
JDK_ORDER = (21, 17)  # what the version sets in mobile.COMPAT are verified with
JDK_FITS = range(17, 24)  # Gradle 8.13 runs on Java 17 to 23, not on the Java 25 of a new Android Studio


def _reg(hive: str, key: str, name: str) -> str:
    if not WIN:
        return ""
    import winreg
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(getattr(winreg, hive), key, 0, winreg.KEY_READ | view) as k:
                return os.path.expandvars(str(winreg.QueryValueEx(k, name)[0])).strip().strip('"')
        except OSError:
            pass
    return ""


def _aiq(name: str) -> list[str]:
    """AIQ_*: written by the app, or by the user to point the app at a tool. The value in the registry counts: it can be newer."""
    return [v for v in (_reg("HKEY_CURRENT_USER", "Environment", name), os.environ.get(name, "")) if v]


def _reg_sub(key: str) -> list[str]:
    if not WIN:
        return []
    import winreg
    out = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                out.append(winreg.EnumKey(k, i))
    except OSError:
        pass
    return out


def _env(name: str) -> list[str]:
    """The variable in this process, then as the registry holds it now (a tool installed after this program started)."""
    return [v for v in (os.environ.get(name, ""), _reg("HKEY_CURRENT_USER", "Environment", name),
                        _reg("HKEY_LOCAL_MACHINE", r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment", name)) if v]


def _unique(paths, ok) -> list[Path]:
    seen, out = set(), []
    for p in paths:
        try:
            p = Path(p)
            key = os.path.normcase(os.path.abspath(p))
            if key not in seen and ok(p):
                seen.add(key)
                out.append(p)
        except OSError:
            pass
    return out


def _studio_settings() -> list[Path]:
    """Settings folders of every Android Studio version, the last used first."""
    home = Path.home()
    base = (Path(os.environ.get("APPDATA") or home / "AppData/Roaming") if WIN else
            home / "Library/Application Support" if MAC else Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")) / "Google"
    rows = []
    for d in base.glob("AndroidStudio*"):
        try:
            rows.append((max((f.stat().st_mtime for f in (d / "options").glob("*.xml")), default=0), d))
        except OSError:
            pass
    return [d for _, d in sorted(rows, reverse=True)]


def studios() -> list[Path]:
    home, cands = Path.home(), [_reg("HKEY_LOCAL_MACHINE", r"SOFTWARE\Android Studio", "Path")]
    if WIN:
        local = Path(os.environ.get("LOCALAPPDATA") or home / "AppData/Local")
        cands += ["C:/Program Files/Android/Android Studio", local / "Programs/Android Studio"]
    elif MAC:
        cands += ["/Applications/Android Studio.app/Contents", home / "Applications/Android Studio.app/Contents"]
    else:
        cands += ["/opt/android-studio", "/usr/local/android-studio", home / "android-studio", "/snap/android-studio/current"]
    return _unique([c for c in cands if c], lambda p: (p / "jbr").is_dir())


def studio_info(home: Path) -> dict:
    """{path, version, exe} of an Android Studio, read from its own product-info.json."""
    try:
        d = json.loads((home / ("Resources" if MAC else "") / "product-info.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    exe = home / ("bin/studio64.exe" if WIN else "MacOS/studio" if MAC else "bin/studio.sh")
    return {"path": str(home), "version": d.get("dataDirectoryName", "").removeprefix("AndroidStudio") or d.get("version", ""), "exe": str(exe) if exe.is_file() else ""}


def _chosen_in_studio(pattern: str, *files: str) -> list[str]:
    """Folders the user picked inside Android Studio (SDK table, Flutter plugin), whatever drive they are on."""
    out, home = [], str(Path.home())
    for d in _studio_settings():
        for f in files:
            try:
                text = (d / "options" / f).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            out += [v.replace("$USER_HOME$", home).replace("&quot;", "").strip() for v in re.findall(pattern, text)]
    return out


def _flutter_settings() -> dict:
    """What `flutter config` was told: the SDK and JDK it works with."""
    base = Path(os.environ.get("APPDATA") or "") if WIN else Path.home()
    for f in (base / ".flutter_settings", Path.home() / ".flutter_settings", Path.home() / ".config/flutter/settings"):
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return {}


def xcodes() -> list[Path]:
    """Every Xcode on a Mac, the one chosen with xcode-select first."""
    if not MAC:
        return []
    link = Path("/var/db/xcode_select_link")
    picked = [Path(str(link.resolve()).split("/Contents/")[0])] if link.exists() else []
    return _unique([*picked, *sorted(Path("/Applications").glob("Xcode*.app")), *sorted((Path.home() / "Applications").glob("Xcode*.app"))],
                   lambda p: (p / "Contents/Developer/usr/bin/xcodebuild").is_file())


def is_sdk(p: Path) -> bool:
    return p.is_dir() and any((p / d).is_dir() for d in ("platform-tools", "cmdline-tools", "platforms"))


def sdks() -> list[Path]:
    home, cands = Path.home(), _aiq("AIQ_ANDROID_HOME")
    for name in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        cands += _env(name)
    for d in _studio_settings():  # the folder chosen in Studio's first-start wizard
        for f in ("android.sdk.path.xml", "other.xml"):
            try:
                text = (d / "options" / f).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            cands += [v.replace("$USER_HOME$", str(home)) for v in
                      re.findall(r'(?:androidSdkAbsolutePath|android\.sdk\.path)"\s+value="([^"]+)"', text)]
    cands.append(_reg("HKEY_LOCAL_MACHINE", r"SOFTWARE\Android Studio", "SdkPath"))
    local = Path(os.environ.get("LOCALAPPDATA") or home / "AppData/Local")
    cands += [local / "Android/Sdk", home / "Library/Android/sdk", home / "Android/Sdk", "C:/Android/Sdk", "C:/Android/android-sdk",
              "/usr/lib/android-sdk", "/opt/android-sdk"]
    if adb := shutil.which("adb"):
        cands.append(Path(adb).resolve().parents[1])
    cands += [*_chosen_in_studio(r'<homePath value="([^"]+)"', "jdk.table.xml"), _flutter_settings().get("android-sdk", "")]
    return _unique([c for c in cands if c], is_sdk)


def java_major(home: Path) -> int:
    try:
        m = re.search(r'JAVA_VERSION="(\d+)(?:\.(\d+))?', (home / "release").read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return 0
    return 0 if not m else int(m[2] or 0) if m[1] == "1" else int(m[1])


def jdks() -> list[tuple[int, Path]]:
    """Every JDK 17+ (with javac): 21, then 17, then the others from the oldest up."""
    home, cands = Path.home(), _aiq("AIQ_JAVA_HOME")
    for name in ("JAVA_HOME", "JDK_HOME"):
        cands += _env(name)
    for sdk in sdks():  # many keep the JDK beside the SDK
        cands += [*sdk.parent.glob("jdk*"), *sdk.parent.glob("jdk*/*")]
    if WIN:
        for v in _reg_sub(r"SOFTWARE\JavaSoft\JDK"):
            cands.append(_reg("HKEY_LOCAL_MACHINE", rf"SOFTWARE\JavaSoft\JDK\{v}", "JavaHome"))
        pf = Path(os.environ.get("ProgramFiles") or "C:/Program Files")
        for vendor in ("Eclipse Adoptium", "Java", "Microsoft", "Zulu", "Amazon Corretto", "BellSoft", "Semeru"):
            cands += (pf / vendor).glob("*")
    elif MAC:
        cands += Path("/Library/Java/JavaVirtualMachines").glob("*/Contents/Home")
        cands += Path("/opt/homebrew/opt").glob("openjdk*/libexec/openjdk.jdk/Contents/Home")
    else:
        cands += [*Path("/usr/lib/jvm").glob("*"), *(home / ".sdkman/candidates/java").glob("*")]
    cands += (home / ".jdks").glob("*")
    cands += [*_chosen_in_studio(r'<homePath value="([^"]+)"', "jdk.table.xml"), _flutter_settings().get("jdk-dir", "")]
    if javac := shutil.which("javac"):
        cands.append(Path(javac).resolve().parents[1])
    cands += [s / "jbr" / ("Contents/Home" if MAC else "") for s in studios()]
    good = [(java_major(p), p) for p in _unique([c for c in cands if c], lambda p: (p / "bin" / f"javac{EXE}").is_file())]
    return sorted((x for x in good if x[0] >= 17), key=lambda x: (JDK_ORDER.index(x[0]) if x[0] in JDK_ORDER else 9, x[0]))


def gradles() -> list[Path]:
    cands = [Path(v) / "bin" / f"gradle{BAT}" for v in (*_aiq("AIQ_GRADLE_HOME"), *_env("GRADLE_HOME"))]
    for sdk in sdks():
        cands += sorted(sdk.parent.glob(f"gradle*/bin/gradle{BAT}")) + sorted(sdk.parent.glob(f"gradle/gradle-*/bin/gradle{BAT}"))
    if g := shutil.which("gradle"):
        cands.append(g)
    dists = Path(next(iter(_env("GRADLE_USER_HOME")), "") or Path.home() / ".gradle") / "wrapper/dists"  # what Studio and the wrappers fetched, whole ones only
    cands += [p for p in sorted(dists.glob(f"gradle-*/*/gradle-*/bin/gradle{BAT}")) if any(p.parents[2].glob("*.ok"))]
    return _unique(cands, Path.is_file)


def flutters() -> list[Path]:
    cands = [Path(v) / "bin" / f"flutter{BAT}" for v in (*_aiq("AIQ_FLUTTER_HOME"), *_env("FLUTTER_HOME"), *_env("FLUTTER_ROOT"))]
    cands += [sdk.parent / "flutter/bin" / f"flutter{BAT}" for sdk in sdks()]
    if f := shutil.which("flutter"):
        cands.append(f)
    cands += [Path(v) / "bin" / f"flutter{BAT}" for v in _chosen_in_studio(r'(?s)FLUTTER_SDK_KNOWN_PATHS.*?"(?:&quot;)?([A-Za-z]:[^"&,\]]+|/[^"&,\]]+)', "other.xml")]
    return _unique(cands, Path.is_file)


def kotlins() -> list[Path]:
    """Folders of the stand-alone Kotlin compiler (not the plugin inside Android Studio)."""
    cands = [*_aiq("AIQ_KOTLIN_HOME"), *_env("KOTLIN_HOME"), *(sdk.parent / "kotlinc" for sdk in sdks())]
    if k := shutil.which("kotlinc"):
        cands.append(Path(k).resolve().parents[1])
    return _unique(cands, lambda p: (p / "lib" / "kotlin-compiler.jar").is_file())


def maestros() -> list[Path]:
    cands = [*_aiq("AIQ_MAESTRO_HOME"), Path.home() / ".maestro", *(sdk.parent / n for sdk in sdks() for n in ("maestro", ".maestro"))]
    if m := shutil.which("maestro"):
        cands.append(Path(m).resolve().parents[1])
    return _unique(cands, lambda p: (p / "bin" / f"maestro{BAT}").is_file())


def cmdline(sdk: Path) -> Path:
    """<sdk>/cmdline-tools/<version> with sdkmanager in it: "latest", else the newest. Android Studio and sdkmanager also make
    folders named by their version ("24.0"): only "latest" was looked at, so those tools counted as missing (2026-12-28)."""
    base = Path(sdk) / "cmdline-tools"
    here = [p.parents[1] for p in base.glob(f"*/bin/sdkmanager{BAT}")]
    return max(here, key=lambda p: (p.name == "latest", [int(x) for x in re.findall(r"\d+", p.name)]), default=base / "latest")


def _avd_folders() -> list[Path]:
    user = Path.home() / ".android" / "avd"
    beside = [sdk.parent / n for sdk in sdks() for n in ("avd", ".android/avd")]
    return _unique([*_aiq("AIQ_AVD_HOME"), *_env("ANDROID_AVD_HOME"), *(Path(v) / "avd" for v in _env("ANDROID_USER_HOME")),
                    *(Path(v) / ".android" / "avd" for v in _env("ANDROID_SDK_HOME")), user, *beside], Path.is_dir)


def avd_home() -> Path:
    """The folder of the virtual devices: the first one with a device in it, else the first that is there."""
    folders = _avd_folders()
    return next((f for f in folders if any(f.glob("*.ini"))), folders[0] if folders else Path.home() / ".android" / "avd")


def avds() -> list[dict]:
    """Virtual devices from their .ini files, without starting the emulator."""
    out = []
    for folder in _avd_folders():
        for ini in sorted(folder.glob("*.ini")):
            m = re.search(r"(?m)^path\s*=\s*(.+?)\s*$", ini.read_text(encoding="utf-8", errors="replace"))
            place = Path(m[1]) if m else folder / f"{ini.stem}.avd"
            if not (place / "config.ini").is_file():  # the folder was moved: the .ini still names its old place
                place = folder / f"{ini.stem}.avd"
            if (place / "config.ini").is_file():
                out.append({"name": ini.stem, "path": str(place)})
    return out


_KEPT: dict = {}


def first(kind: str) -> Path | None:
    """The best "sdk", "jdk", "gradle", "flutter", "kotlin" or "maestro" (looked up again after half a minute: every run command asks)."""
    at, got = _KEPT.get(kind, (0.0, None))
    if not at or time.monotonic() - at > 30 or (got and not got.exists()):
        got = next(iter({"sdk": sdks, "jdk": lambda: [p for _, p in jdks()], "gradle": gradles, "flutter": flutters,
                         "kotlin": kotlins, "maestro": maestros}[kind]()), None)
        _KEPT[kind] = (time.monotonic(), got)
    return got


def find() -> dict:
    def parts(sdk: Path) -> dict:
        names = lambda d: sorted(x.name for x in (sdk / d).glob("*") if x.is_dir())  # noqa: E731
        return {"path": str(sdk), "adb": (sdk / "platform-tools" / f"adb{EXE}").is_file(),
                "emulator": (sdk / "emulator" / f"emulator{EXE}").is_file(),
                "sdkmanager": (cmdline(sdk) / "bin" / f"sdkmanager{BAT}").is_file(),
                "platforms": names("platforms"), "build_tools": names("build-tools"),
                "images": [";".join(p.relative_to(sdk).parts) for p in sorted(sdk.glob("system-images/*/*/*")) if p.is_dir()]}
    return {"studio": [studio_info(p) for p in studios()], "xcode": [str(p) for p in xcodes()], "sdk": [parts(p) for p in sdks()],
            "jdk": [{"major": v, "path": str(p)} for v, p in jdks()], "gradle": [str(p) for p in gradles()],
            "flutter": [str(p) for p in flutters()], "kotlin": [str(p) for p in kotlins()],
            "maestro": [str(p) for p in maestros()], "avd_home": str(avd_home()), "avds": avds()}


if __name__ == "__main__":
    print(json.dumps(find(), ensure_ascii=False, indent=1))
