"""The app on a running emulator or phone put through what users do to it: dark, large text, turned, other language, no net, killed; one picture sheet and the crashes.
Usage: <package> [--out shots] [--only dark,font,turn,lang,offline,kill,back] [--lang tr-TR]   |   crash <package>   |   speed <package>

Needs adb and the app installed. Everything is set back at the end. crash: the last crash with the lines of the app's own code. speed: cold start three times, frames that came late.
"""
from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import webkit as wk  # noqa: E402
from apk import sdk  # noqa: E402


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    exe = shutil.which("adb") or next((str(p) for e in ("", ".exe") if (s := sdk()) and (p := s / "platform-tools" / f"adb{e}").is_file()), None)
    if not exe:
        raise SystemExit("adb is not here: mobile_env action=setup")

    def adb(*a: str, raw: bool = False):
        r = subprocess.run([exe, *a], capture_output=True, timeout=60, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
        return r.stdout if raw else (r.stdout + r.stderr).decode("utf-8", "replace").strip()
    if not re.search(r"\tdevice\b", adb("devices")):
        raise SystemExit("no emulator or phone is connected: mobile_env action=start")
    act, pkg = (plain[0], plain[1]) if plain[0] in ("crash", "speed") and len(plain) > 1 else ("", plain[0])
    if not re.fullmatch(r"[\w.]+", pkg):
        raise SystemExit("package like com.example.app")
    if "package:" not in adb("shell", "pm", "path", pkg):
        raise SystemExit(f"{pkg} is not installed")
    log = lambda: "\n".join(x for x in adb("logcat", "-d", "-b", "crash", "-v", "brief").splitlines())  # noqa: E731
    if act == "crash":
        t = log()
        last = t[t.rfind("FATAL EXCEPTION"):] if "FATAL EXCEPTION" in t else ""
        rows = [re.sub(r"^\w/\S+\s*\(\s*\d+\):\s?", "", x) for x in last.splitlines()]
        print("\n".join([x for x in rows if not re.match(r"\s*at (android|java|kotlin|androidx|com\.android|dalvik)", x)][:30]) or "no crash in the log")
        return
    start = lambda: adb("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")  # noqa: E731
    if act == "speed":
        who = [x for x in adb("shell", "cmd", "package", "resolve-activity", "--brief", pkg).splitlines() if "/" in x]
        times = []
        for _ in range(3):
            adb("shell", "am", "force-stop", pkg)
            time.sleep(1)
            times += [int(m[1])] if (m := re.search(r"TotalTime: (\d+)", adb("shell", "am", "start", "-W", "-n", who[-1]))) else []
        g = adb("shell", "dumpsys", "gfxinfo", pkg)
        mem = re.search(r"TOTAL PSS:\s+(\d+)", adb("shell", "dumpsys", "meminfo", pkg))
        print(f"cold start: {', '.join(map(str, times))} ms" + (" (over 2 s: too slow)" if times and min(times) > 2000 else "") + (f"\n{m[0].strip()}" if (m := re.search(r"Janky frames: .*", g)) else "") + (f"\nmemory: {int(mem[1]) // 1024} MB" if mem else "") + "\na debug build is slower than the real one")
        return
    from PIL import Image, ImageDraw
    out = Path(o.get("out", "shots"))
    out.mkdir(parents=True, exist_ok=True)
    pics, found = [], []
    adb("logcat", "-b", "crash", "-c")

    def shot(name: str, wait: float = 2.0) -> None:
        time.sleep(wait)
        im = Image.open(io.BytesIO(adb("exec-out", "screencap", "-p", raw=True))).convert("RGB")
        im.save(out / f"{name}.png")
        pics.append((name, im))
        if not re.search(rf"\b{re.escape(pkg)}\b", adb("shell", "dumpsys", "activity", "activities").split("mLastPausedActivity")[0]) or "FATAL EXCEPTION" in log():
            found.append(f"{name}: the app is gone (device crash {pkg} shows why)")
            adb("logcat", "-b", "crash", "-c")
            start()
            time.sleep(2)
    get = lambda ns, k: adb("shell", "settings", "get", ns, k)  # noqa: E731
    was = {"font": get("system", "font_scale"), "rot": get("system", "accelerometer_rotation"), "ur": get("system", "user_rotation"), "night": "yes" if "yes" in adb("shell", "cmd", "uimode", "night") else "no"}
    want = o.get("only", "dark,font,turn,lang,offline,back,kill").split(",")
    start()
    try:
        shot("start", 4)
        if "dark" in want:
            adb("shell", "cmd", "uimode", "night", "no" if was["night"] == "yes" else "yes")
            shot("light" if was["night"] == "yes" else "dark")
            adb("shell", "cmd", "uimode", "night", was["night"])
        if "font" in want:
            adb("shell", "settings", "put", "system", "font_scale", "1.8")
            shot("large-text", 3)
            adb("shell", "settings", "put", "system", "font_scale", "1.0" if was["font"] == "null" else was["font"])
        if "turn" in want:
            adb("shell", "settings", "put", "system", "accelerometer_rotation", "0")
            adb("shell", "settings", "put", "system", "user_rotation", "1")
            shot("turned", 3)
            adb("shell", "settings", "put", "system", "user_rotation", "0")
        if "lang" in want:
            adb("shell", "cmd", "locale", "set-app-locales", pkg, "--locales", o.get("lang", "ar"))
            shot(f"lang-{o.get('lang', 'ar')}", 3)
            adb("shell", "cmd", "locale", "set-app-locales", pkg, "--locales", "")
        if "offline" in want:
            adb("shell", "cmd", "connectivity", "airplane-mode", "enable")
            adb("shell", "am", "force-stop", pkg)
            start()
            shot("offline", 5)
            adb("shell", "cmd", "connectivity", "airplane-mode", "disable")
        if "kill" in want:
            adb("shell", "input", "keyevent", "KEYCODE_HOME")
            time.sleep(1)
            adb("shell", "am", "kill", pkg)
            start()
            shot("after-kill", 4)
    finally:
        adb("shell", "cmd", "connectivity", "airplane-mode", "disable")
        adb("shell", "settings", "put", "system", "font_scale", "1.0" if was["font"] == "null" else was["font"])
        adb("shell", "settings", "put", "system", "user_rotation", "0" if was["ur"] == "null" else was["ur"])
        adb("shell", "settings", "put", "system", "accelerometer_rotation", "1" if was["rot"] == "null" else was["rot"])
        adb("shell", "cmd", "uimode", "night", was["night"])
    h = 700
    small = [(n, im.resize((round(im.width * h / im.height), h))) for n, im in pics]
    sheet = Image.new("RGB", (sum(i.width + 16 for _, i in small) + 16, h + 48), "#e9eaec")
    x, d = 16, ImageDraw.Draw(sheet)
    for n, im in small:
        sheet.paste(im, (x, 36))
        d.text((x, 12), n, fill="#111")
        x += im.width + 16
    sheet.save(out / "sheet.png")
    print(f"{len(pics)} pictures on {out / 'sheet.png'}: look at it (cut text, unreadable in dark, wrong side in Arabic, empty offline)\n" + ("FOUND\n- " + "\n- ".join(found) if found else "no crash"))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
