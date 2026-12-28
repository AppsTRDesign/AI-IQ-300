"""iPhone apps: Xcode, its simulators and builds. Only a Mac has them; every other computer gets one clear sentence instead.

status -> start (boots an iPhone simulator, with its window) -> build (xcodebuild for that simulator, signing off) -> install -> launch ->
screenshot -> flow (Maestro drives a simulator like an Android device, by its udid).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .. import find_tools
from . import mobile

NOT_HERE = ("iPhone builds and simulators need a Mac with Xcode; this computer is none. Here: write and test the shared code (Flutter, React Native) on Android or "
            "in the browser and deliver the ios/ folder ready to build, or build it on a Mac in the cloud (GitHub Actions runs-on: macos-latest, Codemagic, EAS build)")
NO_XCODE = "Xcode is not installed: the user installs it from the App Store (Command Line Tools alone have no simulators)"


def parse_devices(text: str) -> list[dict]:
    """simctl list devices available -j -> [{udid, name, ios, on}], the newest iOS first, iPhones before iPads."""
    out = []
    for runtime, rows in (json.loads(text or "{}").get("devices") or {}).items():
        m = re.search(r"iOS-(\d+)-(\d+)", runtime)
        if m:
            out += [{"udid": d["udid"], "name": d["name"], "ios": f"{m[1]}.{m[2]}", "on": d.get("state") == "Booted"} for d in rows if d.get("isAvailable", True)]
    return sorted(out, key=lambda d: (not d["on"], not d["name"].startswith("iPhone"), [-int(x) for x in d["ios"].split(".")], "Pro" in d["name"], d["name"]))


async def _xcrun(*argv: str, timeout: float = 120) -> tuple[int, str]:
    return await mobile._run("xcrun", *argv, timeout=timeout)


async def devices() -> list[dict]:
    code, out = await _xcrun("simctl", "list", "devices", "available", "-j")
    if code:
        raise RuntimeError(_why(out))
    return parse_devices(out[out.find("{"):])


def _why(out: str) -> str:
    """Xcode's usual stops, with the one command that lifts each (all need the user's password, so the user runs them)."""
    if "license" in out.lower():
        return "Xcode's licence is not accepted yet: the user runs `sudo xcodebuild -license accept`"
    if re.search(r"unable to find utility|CommandLineTools|requires Xcode", out):
        x = next(iter(find_tools.xcodes()), None)
        return f"the command-line tools point at no Xcode: the user runs `sudo xcode-select -s \"{x}\"`" if x else NO_XCODE
    if "first launch" in out.lower() or "CoreSimulator" in out:
        return "Xcode has to finish its first start: the user runs `sudo xcodebuild -runFirstLaunch`"
    return out.strip()[-600:]


async def status() -> dict:
    if sys.platform != "darwin":
        return {"available": False, "why": NOT_HERE}
    apps = find_tools.xcodes()
    if not apps:
        return {"available": False, "why": NO_XCODE}
    code, out = await mobile._run("xcodebuild", "-version", timeout=60)
    if code:
        return {"available": False, "xcode": [str(p) for p in apps], "why": _why(out)}
    try:
        sims = await devices()
    except RuntimeError as e:
        return {"available": False, "xcode": [str(p) for p in apps], "why": str(e)}
    return {"available": True, "version": " ".join(out.split()[:2]), "xcode": [str(p) for p in apps], "simulators": sims[:12],
            "cocoapods": mobile._which("pod"), "maestro": bool(mobile._which("maestro")),
            **({} if sims else {"missing": "no iOS simulator yet: `xcodebuild -downloadPlatform iOS` brings one (several GB)"})}


async def pick(serial: str = "", name: str = "") -> dict:
    sims = await devices()
    want = [d for d in sims if (not serial or d["udid"] == serial) and (not name or d["name"].lower() == name.lower())]
    if not want:
        raise RuntimeError(f"no simulator {serial or name}; there are: " + ", ".join(f"{d['name']} (iOS {d['ios']})" for d in sims[:12]) if sims else "no iOS simulator is installed: `xcodebuild -downloadPlatform iOS`")
    return want[0]


async def start(serial: str = "", name: str = "") -> dict:
    d = await pick(serial, name)
    code, out = await _xcrun("simctl", "bootstatus", d["udid"], "-b", timeout=240)  # boots it and waits until it is ready
    if code:
        raise RuntimeError(_why(out))
    await mobile._run("open", "-a", "Simulator", "--args", "-CurrentDeviceUDID", d["udid"], timeout=30)
    return {**d, "on": True}


def project_of(root: Path) -> tuple[str, Path]:
    """("-workspace" or "-project", path): a workspace made by CocoaPods goes before the project it holds."""
    for base in (root, root / "ios"):
        for flag, ext in (("-workspace", "*.xcworkspace"), ("-project", "*.xcodeproj")):
            for p in sorted(base.glob(ext)):
                return flag, p
    raise RuntimeError(f"no .xcworkspace or .xcodeproj in {root} or its ios/ folder" + (" (Flutter: `flutter build ios --simulator`; Expo: `npx expo prebuild -p ios`)" if (root / "pubspec.yaml").is_file() or (root / "app.json").is_file() else ""))


def scheme_of(listing: str, wish: str = "") -> str:
    d = json.loads(listing[listing.find("{"):])
    names = [s for s in (d.get("workspace") or d.get("project") or {}).get("schemes") or []]
    if wish and wish not in names:
        raise RuntimeError(f"no scheme {wish}; there are: {', '.join(names)}")
    own = [s for s in names if not s.startswith(("Pods", "React", "RCT", "Yoga", "hermes", "Expo", "EX"))]
    if not names:
        raise RuntimeError("the project shares no scheme")
    title = (d.get("workspace") or d.get("project") or {}).get("name")
    return wish or (title if title in own else (own or names)[0])


async def build(root: Path, dev: dict, scheme: str = "", test: bool = False, timeout: float = 900) -> tuple[bool, str, Path | None]:
    flag, proj = project_of(root)
    if (proj.parent / "Podfile").is_file() and not (proj.parent / "Pods").is_dir():
        code, out = await mobile._run("pod", "install", timeout=timeout, cwd=str(proj.parent))
        if code:
            return False, "pod install failed:\n" + out[-2500:], None
        flag, proj = project_of(root)
    code, listing = await mobile._run("xcodebuild", "-list", "-json", flag, str(proj), timeout=180)
    if code:
        return False, _why(listing), None
    name, where = scheme_of(listing, scheme), root / "build" / "ios-sim"
    code, out = await mobile._run("xcodebuild", flag, str(proj), "-scheme", name, "-configuration", "Debug", "-destination", f"id={dev['udid']}", "-derivedDataPath", str(where),
                                  "CODE_SIGNING_ALLOWED=NO", "-quiet", *(["test"] if test else ["build"]), timeout=timeout, cwd=str(root))
    said = errors(out) or out[-1500:]
    app = next(iter(sorted((where / "Build/Products/Debug-iphonesimulator").glob("*.app"), key=lambda p: (p.stem != name, -p.stat().st_mtime))), None)
    return code == 0, said, app


def errors(out: str) -> str:
    """The lines of an Xcode run that say what is wrong, each once."""
    return "\n".join(list(dict.fromkeys(x.strip() for x in out.splitlines() if re.search(r"(?:^|\s)(?:fatal )?error:|Testing failed|Test Case .* failed|\*\* .* FAILED", x)))[:25])


def bundle_id(app: Path) -> str:
    import plistlib
    return plistlib.loads((app / "Info.plist").read_bytes()).get("CFBundleIdentifier", "")


async def install(dev: dict, app: Path) -> tuple[bool, str]:
    code, out = await _xcrun("simctl", "install", dev["udid"], str(app))
    return code == 0, _why(out) if code else bundle_id(app)


async def launch(dev: dict, bundle: str) -> tuple[bool, str]:
    code, out = await _xcrun("simctl", "launch", "--terminate-running-process", dev["udid"], bundle)
    return code == 0, out.strip()[-600:]


async def screenshot(dev: dict, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    code, out = await _xcrun("simctl", "io", dev["udid"], "screenshot", str(target))
    if code or not target.is_file():
        raise RuntimeError(_why(out))
