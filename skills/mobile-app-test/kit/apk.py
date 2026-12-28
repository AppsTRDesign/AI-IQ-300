"""An APK or AAB read before it is installed or handed over: name, version, SDKs, rights, sizes by part, signature, what the store or a phone would refuse.
Usage: <app.apk | app.aab | project folder (the newest one built)>

Uses aapt2 and apksigner of the Android SDK when they are there. Says what is still on for testing (debuggable, test key, cleartext), 16 KB pages, missing 64 bit.
"""
from __future__ import annotations

import os
import re
import struct
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

DELICATE = ("CAMERA", "RECORD_AUDIO", "LOCATION", "CONTACTS", "SMS", "CALL", "PHONE", "STORAGE", "MEDIA_IMAGES", "MEDIA_VIDEO", "BLUETOOTH_SCAN", "QUERY_ALL_PACKAGES", "SYSTEM_ALERT_WINDOW", "REQUEST_INSTALL", "MANAGE_EXTERNAL", "ACCESSIBILITY", "EXACT_ALARM")


def sdk() -> Path | None:
    for x in (os.environ.get("ANDROID_HOME"), os.environ.get("AIIQ_ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"), Path(os.environ.get("LOCALAPPDATA", "~")) / "Android/Sdk", Path.home() / "Library/Android/sdk", Path.home() / "Android/Sdk"):
        if x and (Path(x) / "build-tools").is_dir():
            return Path(x)
    return None


def tool(name: str) -> str | None:
    if not (s := sdk()):
        return None
    for d in sorted((s / "build-tools").iterdir(), key=lambda d: [int(x) for x in re.findall(r"\d+", d.name)], reverse=True):
        for e in ("", ".exe", ".bat"):
            if (d / (name + e)).is_file():
                return str(d / (name + e))
    return None


def run(*a: str) -> str:
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, shell=a[0].endswith(".bat"))
    return r.stdout + r.stderr


def page_size(data: bytes) -> int:
    """The smallest alignment of the parts loaded from a 64-bit ELF file."""
    if data[:5] != b"\x7fELF\x02":
        return 0
    off, = struct.unpack_from("<Q", data, 32)
    size, n = struct.unpack_from("<HH", data, 54)
    return min((struct.unpack_from("<Q", data, off + i * size + 48)[0] for i in range(n) if struct.unpack_from("<I", data, off + i * size)[0] == 1), default=0)


def main(argv: list[str]) -> None:
    plain, _ = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    f = Path(plain[0])
    if f.is_dir():
        built = sorted((x for p in ("*.apk", "*.aab") for x in f.rglob(p) if "node_modules" not in x.parts and "intermediates" not in x.parts), key=lambda x: -x.stat().st_mtime)
        if not built:
            raise SystemExit("no .apk or .aab was built in there")
        f = built[0]
        print(f"newest: {f}")
    warn, by, libs, small = [], Counter(), Counter(), []
    with zipfile.ZipFile(f) as z:
        for i in z.infolist():
            n = i.filename.removeprefix("base/")
            by["code (dex)" if n.endswith(".dex") else "native libraries" if re.search(r"(^|/)lib/", n) else "pictures and layouts" if n.startswith("res/") else "assets (JS, Flutter, fonts)" if n.startswith("assets/") else "resource table" if n.startswith("resources.") else "the rest"] += i.compress_size
            if m := re.search(r"(?:^|/)lib/([^/]+)/([^/]+\.so)$", n):
                libs[m[1]] += 1
                if m[1] in ("arm64-v8a", "x86_64") and 0 < page_size(z.read(i)) < 16384:
                    small.append(m[2])
        big = sorted(z.infolist(), key=lambda i: -i.compress_size)[:5]
    print(f"{f.name}: {f.stat().st_size / 1e6:.1f} MB\n" + "\n".join(f"  {v / 1e6:6.1f} MB  {k}" for k, v in by.most_common()) + "\n  largest: " + ", ".join(f"{i.filename} {i.compress_size / 1e6:.1f}" for i in big))
    if libs:
        print("processors: " + ", ".join(libs))
        if "arm64-v8a" not in libs:
            warn.append("no arm64-v8a: phones of today cannot run it" if "armeabi-v7a" not in libs else "no 64 bit (arm64-v8a): the Play Store refuses it")
        if small:
            warn.append(f"not made for 16 KB pages (Play asks for it from target 35 on): {', '.join(sorted(set(small))[:5])}")
    a = tool("aapt2")
    if f.suffix == ".apk" and a:
        t = run(a, "dump", "badging", str(f))
        g = lambda p: m[1] if (m := re.search(p, t)) else "?"  # noqa: E731
        target = g(r"targetSdkVersion:'(\d+)")
        print(f"{g(r'application-label:.(.*?).$') if 'application-label:' in t else '?'}  {g(r'package: name=.([^ ]+?).( |$)')}  version {g(r'versionName=.([^ ]*?).( |$)')} ({g(r'versionCode=.(\d+)')})  Android from SDK {g(r'(?:minSdkVersion|sdkVersion):.(\d+)')}, target {target}")
        print(f"start: {g(r'launchable-activity: name=.([^ ]+?). ')}")
        rights = re.findall(r"uses-permission(?:-sdk-\d+)?: name='([^']+)'", t)
        print(f"rights ({len(rights)}): " + ", ".join(r.split(".")[-1] for r in rights))
        if d := [r.split(".")[-1] for r in rights if any(x in r for x in DELICATE)]:
            warn.append("rights that need a reason (and a declaration in the store): " + ", ".join(d))
        if "application-debuggable" in t:
            warn.append("debuggable: a debug build, not for users")
        if "launchable-activity" not in t:
            warn.append("no start screen (launcher activity)")
        if target.isdigit() and int(target) < 35:
            warn.append(f"target SDK {target}: the Play Store wants a recent one for new versions (look the current number up)")
        if re.search(r"usesCleartextTraffic.*?=(true|\(type 0x12\)0xffffffff)", run(a, "dump", "xmltree", str(f), "--file", "AndroidManifest.xml")):
            warn.append("unencrypted http is allowed (usesCleartextTraffic)")
    elif f.suffix == ".apk":
        print("aapt2 not found: names and rights not read (mobile_env action=sdk installs the build-tools)")
    if f.suffix == ".apk" and (s := tool("apksigner")):
        t = run(s, "verify", "--print-certs", str(f))
        who = m[1] if (m := re.search(r"certificate DN: (.*)", t)) else ""
        print("signed by: " + (who or "nobody"))
        if not who:
            warn.append("not signed: it cannot be installed")
        elif "Android Debug" in who:
            warn.append("signed with the test key: users could not update later")
    print("\nLOOK AT\n- " + "\n- ".join(warn) if warn else "\nnothing to object")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
