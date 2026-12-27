"""Every screen of the Android app a task made, opened once on the running emulator before the task ends (2026-12-25).

The pages of a site were photographed and judged, an app's screens only when the model thought of taking a picture, and then the
first one. Here the app goes through the built APK by itself: it taps each control once, follows what opens, photographs every
new screen (what stands further down, the dark theme and a tablet's width too) and notes each crash with its stack. The pictures go
to the same look as a site's pages (pagewalk.design). Only on an emulator, never on a phone; what the app had stored there is put back."""
from __future__ import annotations

import asyncio
import logging
import re
import shutil
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

log = logging.getLogger("aiiq.appwalk")
CODE = {".kt", ".java", ".xml", ".dart", ".kts", ".gradle", ".tsx", ".ts", ".jsx", ".js", ".cs"}
SCREENS, SECONDS, EACH = 14, 100, 14  # screens, time for the way through the app, controls tried on one screen
KEEP = "databases shared_prefs files app_flutter"
_BUSY: dict[str, asyncio.Lock] = {}
# Flutter's own ic_launcher.png in its five sizes (sha1): two finished apps went out with that logo (2026-12-25)
FLUTTER_ICON = ("ea2b064031f6", "7d18d43e4eb8", "45963ffb5dda", "e373f4f6fa75", "dd0452802ca0")


def built(root: Path, since: float) -> Path | None:
    """The APK this task built."""
    from ..agents import factory
    f = factory.app_file(Path(root))
    p = Path(f) if f.endswith(".apk") else None
    if p and "debug" not in p.name:  # what is tapped here is taken back afterwards, which only a debug build allows
        code = max((c.stat().st_mtime for d in ("lib", "app/src", "src", "android/app/src") for c in (Path(root) / d).rglob("*") if c.suffix.lower() in CODE), default=0.0)
        fresh = [q for d in factory.APK_DIRS if (Path(root) / d).is_dir() for q in (Path(root) / d).rglob("*debug*.apk") if "androidTest" not in q.name and q.stat().st_mtime >= max(code, since - 2)]
        p = max(fresh, key=lambda q: q.stat().st_mtime, default=p)
    return p if p and p.stat().st_mtime >= since - 2 and factory.signed(p) else None


async def _adb(serial: str, *args: str, timeout: float = 20) -> str:
    from . import mobile
    return (await mobile.adb("-s", serial, *args, timeout=timeout))[1]


async def _emulator() -> str:
    """The emulator that runs now; "" when none does (nothing is started for the look)."""
    from . import mobile
    if not mobile._which("adb") or not any(ln.startswith("emulator-") and ln.endswith("\tdevice") for ln in (await mobile.adb("devices", timeout=15))[1].splitlines()):
        return ""
    return next(ln.split()[0] for ln in (await mobile.adb("devices", timeout=15))[1].splitlines() if ln.startswith("emulator-") and ln.endswith("\tdevice"))


def _since(ctx) -> float:
    """An app an earlier task of the chat built counts as long as this one has not changed its code."""
    return ctx.started if any(Path(c).suffix.lower() in CODE for c in ctx.files_changed) else 0.0


async def ready(ctx) -> bool:
    """The device test of the factory may begin with the app's own look: the app is built and an emulator is there (one that is set up and
    not running is started, as the model would do next)."""
    from . import mobile
    if not await asyncio.to_thread(built, ctx.root, _since(ctx)):
        return False
    try:
        if not await _emulator():
            await mobile.start(mobile.AVD_NAME)
        return bool(await _emulator())
    except Exception as e:  # noqa: BLE001 - none set up here: the model's own way
        log.info("no emulator for the look: %s", str(e)[:200])
        return False


async def _package(apk: Path) -> str:
    from . import mobile
    exe = "aapt2.exe" if sys.platform == "win32" else "aapt2"
    tool = next((p for r in (mobile.sdk_root(), *mobile.existing_sdks()) for p in sorted((Path(r) / "build-tools").glob(f"*/{exe}"), reverse=True)), None)
    if not tool:
        return ""
    code, out = await mobile._run(str(tool), "dump", "packagename", str(apk), timeout=30)
    return out.strip().splitlines()[-1].strip() if not code and re.fullmatch(r"[\w.]+", out.strip().splitlines()[-1].strip()) else ""


class Screen:
    """What stands on the screen now, read from the device."""

    def __init__(self, xml: str, pkg: str):
        self.nodes, self.packages = [], set()
        at = xml.find("<?xml")
        root = ET.fromstring(xml[at:xml.rfind(">") + 1])
        for n in root.iter("node"):
            a = n.attrib
            b = [int(v) for v in re.findall(r"-?\d+", a.get("bounds", ""))]
            self.packages.add(a.get("package", ""))
            if len(b) == 4 and b[2] > b[0] and b[3] > b[1] and a.get("package") == pkg:
                words = " ".join(x for x in (a.get("text"), a.get("content-desc")) if x) or a.get("hint") or " ".join(
                    x.get("text") or x.get("content-desc") or "" for x in n.iter("node") if x is not n and (x.get("text") or x.get("content-desc")))
                self.nodes.append({"id": a.get("resource-id", "").partition("/")[2], "cls": a.get("class", "").rpartition(".")[2], "own": a.get("text", ""), "words": " ".join(words.split())[:60],
                                   "leaf": bool(a.get("text") or a.get("content-desc")) and not any(x is not n and (x.get("text") or x.get("content-desc")) for x in n.iter("node")), "off": a.get("enabled") == "false",
                                   "tap": a.get("clickable") == "true" and a.get("enabled") == "true", "edit": a.get("class", "").endswith("EditText"), "scroll": a.get("scrollable") == "true", "b": b})
        self.ours = bool(self.nodes)

    def key(self, act: str) -> str:
        """The same screen with other rows in its list is the same screen."""
        ids = sorted({n["id"] for n in self.nodes if n["id"] and n["id"] not in ("content", "statusBarBackground", "navigationBarBackground", "action_bar_root")})
        if len(ids) < 3:
            # Flutter says its texts as descriptions: with the text alone all of an app's screens were one (2026-12-26)
            ids += sorted({t[:30] for n in self.nodes if (t := n["own"] or n["leaf"] and n["words"]) and not re.search(r"\d", t)})[:8]
        return act + "|" + ",".join(ids)

    def taps(self) -> list[tuple]:
        out, had = [], {}
        for n in self.nodes:
            if n["tap"] and not n["edit"]:
                k = (n["id"] or n["cls"], "" if n["id"] and had.get(n["id"]) else n["words"])
                had[n["id"]] = had.get(n["id"], 0) + 1
                if had[n["id"]] <= (2 if n["id"] else 99) and k not in out:  # two rows of a list open the same kind of screen
                    out.append(k)
        return out[:EACH]

    def spot(self, k: tuple) -> tuple[int, int] | None:
        hit = next((n for n in self.nodes if n["tap"] and (n["id"] or n["cls"]) == k[0] and (not k[1] or n["words"] == k[1])), None) \
            or next((n for n in self.nodes if n["tap"] and n["id"] and n["id"] == k[0]), None)
        return ((hit["b"][0] + hit["b"][2]) // 2, (hit["b"][1] + hit["b"][3]) // 2) if hit else None

    def label(self, k: tuple) -> str:
        n = next((n for n in self.nodes if (n["id"] or n["cls"]) == k[0] and (not k[1] or n["words"] == k[1])), None)
        return (n and n["words"][:28]) or k[0]


def faint(png: Path, screen: Screen) -> list[tuple[str, str, str]]:
    """Writing that has nearly the colour of its ground, measured on the picture of the screen: (its colour, the ground, where).
    A finished water app showed "1 bardak" dark on a dark card after two looks at its design; the pages of a site are measured
    the same way in the browser (pagewalk.LOOK_JS, 1.9). Flutter gives one element for a whole card, so the lines are found here."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return []
    im = cv2.imdecode(np.frombuffer(png.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        return []

    def lum(c) -> float:
        c = np.asarray(c, float) / 255
        c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        return float(.0722 * c[0] + .7152 * c[1] + .2126 * c[2])
    ground = cv2.medianBlur(im, 71)
    off = np.abs(im.astype(np.int16) - ground).max(2)
    ink = (off > 7).astype(np.uint8)
    letters, boxes = np.zeros_like(ink), []
    for x, y, w, h, area in cv2.connectedComponentsWithStats(ink, connectivity=8)[2][1:].tolist():
        if 12 <= h <= 110 and (3 <= w <= 110 and .12 * w * h <= area <= .8 * w * h or 2 <= w <= 14 and h > w * 1.5):
            boxes.append((x, y, w, h))
            letters[y:y + h, x:x + w] = 1
    _, label, lines, _ = cv2.connectedComponentsWithStats(cv2.dilate(letters, np.ones((1, 33), np.uint8)), connectivity=8)
    count = [0] * len(lines)
    for x, y, w, h in boxes:
        count[label[y, x]] += 1
    out = []
    for i, (x, y, w, h, _) in enumerate(lines.tolist()):
        if not i or count[i] < 3 or w < h * 1.1:
            continue
        cx, cy = x + w / 2, y + h / 2
        at = min((n for n in screen.nodes if n["leaf"] and n["b"][0] <= cx <= n["b"][2] and n["b"][1] <= cy <= n["b"][3]),
                 key=lambda n: (n["b"][2] - n["b"][0]) * (n["b"][3] - n["b"][1]), default=None)
        if not at or at["off"] or at["cls"] == "ImageView" and not at["words"]:
            continue
        under = ground[y:y + h, x:x + w].reshape(-1, 3)
        if under.std(0).max() > 12:  # a photo or a gradient below it: not certain
            continue
        far, here = off[y:y + h, x:x + w], ink[y:y + h, x:x + w] > 0
        text, base = np.median(im[y:y + h, x:x + w][here & (far >= np.percentile(far[here], 80))], 0), np.median(under, 0)
        lo, hi = sorted((lum(text), lum(base)))
        if 1.04 < (hi + .05) / (lo + .05) < 1.95:
            code = lambda c: "#" + "".join(f"{int(v):02X}" for v in c[::-1])  # noqa: E731
            side = "left" if cx < at["b"][0] + (at["b"][2] - at["b"][0]) / 3 else "right" if cx > at["b"][2] - (at["b"][2] - at["b"][0]) / 3 else "middle"
            out.append((code(text), code(base), f'"{at["words"][:44]}"' + (f" ({side}, {round((cy - at['b'][1]) / 4)} px down)" if at["b"][3] - at["b"][1] > h * 2.2 else "")))
    return out


def template_icon(root: Path) -> str:
    """The app folder whose launcher icon is still the framework's logo ("" = it has its own)."""
    import hashlib
    for main in [d for pat in ("android/app/src/main", "*/android/app/src/main") for d in Path(root).glob(pat)]:
        for p in main.glob("res/mipmap-*/ic_launcher.png"):
            if hashlib.sha1(p.read_bytes()).hexdigest().startswith(FLUTTER_ICON):
                return main.parents[2].relative_to(root).as_posix()
    return ""


def template_name(root: Path) -> str:
    """The label `flutter create` wrote (the package's own name: "damla", "su_takip") still stands under the icon; "" when not."""
    for spec in [root / "pubspec.yaml", *root.glob("*/pubspec.yaml")]:
        main = spec.parent / "android/app/src/main/AndroidManifest.xml"
        if spec.is_file() and main.is_file() and (name := re.search(r"(?m)^name:\s*(\w+)\s*$", spec.read_text("utf-8", "replace"))):
            if f'android:label="{name[1]}"' in main.read_text("utf-8", "replace"):
                return f'{name[1]}" ({main.relative_to(root).as_posix()}'
    return ""


async def for_ctx(ctx, look: dict) -> list[str]:
    """The screens of the app this task built: what is wrong for certain (crashes); the pictures go into look["shots"]."""
    from ..agents import factory
    try:
        whole = getattr(ctx, "whole_look", False)
        if not whole and not any(Path(c).suffix.lower() in CODE for c in ctx.files_changed) or not (apk := await asyncio.to_thread(built, ctx.root, _since(ctx) if whole else ctx.started)):
            return []
        logo = await asyncio.to_thread(template_icon, Path(ctx.root))
        icon = [f"the app's launcher icon is still Flutter's own logo: draw one that fits this app as icon.svg, then mobile_env action=generate_icons "
                f"source=icon.svg project={logo} and build again"] if logo else []
        if label := await asyncio.to_thread(template_name, Path(ctx.root)):
            icon.append(f'the name under the app\'s icon is still the project\'s own "{label}, android:label): write the app\'s name there as its people should read it, and build again')
        serial = await _emulator()
        if not serial:
            return icon
        look["kind"], look["kit"] = "app", await asyncio.to_thread(factory.app_kit, Path(ctx.root))
        async with _BUSY.setdefault(serial, asyncio.Lock()):
            return await asyncio.wait_for(_walk(ctx, serial, apk, look), SECONDS + 140) + icon
    except Exception as e:  # noqa: BLE001 - not looked at: nothing is claimed
        log.info("app not opened: %s: %s", type(e).__name__, str(e)[:300])
        return []


async def _walk(ctx, serial: str, apk: Path, look: dict) -> list[str]:
    from . import devices
    pkg = await _package(apk)
    if not pkg:
        return []
    since, t0, found = await devices._device_time(serial) or "01-01 00:00:00.000", time.monotonic(), {}
    said = await _adb(serial, "install", "-r", "-t", "-d", str(apk), timeout=120)
    if "Success" not in said:
        return [f"the built APK does not install on {serial}: {said.strip()[-300:]}"]
    kept = "aiiq-kept" in await _adb(serial, "shell", f"run-as {pkg} sh -c 'mkdir -p cache; tar -cf cache/aiiq.tar $(ls -d {KEEP} 2>/dev/null); test -s cache/aiiq.tar && echo aiiq-kept'", timeout=30)
    night = "yes" in (await _adb(serial, "shell", "cmd uimode night")).lower()
    box = Path(tempfile.mkdtemp(prefix="aiiq_app_"))

    known: dict[str, tuple[Screen, str]] = {}  # picture -> what stands on it

    async def still() -> str:
        """The picture's sum (without the bar with the clock) as soon as it no longer moves: 0.2 s, reading a screen takes 2."""
        old, end = "", time.monotonic() + 1.8
        while time.monotonic() < end:
            new = (await _adb(serial, "shell", "screencap | tail -c +700000 | md5sum")).split()[:1]
            if new and new[0] == old:
                return old
            old = new[0] if new else ""
            await asyncio.sleep(0.12)
        return ""

    async def read(tries: int = 3) -> tuple[Screen | None, str]:
        mark = await still()
        if mark in known:
            return known[mark]
        for _ in range(tries):
            xml = await _adb(serial, "exec-out", "uiautomator", "dump", "/dev/tty", timeout=20)
            try:
                s = Screen(xml[:xml.rfind("</hierarchy>") + 12], pkg)
            except (ET.ParseError, ValueError):
                await asyncio.sleep(0.5)
                continue
            top = re.search(r"(?:mResumedActivity|topResumedActivity).*?\s([\w.]+)/([\w.$]+)", await _adb(serial, "shell", "dumpsys activity activities | grep -E 'ResumedActivity'"))
            out = s, (top[2].rpartition(".")[2] if top and top[1] == pkg else "")
            if mark and s.ours:
                known[mark] = out
            return out
        return None, ""

    dense = int((re.findall(r"\d+", await _adb(serial, "shell", "wm density")) or ["420"])[-1])
    pale: dict[tuple[str, str], list[str]] = {}  # (colour, ground) -> where

    async def photo(name: str, s: Screen) -> None:
        p = box / "s.png"
        from . import mobile
        await mobile.screenshot(p, serial, 20)
        try:
            for text, base, where in await asyncio.to_thread(faint, p, s):
                pale.setdefault((text, base), []).append(f"{name}: {where}")
        except Exception as e:  # noqa: BLE001 - not measured
            log.info("text colours of %s not measured: %s", name, str(e)[:200])

        def small() -> bytes:
            import io

            from PIL import Image
            with Image.open(p) as im:
                buf = io.BytesIO()
                im = im.convert("RGB")
                im.thumbnail((1000, 1300))
                im.save(buf, "JPEG", quality=84)
                return buf.getvalue()
        look["shots"].append((name, await asyncio.to_thread(small)))
        dp = lambda v: round(v * 160 / dense)  # noqa: E731
        look.setdefault("map", {})[name.rsplit(" (", 1)[0]] = {"app": [(n["words"], f'"{n["words"]}" {n["cls"]} {dp(n["b"][2] - n["b"][0])}x{dp(n["b"][3] - n["b"][1])} at {dp(n["b"][0])},{dp(n["b"][1])}')
                                                               for n in s.nodes if n["words"] and (n["leaf"] or n["tap"])][:20]} if name.endswith("(phone)") or name.rsplit(" (", 1)[0] not in look["map"] else look["map"][name.rsplit(" (", 1)[0]]

    async def fell(where: str) -> bool:
        nonlocal since
        why = await devices.crash(ctx, serial, since, pkg)
        if why:
            found.setdefault(re.sub(r"^\S+ CRASHED on \S+:\s*", "", why)[:900], where)
            since = await devices._device_time(serial) or since
        return bool(why)

    first: set[str] = set()  # pictures of the app's first screen

    async def open_(path: list[tuple]) -> tuple[Screen | None, str]:
        if (mark := await still()) not in first:
            await _adb(serial, "shell", f"am force-stop {pkg}; monkey -p {pkg} -c android.intent.category.LAUNCHER 1")
            await asyncio.sleep(1.2)
            mark = await still()
        s, act = await read()
        if s and s.ours and mark in known:
            first.add(mark)
        for k in path:
            if not s or not (at := s.spot(k)):
                return None, ""
            await _adb(serial, "shell", f"input tap {at[0]} {at[1]}")
            await asyncio.sleep(0.25)
            s, act = await read()
        return s, act

    seen: dict[str, tuple[str, list[tuple]]] = {}  # screen -> (its name, the way to it)
    try:
        await _adb(serial, "shell", "cmd uimode night no")
        todo: list[tuple[list[tuple], str]] = [([], "Start")]
        while todo and len(seen) < SCREENS and time.monotonic() - t0 < SECONDS:
            path, name = todo.pop(0)
            s, act = await open_(path)
            if await fell(name) or not s or not s.ours:
                continue
            here = s.key(act)
            if here not in seen:
                seen[here] = (name, path)
                look["opened"], look["page"] = len(seen), name
                await photo(f"{name} (phone)", s)
                if any(n["scroll"] and n["b"][3] - n["b"][1] > 500 for n in s.nodes):
                    await _adb(serial, "shell", "input swipe 540 1700 540 500 250")
                    await asyncio.sleep(0.4)
                    lower, _ = await read(1)
                    if lower and [n["words"] for n in lower.nodes] != [n["words"] for n in s.nodes]:
                        await photo(f"{name} (phone, further down)", lower)
                    s, _ = await open_(path)
                    if not s:
                        continue
            for k in s.taps():
                if len(seen) >= SCREENS or time.monotonic() - t0 > SECONDS:
                    break
                if not (at := s.spot(k)):
                    continue
                label = s.label(k)
                await _adb(serial, "shell", f"input tap {at[0]} {at[1]}")
                await asyncio.sleep(0.25)
                new, act2 = await read()
                if await fell(f"{name}, after a tap on '{label}'"):
                    s = (await open_(path))[0] or s
                    continue
                if new and new.ours and (k2 := new.key(act2)) not in seen:
                    way = [*path, k]
                    title = f"{name} > {label}" if name != "Start" else label
                    seen[k2] = (title, way)
                    look["opened"], look["page"] = len(seen), title
                    await photo(f"{title} (phone)", new)
                    if len(way) < 3:
                        todo.append((way, title))
                above = next((k2 for k2, (_, p) in seen.items() if path and p == path[:-1]), "")
                if new and above and new.key(act2) == above and (up := new.spot(path[-1])):  # a choice closed its own window: opened again, "back" would leave the app
                    await _adb(serial, "shell", f"input tap {up[0]} {up[1]}")
                    await asyncio.sleep(0.25)
                    s, act = await read()
                    if not s or s.key(act) != here:
                        s, _ = await open_(path)
                    if not s:
                        break
                elif not new or new.key(act2) != here:
                    await _adb(serial, "shell", "input keyevent 4")
                    await asyncio.sleep(0.25)
                    back, act3 = await read()
                    if not back or not back.ours or back.key(act3) != here:
                        back, _ = await open_(path)
                    if not back:
                        break
                    s = back
                else:
                    s = new
        ways = list(seen.values())
        if kept:  # the walk had chosen "dark" in the app's own settings, and every picture of the tablet was dark
            await _adb(serial, "shell", f"am force-stop {pkg}; run-as {pkg} sh -c 'cp cache/aiiq.tar cache/aiiq2.tar; rm -rf {KEEP}; tar -xf cache/aiiq.tar; mv cache/aiiq2.tar cache/aiiq.tar'", timeout=30)
        for theme, size, some in (("dark", "", ways[:4]), ("tablet", "wm size 1600x2560; wm density 280", ways[:5])):
            await _adb(serial, "shell", "cmd uimode night yes" if theme == "dark" else f"cmd uimode night no; {size}")
            await asyncio.sleep(1.5)
            for name, way in some:
                if time.monotonic() - t0 > SECONDS + 70:
                    break
                s, _ = await open_(way)
                if s and s.ours and not await fell(f"{name} ({theme})"):
                    await photo(f"{name} ({'phone, dark theme' if theme == 'dark' else 'tablet'})", s)
                    if way:
                        await _adb(serial, "shell", "input keyevent 4")
                        await asyncio.sleep(0.25)
        log.info("app %s: %d screens, %d pictures in %.0f s, %d crash(es)", pkg, len(seen), len(look["shots"]), time.monotonic() - t0, len(found))
    finally:
        await _adb(serial, "shell", f"wm size reset; wm density reset; cmd uimode night {'yes' if night else 'no'}; am force-stop {pkg}")
        if kept:  # what was tapped here is not the user's
            await _adb(serial, "shell", f"run-as {pkg} sh -c 'rm -rf {KEEP}; tar -xf cache/aiiq.tar; rm cache/aiiq.tar'", timeout=30)
        await asyncio.to_thread(shutil.rmtree, box, True)
    return [f"{where}: the app falls over here:\n{why}" for why, where in found.items()][:6] + [
        f"hardly readable, the text has nearly the colour of its ground: {text} on {base} at {'; '.join(list(dict.fromkeys(where))[:4])}" for (text, base), where in list(pale.items())[:6]]
