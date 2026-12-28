"""Updates of every installed module (Settings > Modules): what is installed, what is the latest, the update itself,
and what has to move with it.

One row per updatable piece, tied to the module of installer.py's catalog it belongs to (the Modules page shows the
row under that module). Each piece has a check (installed / latest, read from the program itself and from its
official source) and an update (the program's own updater, winget, sdkmanager, or the app's own installer for the
portable tools in data/). Rules:

- Related pieces move together: a newer stable Android platform brings its build tools and the Gradle / JDK the
  app's compatibility table (tools/mobile.py COMPAT) names for it; a JDK that a newer platform needs comes first.
  A platform the table does not know yet is reported, never installed automatically.
- Automatic updates run once a day for pieces whose automatic switch is on (Settings, per piece). Pieces that open a
  Windows admin prompt (winget machine installs, WSL) or stop running work (Ollama, Docker) are manual by default.
- Nothing is updated while it runs (a CLI agent at work, a local model answering).
- What a winget update downloads is downloaded by the app (winget_fetch.py): progress, cancel, continued after a break.
- After an update every cached description of the machine is dropped (system/software/mobile info, the Modules
  page, the agents list), so the models, the MCP tools and the screens see the new versions at once.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from . import aside
from .config import DATA_DIR, load_settings, save_settings

STATE_FILE = DATA_DIR / "updates.json"
DAY = 86400
_lock = asyncio.Lock()
WIN = sys.platform == "win32"


# ------------------------------------------------------------------------------------------------ helpers
def _key(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4])


def _newer(latest: str, installed: str) -> bool:
    a, b = _key(latest), _key(installed)
    n = max(len(a), len(b))  # 3.0.5 and 3.0.5.0 are the same version
    return bool(latest and installed and a + (0,) * (n - len(a)) > b + (0,) * (n - len(b)))


async def _run(argv: list[str], timeout: float = 120, env: dict | None = None, cwd: str | None = None) -> tuple[int, str]:
    try:
        p = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.STDOUT, env={**os.environ, **(env or {})},
                                                 cwd=cwd, creationflags=0x08000000 if WIN else 0)
        out, _ = await asyncio.wait_for(p.communicate(), timeout)
        raw = out or b""
        text = raw.decode("utf-16-le", "replace") if raw[1:2] == b"\x00" else raw.decode("utf-8", "replace")
        return p.returncode or 0, text.replace("\x00", "")
    except asyncio.TimeoutError:
        try:
            p.kill()
        except Exception:  # noqa: BLE001
            pass
        return -1, "timeout"
    except (OSError, ValueError) as e:
        return -1, str(e)


async def _json(url: str) -> dict | list:
    import httpx
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers={"User-Agent": "aiiq-updates"}) as c:
        r = await c.get(url)
        r.raise_for_status()
        return r.json()


async def _gh_latest(repo: str) -> str:
    """The newest non-prerelease tag of a GitHub repository."""
    rel = await _json(f"https://api.github.com/repos/{repo}/releases/latest")
    return str(rel.get("tag_name") or "") if isinstance(rel, dict) else ""


def _state() -> dict:
    try:
        d = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(d: dict) -> None:
    try:
        STATE_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def _auto_cfg() -> dict:
    return dict(load_settings().get("module_updates") or {})


# ------------------------------------------------------------------------------------------------ winget
# app-related winget packages: piece id -> (catalog module, winget id pattern, name). Others on the PC are not ours.
WINGET = {
    "git": ("deps", r"Git\.Git", "Git"),
    "gh": ("deps", r"GitHub\.cli", "GitHub CLI"),
    "node": ("deps", r"OpenJS\.NodeJS(\.LTS)?", "Node.js"),
    "ffmpeg": ("ffmpeg", r"Gyan\.FFmpeg(\.\w+)?", "FFmpeg"),
    "php": ("php", r"PHP\.PHP\.\d+\.\d+", "PHP"),
    "docker": ("docker", r"Docker\.DockerDesktop", "Docker Desktop"),
    "ollama": ("ollama", r"Ollama\.Ollama", "Ollama"),
    "lmstudio": ("lmstudio", r"ElementLabs\.LMStudio", "LM Studio"),
    "cloudflared": ("deps", r"Cloudflare\.cloudflared", "cloudflared"),
    "ngrok": ("ngrok", r"Ngrok\.Ngrok", "ngrok"),
}
_WG: dict = {"at": 0.0, "list": {}}
_WG_LOCK = asyncio.Lock()


def _wg_rows(text: str) -> dict[str, tuple[str, str]]:
    """{winget id: (installed, available)} from `winget list` / `winget upgrade` tables (column positions of the
    header line; names may contain spaces)."""
    # winget redraws its first line with carriage returns: the last part is what stands there
    lines = [ln.rsplit("\r", 1)[-1] for ln in text.replace("\r\n", "\n").split("\n")]
    # the heading is the line above the rule; its words are in Windows' language, their order is always
    # Name, Id, Version, (Available), Source
    head = next((i - 1 for i, ln in enumerate(lines) if i and re.fullmatch(r"-{20,}\s*", ln)), -1)
    if head < 0:
        return {}
    cols = [m.start() for m in re.finditer(r"(?<!\S)\S", lines[head])]
    if len(cols) not in (4, 5):
        return {}
    c_id, c_ver, c_src = cols[1], cols[2], cols[-1]
    c_av = cols[3] if len(cols) == 5 else -1
    out = {}
    for ln in lines[head + 2:]:
        if len(ln) <= c_ver:
            continue
        wid = ln[c_id:c_ver].strip().split(" ")[0]
        ver = ln[c_ver:c_av if c_av > 0 else c_src if c_src > 0 else None].strip().split(" ")[0]
        av = ln[c_av:c_src if c_src > 0 else None].strip().split(" ")[0] if c_av > 0 else ""
        if wid and re.search(r"\d", ver):
            out[wid] = (ver, av if re.search(r"\d", av) else "")
    return out


async def _winget(force: bool = False) -> dict[str, tuple[str, str]]:
    if not WIN or not shutil.which("winget"):
        return {}
    async with _WG_LOCK:  # ten rows ask at once: one of them reads, the others take its answer
        if not force and time.time() - _WG["at"] < 600 and _WG["list"]:
            return _WG["list"]
        (_, lst), (_, upg) = await asyncio.gather(_run(["winget", "list", "--disable-interactivity"], 120),
                                                  _run(["winget", "upgrade", "--disable-interactivity"], 120))
        rows = _wg_rows(lst)
        for wid, (ver, av) in _wg_rows(upg).items():
            rows[wid] = (ver, av or rows.get(wid, ("", ""))[1])
        if not rows:  # winget did not answer: the last list is better than "nothing is installed"
            return _WG["list"]
        _WG.update(at=time.time(), list=rows)
        return rows


async def _check_winget(pid: str) -> dict:
    mod, pat, name = WINGET[pid]
    rows = await _winget()
    hit = next(((wid, v) for wid, v in rows.items() if re.fullmatch(pat, wid, re.I)), None)
    if not hit:
        return {"found": False}
    wid, (ver, av) = hit
    return {"found": True, "installed": ver, "latest": av or ver, "source": f"winget {wid}", "wid": wid}


async def _update_winget(pid: str, st: dict) -> tuple[bool, str]:
    wid = st.get("wid") or ""
    if not wid:
        return False, "not installed with winget"
    if pid in ("ollama", "lmstudio") and await _in_use(pid):
        return False, "busy"
    from . import winget_fetch
    version = st.get("latest") or ""
    # the user turned updates on (Settings > Modules): winget's own agreements for an already installed package
    agree = ["--disable-interactivity", "--accept-source-agreements"]
    kept = None
    _, text = await _run(["winget", "show", "--id", wid, "--exact", "--version", version, *agree], 60)
    if what := winget_fetch.parse_show(text):
        def step(done: int, total: int, speed: float) -> None:
            NOW["step"] = {"phase": "download", "done": done, "total": total, "speed": int(speed)}
        step(0, 0, 0)
        kept = winget_fetch.target(wid, version, what["sha"])
        try:
            await winget_fetch.download(what["url"], what["sha"], kept, step, _CANCEL)
            winget_fetch.keep(kept)
        except winget_fetch.Cancelled:
            return False, "cancelled"
        except Exception as e:  # noqa: BLE001 - winget may still get it its own way (a mirror, another installer)
            if "disk space" in str(e):
                return False, str(e)
        if pid in ("ollama", "lmstudio") and await _in_use(pid):
            return False, "busy"  # a task started while it was downloading
    if _CANCEL.is_set():
        return False, "cancelled"
    code, out = await _installing(_run(["winget", "upgrade", "--id", wid, "--exact", "--silent",
                                        "--accept-package-agreements", *agree], 3600))
    _WG["at"] = 0.0
    if code & 0xFFFFFFFF == 0x8A15002B:  # nothing newer applies: it is up to date
        code = 0
    if re.search(r"0x800704c7|\b(1223|1602)\b", out) or code and NOW.pop("refused", False):
        return False, "declined"  # "No" in the Windows prompt
    if kept and code == 0:
        winget_fetch.drop(kept)
    return code == 0, _said(out)


async def _installing(work) -> tuple[int, str]:
    """Runs the installer and says when Windows' own permission window is what everything waits for."""
    import psutil
    task, seen = asyncio.ensure_future(work), 0.0
    NOW.pop("refused", None)
    while not task.done():
        asks = await asyncio.to_thread(lambda: any((p.info.get("name") or "").lower() == "consent.exe"
                                                   for p in psutil.process_iter(["name"]))) if WIN else False
        if asks:
            seen = time.monotonic()
        NOW["step"] = {"phase": "admin" if asks else "install"}
        await asyncio.wait({task}, timeout=0.7)
    # It gave up as soon as that window closed: the answer was No. Each installer has its own number for it (Docker's
    # is -5), and "failed" sent the user looking for a fault that was not there.
    NOW["refused"] = bool(seen) and time.monotonic() - seen < 4
    return task.result()


def _said(out: str) -> str:
    """What a program said last, without its progress lines."""
    lines = [ln.rsplit("\r", 1)[-1].strip() for ln in out.replace("\r\n", "\n").split("\n")]
    return "\n".join([ln for ln in lines if re.search(r"\w{3}", ln)][-4:])[-600:]


async def _in_use(pid: str) -> bool:
    """A task of the app is writing with it. An update that starts by itself also leaves a model in memory alone:
    another program may be using it."""
    from .llm import localservers, router
    cfg = (load_settings().get("providers") or {}).get(pid) or {}
    if router._MAIN_ACTIVE.get(pid):
        return True
    if NOW["by_user"] or not localservers.kind_of(pid, cfg) or not await localservers._answers(cfg):
        return False
    return bool(await localservers.loaded(pid, {**cfg, "enabled": True}))


# ------------------------------------------------------------------------------------------------ CLI agents
async def _check_agent(agent: str) -> dict:
    from . import cli_updates
    st = await cli_updates.check(agent)
    if not st.get("found"):
        return {"found": False}
    return {"found": True, "installed": st.get("installed") or "", "latest": st.get("latest") or "",
            "source": "npm" if agent in ("codex", "claude") else "winget", "managed": "desktop" if st.get("desktop") else ""}


async def _update_agent(agent: str, st: dict) -> tuple[bool, str]:
    from . import cli_updates
    r = await cli_updates.update(agent)
    res = r.get("result")
    return res in ("ok", "desktop"), res if res != "failed" else (r.get("output") or "failed")


# ------------------------------------------------------------------------------------------------ Android / JDK / Gradle
def _mobile_paths() -> dict:
    try:
        return json.loads((DATA_DIR / "mobile" / "paths.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


async def _check_android() -> dict:
    """The Android SDK is not updated to a newer level: the user switches levels on / off (Settings > Modules). Each
    row: a level the app has a version set for (COMPAT) or one already installed - installed, on, verified, and its
    Gradle / JDK."""
    from . import find_tools
    from .tools import mobile
    root = mobile.sdk_root()  # no SDK yet: the levels are still listed, switching one on installs it
    have = mobile.installed_levels(root)
    on = set(mobile.enabled_levels(root))
    rows = []
    for api in sorted(set(mobile.COMPAT) | set(have), key=int, reverse=True):
        c = mobile.COMPAT.get(api) or {}
        g = c.get("gradle") or ""
        rows.append({"api": api, "installed": api in have, "on": api in on, "known": bool(c),
                     "verified": "verified" in str(c.get("status", "")), "gradle": g, "jdk": c.get("jdk") or "",
                     "agp": c.get("agp") or "", "gradle_ok": bool(g and mobile.cached_gradle(g))})
    lv = ", ".join(sorted(on, key=int)) or "-"
    return {"found": True, "installed": f"Android {lv}", "latest": f"Android {lv}", "outdated": False,
            "managed": "levels", "levels": rows, "primary": mobile.primary_level(root), "source": "sdkmanager",
            "studio": next((find_tools.studio_info(p) for p in find_tools.studios()), None), "xcode": [p.stem for p in find_tools.xcodes()], "sdk": str(root) if root.is_dir() else ""}


LEVEL_NOW: dict = {}  # the level being installed: {"api", "pct", "detail"} (the Modules page shows it on the row)


async def set_level(api: str, on: bool) -> dict:
    """Switch an Android level on / off. On: a level not installed yet gets its newest stable platform and build tools
    (sdkmanager), then the Gradle of its version set and a JDK of the major it needs; off: the level, and the Gradle
    only it uses, no longer reach the models (the files stay, switching on again is instant)."""
    from .tools import mobile
    api = str(api)
    log: list[str] = []
    async with _lock:
        if on:
            c = mobile.COMPAT.get(api)
            if not c and api not in mobile.installed_levels():
                return {"result": "unknown", "output": f"Android {api}: no version set in the app"}
            def step(frac: float, detail: str = "") -> None:
                LEVEL_NOW.update(api=api, pct=int(max(0.0, min(1.0, frac)) * 100), detail=detail)
            try:
                if api not in mobile.installed_levels():
                    step(0.0, "Android SDK")
                    log.append(await mobile.install_level(api, step))
                mobile.set_level(api, True)
                step(0.86, "Gradle / JDK")
                log += await _level_tools(api, lambda f, d="": step(0.86 + f * 0.14, d))
            except Exception as e:  # noqa: BLE001 - said on the row, the switch stays off
                return {"result": "failed", "output": str(e)[-500:]}
            finally:
                LEVEL_NOW.clear()
        else:
            mobile.set_level(api, False)
            log.append(f"Android {api} off")
    refresh_info()
    st = await check("android")
    for other in ("gradle", "jdk"):
        await check(other)
    return {**st, "result": "ok", "output": "; ".join(log)}


async def _level_tools(api: str, on=None) -> list[str]:
    """The Gradle and JDK an Android level's version set names, installed when missing."""
    from .tools import mobile
    c = mobile.COMPAT.get(api) or {}
    log = []
    g = c.get("gradle") or ""
    if g and not mobile.cached_gradle(g):
        await mobile.install_gradle(g, on=on)
        log.append(f"Gradle {g}")
    majors = [int(x) for x in re.findall(r"\d+", c.get("jdk") or "")]
    if majors:
        jh = mobile.java_home()
        cur = 0
        if jh:
            _, out = await _run([str(jh / "bin" / f"java{'.exe' if WIN else ''}"), "-version"], 30)
            cur = _jdk_major(out)
        if cur not in majors:
            await mobile.install_java(max(majors))
            log.append(f"JDK {max(majors)}")
    return log


def _jdk_major(text: str) -> int:
    m = re.search(r'version "(\d+)', text or "")
    return int(m.group(1)) if m else 0


async def _check_jdk() -> dict:
    from .tools import mobile
    jh = mobile.java_home()
    if not jh:
        return {"found": False}
    _, out = await _run([str(jh / "bin" / f"java{'.exe' if WIN else ''}"), "-version"], 30)
    m = re.search(r'version "([\d.+_]+)"', out)
    ver = m.group(1) if m else ""
    major = _jdk_major(out)
    portable = str(jh.resolve()).lower().startswith(str((DATA_DIR / "mobile" / "jdk").resolve()).lower())
    latest = ""
    try:
        osname = {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux")
        rows = await _json(f"https://api.adoptium.net/v3/assets/latest/{major}/hotspot?os={osname}&architecture=x64&image_type=jdk")
        name = (rows[0].get("version") or {}).get("openjdk_version") or rows[0].get("release_name") if rows else ""
        latest = re.sub(r"^jdk-?|[-+].*$", "", str(name or ""))  # "21.0.13.1+2-LTS" -> "21.0.13.1" (java -version form)
    except Exception:  # noqa: BLE001 - offline
        pass
    need = sorted({int(x) for lv in mobile.enabled_levels() for x in re.findall(r"\d+", (mobile.COMPAT.get(lv) or {}).get("jdk", ""))})
    wrong = bool(need) and major not in need
    return {"found": True, "installed": ver, "latest": f"JDK {max(need)}" if wrong else latest, "major": major,
            "path": str(jh), "need": need, "outdated": wrong or (portable and _newer(latest, ver)),
            "managed": "" if portable or wrong else "system", "source": "Adoptium (Temurin)"}


async def _update_jdk(st: dict) -> tuple[bool, str]:
    if st.get("need") and int(st.get("major") or 0) not in st["need"]:  # a level that is on needs another major
        from .tools import mobile
        return True, await mobile.install_java(max(st["need"]))
    return await _update_jdk_same(st)


async def _update_jdk_same(st: dict) -> tuple[bool, str]:
    """A newer build of the same major: a fresh portable Temurin next to the old one, then the app (paths.json) and the
    user's JAVA_HOME / PATH (only when they pointed at the old one) move to it; the old folder stays until the next
    start of the app is not using it (removed on the next update)."""
    from .tools import mobile
    if st.get("managed") == "system":
        return False, "system JDK: updated by its own installer"
    old = Path(st.get("path") or "")
    jdk_dir = DATA_DIR / "mobile" / "jdk"
    before = {p.name for p in jdk_dir.glob("jdk-*")}
    staging = jdk_dir / "_new"
    await aside.remove(staging)
    staging.mkdir(parents=True, exist_ok=True)
    saved = mobile.JDK_DIR
    try:
        mobile.JDK_DIR = staging  # install_java unpacks into JDK_DIR; it returns early when java_home() is fine
        osname = {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux")
        url = f"https://api.adoptium.net/v3/binary/latest/{st.get('major') or 21}/ga/{osname}/x64/jdk/hotspot/normal/eclipse"
        archive = staging / ("jdk.zip" if WIN else "jdk.tar.gz")
        await mobile._fetch(url, archive, None, "JDK")
        await aside.unpack(archive, staging)
        archive.unlink(missing_ok=True)
    except Exception as e:  # noqa: BLE001
        shutil.rmtree(staging, ignore_errors=True)
        return False, str(e)[:300]
    finally:
        mobile.JDK_DIR = saved
    new = next((p for p in staging.glob("jdk-*") if (p / "bin").is_dir()), None)
    if not new:
        shutil.rmtree(staging, ignore_errors=True)
        return False, "no JDK in the download"
    dest = jdk_dir / new.name
    if dest.exists():
        shutil.rmtree(staging, ignore_errors=True)
        return True, "already there"
    new.rename(dest)
    shutil.rmtree(staging, ignore_errors=True)
    paths = _mobile_paths()
    paths["jdk"] = str(dest)
    (DATA_DIR / "mobile" / "paths.json").write_text(json.dumps(paths, indent=1), encoding="utf-8")
    _move_user_java(old, dest)
    for name in before:  # older portable JDKs, not the one just replaced (it may still run a Gradle daemon)
        p = jdk_dir / name
        if p != old and p != dest:
            await aside.remove(p)
    return True, f"{old.name} -> {dest.name}"


def _move_user_java(old: Path, new: Path) -> None:
    """JAVA_HOME and the PATH entry of the user (HKCU) follow the new JDK, only if they pointed at the old one."""
    if not WIN or not str(old):
        return
    import ctypes
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as k:
            changed = False
            try:
                jh, kind = winreg.QueryValueEx(k, "JAVA_HOME")
                if Path(jh) == old:
                    winreg.SetValueEx(k, "JAVA_HOME", 0, kind, str(new))
                    changed = True
            except OSError:
                pass
            try:
                path, kind = winreg.QueryValueEx(k, "Path")
                parts = [str(new / "bin") if Path(p) == old / "bin" else p for p in path.split(";")]
                if ";".join(parts) != path:
                    winreg.SetValueEx(k, "Path", 0, kind, ";".join(parts))
                    changed = True
            except OSError:
                pass
        if changed:
            ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)
    except OSError:
        pass


async def _check_gradle() -> dict:
    """Gradle follows the Android levels that are on: each needs the version its set names (36 -> 8.13, 37 -> 9.6.0).
    A missing one is the update (automatic: a new app version may change a level's set), but only for the level new projects
    use and the ones the user switched on: Android Studio's android-37 alone fetched a Gradle nobody asked for (2026-12-28).
    A project of another level gets its Gradle when it is built."""
    from .tools import mobile
    if not mobile.existing_sdks() and not mobile.gradle_bin():
        return {"found": False}
    want = {a: mobile.level_gradle(a) for a in mobile.enabled_levels() if mobile.level_gradle(a)}
    have = {v for v in want.values() if mobile.cached_gradle(v)}
    g = mobile.gradle_bin()
    if not want:
        m = re.search(r"gradle-([\d.]+)", str(g or ""))
        return {"found": bool(g), "installed": m.group(1) if m else "", "latest": m.group(1) if m else "", "outdated": False}
    on, first = mobile.level_switches(), mobile.primary_level()
    want = {a: v for a, v in want.items() if a == first or on.get(a) or v in have}
    missing = sorted(set(want.values()) - have, key=_key)
    return {"found": True, "installed": ", ".join(sorted(have, key=_key)) or "-",
            "latest": ", ".join(sorted(set(want.values()), key=_key)), "outdated": bool(missing), "missing": missing,
            "per_level": want, "source": "services.gradle.org", "note": "follows Android levels"}


async def _update_gradle(st: dict) -> tuple[bool, str]:
    from .tools import mobile
    done = []
    for v in st.get("missing") or []:
        await mobile.install_gradle(v)
        done.append(v)
    return True, ", ".join(done) or "nothing missing"


# ------------------------------------------------------------------------------------------------ Flutter / Maestro / kotlinc / llama.cpp
async def _check_flutter() -> dict:
    from .tools import mobile
    fb = mobile.flutter_bin()
    if not fb:
        return {"found": False}
    _, out = await _run([str(fb), "--version", "--machine"], 240)
    m = re.search(r'"flutterVersion":\s*"([^"]+)"', out)
    ver = m.group(1) if m else ""
    latest = ""
    try:
        osname = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
        rel = await _json(f"https://storage.googleapis.com/flutter_infra_release/releases/releases_{osname}.json")
        cur = (rel.get("current_release") or {}).get("stable")
        latest = next((r.get("version") for r in rel.get("releases") or [] if r.get("hash") == cur), "")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": ver, "latest": latest, "source": "flutter.dev"}


async def _update_flutter(st: dict) -> tuple[bool, str]:
    from .tools import mobile
    fb = mobile.flutter_bin()
    own = mobile.FLUTTER_DIR in Path(fb).parents  # --force throws away changes: only in the app's own copy
    code, out = await _run([str(fb), "upgrade", *(["--force"] if own else [])], 2400)
    if code == 0:  # a newer Flutter builds with a newer NDK: now, not in the middle of the next task
        out += await mobile.flutter_parts()
    return code == 0, out[-500:]


async def _check_maestro() -> dict:
    from .tools import mobile
    exe = mobile.maestro_home() / "bin" / ("maestro.bat" if WIN else "maestro")
    if not exe.exists():
        return {"found": False}
    _, out = await _run([str(exe), "--version"], 90)
    ver = (re.findall(r"\d+\.\d+\.\d+", out) or [""])[-1]
    latest = ""
    try:
        latest = (await _gh_latest("mobile-dev-inc/maestro")).removeprefix("cli-").lstrip("v")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": ver, "latest": latest, "source": "GitHub"}


async def _update_maestro(st: dict) -> tuple[bool, str]:
    from .tools import mobile
    out = await mobile.install_maestro()
    return True, str(out)[-200:]


async def _check_kotlinc() -> dict:
    from .toolchain import kotlin_home
    home = kotlin_home()
    if not home:
        return {"found": False}
    ver = ""
    try:
        ver = (home / "build.txt").read_text(encoding="utf-8").strip().split("-")[0]
    except OSError:
        from .toolchain import KOTLINC
        ver = KOTLINC[0]
    latest = ""
    try:
        latest = (await _gh_latest("JetBrains/kotlin")).lstrip("v")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": ver, "latest": latest, "source": "GitHub"}


async def _update_kotlinc(st: dict) -> tuple[bool, str]:
    """The release zip with the checksum file GitHub publishes next to it."""
    import hashlib
    import tempfile
    import zipfile

    import httpx
    v = st.get("latest") or ""
    base = f"https://github.com/JetBrains/kotlin/releases/download/v{v}/kotlin-compiler-{v}.zip"
    bin_dir = DATA_DIR / "bin"
    async with httpx.AsyncClient(timeout=300, follow_redirects=True) as c:
        want = (await c.get(base + ".sha256")).text.split()[0].strip().lower()
        with tempfile.TemporaryDirectory(dir=bin_dir, prefix="kotlinc-") as tmp:
            z = Path(tmp) / "k.zip"
            h = hashlib.sha256()
            async with c.stream("GET", base) as r:
                r.raise_for_status()
                with open(z, "wb") as f:
                    async for chunk in r.aiter_bytes():
                        f.write(chunk)
                        h.update(chunk)
            if h.hexdigest() != want:
                return False, "checksum mismatch"
            await asyncio.to_thread(lambda: zipfile.ZipFile(z).extractall(tmp))
            await aside.remove(bin_dir / "kotlinc")
            (Path(tmp) / "kotlinc").replace(bin_dir / "kotlinc")
    return True, v


async def _gh_asset(repo: str, tag: str, name: str) -> tuple[str, str]:
    """(file name, SHA-256) of a release's file: GitHub publishes the digest beside each one. name: a pattern."""
    rel = await _json(f"https://api.github.com/repos/{repo}/releases/tags/{tag}")
    for a in rel.get("assets") or []:
        if re.fullmatch(name, a.get("name") or "") and str(a.get("digest") or "").startswith("sha256:"):
            return a["name"], a["digest"][7:]
    return "", ""


async def _check_phpstan() -> dict:
    phar, php = DATA_DIR / "bin" / "phpstan.phar", shutil.which("php")
    if not phar.is_file() or not php:
        return {"found": False}
    code, out = await _run([php, str(phar), "--version"], 60)
    m = re.search(r"\d+\.\d+\.\d+", out)
    ver, latest = m.group(0) if m else "", ""
    try:
        latest = await _gh_latest("phpstan/phpstan")
    except Exception:  # noqa: BLE001
        pass
    if latest.split(".")[0] != ver.split(".")[0]:
        latest = ""  # a new major version changes what it reports: it comes with the app
    return {"found": True, "installed": ver, "latest": latest, "source": "GitHub"}


async def _update_phpstan(st: dict) -> tuple[bool, str]:
    from . import toolchain
    v = st.get("latest") or ""
    _name, want = await _gh_asset("phpstan/phpstan", v, r"phpstan\.phar")
    if not want:
        return False, "no checksum published"
    said = await toolchain._phpstan((v, want))
    return said == "phpstan.phar", v if said == "phpstan.phar" else said


DOTNET_LIST = "https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json"


async def _check_dotnet() -> dict:
    from . import toolchain
    exe = toolchain.dotnet_exe()
    if not exe:
        return {"found": False}
    sdks = [p.parents[2].name for p in (Path(os.path.realpath(exe)).parent / "sdk").glob("*/Roslyn/bincore/csc.dll")]
    ver = max(sdks, key=_key, default="")
    if Path(exe).parent != toolchain.DOTNET_HOME:  # the user's own SDK: Visual Studio or Windows keeps it up to date
        return {"found": True, "installed": ver, "latest": "", "managed": "system", "source": "Microsoft"}
    latest = ""
    try:
        latest = str((await _json(DOTNET_LIST)).get("latest-sdk") or "")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": ver, "latest": latest, "source": "Microsoft"}


async def _update_dotnet(st: dict) -> tuple[bool, str]:
    """The newest SDK of the same LTS line, with the SHA-512 of Microsoft's release list."""
    from . import toolchain
    v, rid = st.get("latest") or "", toolchain._rid()
    for rel in (await _json(DOTNET_LIST)).get("releases") or []:
        for sdk in rel.get("sdks") or [rel.get("sdk") or {}]:
            if sdk.get("version") != v:
                continue
            ext = ".zip" if rid.startswith("win") else ".tar.gz"
            want = next((f["hash"] for f in sdk.get("files") or [] if f.get("rid") == rid and f.get("name") == f"dotnet-sdk-{rid}{ext}"), "")
            if want:
                said = await toolchain._dotnet((v, {rid: want.lower()}))
                return said == "dotnet", v if said == "dotnet" else said
    return False, "no checksum published"


SD_ASSET = {"win-x64": r"sd-.*-bin-win-cpu-x64\.zip", "linux-x64": r"sd-.*-bin-Linux-Ubuntu-[\d.]+-x86_64\.zip",
            "osx-arm64": r"sd-.*-bin-Darwin-macOS-[\d.]+-arm64\.zip"}


async def _check_sdcpp() -> dict:
    from . import toolchain
    if not toolchain.sd_program():
        return {"found": False}
    try:
        tag = json.loads((toolchain.SD_HOME / "install.json").read_text(encoding="utf-8")).get("tag") or ""
    except (OSError, ValueError):
        tag = toolchain.SDCPP[0]
    latest = ""
    try:
        latest = await _gh_latest("leejet/stable-diffusion.cpp")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": tag, "latest": latest, "source": "GitHub"}


async def _update_sdcpp(st: dict) -> tuple[bool, str]:
    from . import toolchain
    tag, rid = st.get("latest") or "", toolchain._rid()
    name, want = await _gh_asset("leejet/stable-diffusion.cpp", tag, SD_ASSET.get(rid, "-"))
    if not want:
        return False, f"no build for {rid}"
    said = await toolchain._sdcpp((tag, {rid: (name, want)}))
    return said == "sdcpp", tag if said == "sdcpp" else said


async def _check_llamacpp() -> dict:
    f = DATA_DIR / "bin" / "llama.cpp" / "install.json"
    try:
        tag = json.loads(f.read_text(encoding="utf-8")).get("tag") or ""
    except (OSError, ValueError):
        return {"found": False}
    latest = ""
    try:
        rels = await _json("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=5")
        latest = next((r["tag_name"] for r in rels if re.fullmatch(r"b\d+", r.get("tag_name") or "")), "")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": tag, "latest": latest, "source": "GitHub"}


async def _update_llamacpp(st: dict) -> tuple[bool, str]:
    root = Path(__file__).resolve().parents[1]
    try:  # the same build kind as before (cpu / vulkan); the setup downloads only when the newest tag differs
        variant = json.loads((DATA_DIR / "bin" / "llama.cpp" / "install.json").read_text(encoding="utf-8")).get("variant") or "cpu"
    except (OSError, ValueError):
        variant = "cpu"
    code, out = await _run([sys.executable, str(root / "llamacpp_setup.py"), "--variant", variant], 1800, cwd=str(root))
    return code == 0, out[-300:]


async def _check_colibri() -> dict:
    from .llm import colibri
    home = DATA_DIR / "bin" / "colibri"
    own = colibri.launcher({**colibri.config(), "dir": str(home)})
    mine = colibri.launcher()
    if not own and not mine:
        return {"found": False}
    if not own:  # the user's own copy (Settings > Providers > Colibri > folder)
        return {"found": True, "installed": str(mine.parent), "latest": "", "managed": "system", "source": "GitHub"}
    try:
        tag = json.loads((home / "install.json").read_text(encoding="utf-8")).get("tag") or ""
    except (OSError, ValueError):
        tag = ""
    latest = ""
    try:
        latest = await _gh_latest("JustVugg/colibri")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": tag, "latest": latest, "source": "GitHub JustVugg/colibri"}


async def _update_colibri(st: dict) -> tuple[bool, str]:
    from .llm import colibri
    if colibri.running():
        return False, "busy"
    root = Path(__file__).resolve().parents[1]
    code, out = await _run([sys.executable, str(root / "colibri_setup.py")], 1800, cwd=str(root), env={"AIIQ_DATA": str(DATA_DIR)})
    return code == 0, out[-300:]


# ------------------------------------------------------------------------------------------------ WSL
async def _check_wsl() -> dict:
    if not WIN or not shutil.which("wsl"):
        return {"found": False}
    code, out = await _run(["wsl", "--version"], 30)
    m = re.search(r"(\d+\.\d+\.\d+(?:\.\d+)?)", out)
    if code != 0 or not m:
        return {"found": False}
    latest = ""
    try:
        latest = await _gh_latest("microsoft/WSL")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": m.group(1), "latest": latest, "source": "GitHub microsoft/WSL"}


async def _update_wsl(st: dict) -> tuple[bool, str]:
    code, out = await _run(["wsl", "--update"], 1800)
    return code == 0, out[-400:]


async def _no_update(st: dict) -> tuple[bool, str]:
    return False, "Android levels are switched on / off, not updated"


# ------------------------------------------------------------------------------------------------ skill packs
async def _check_pack(pid: str) -> dict:
    from . import skillpacks
    if skillpacks.PACKS.get(pid, {}).get("npm"):
        from . import video_packs
        return await video_packs.check(pid)
    m = skillpacks.meta(pid)
    if not m or not skillpacks.parts(pid):
        return {"found": False}
    latest = ""
    try:
        new = await skillpacks.latest(pid)
        latest = new["date"] + (".1" if new["sha"] != m.get("sha") and new["date"] == m.get("date") else "")
    except Exception:  # noqa: BLE001
        pass
    return {"found": True, "installed": m.get("date") or "", "latest": latest, "source": f"GitHub {m.get('repo')}"}


async def _update_pack(pid: str) -> tuple[bool, str]:
    from . import skillpacks
    m = await skillpacks.install(pid)
    return True, m.get("version") or f"{m['parts']} parts, {m['date']}"


# ------------------------------------------------------------------------------------------------ registry
# id: (catalog module, name, check, update, automatic by default, admin prompt possible)
def _pieces() -> dict[str, tuple]:
    p: dict[str, tuple] = {
        "agent.codex": ("agent.codex", "Codex CLI", lambda: _check_agent("codex"), lambda s: _update_agent("codex", s), True, False),
        "agent.claude": ("agent.claude", "Claude Code", lambda: _check_agent("claude"), lambda s: _update_agent("claude", s), True, False),
        "agent.agy": ("agent.agy", "Antigravity CLI", lambda: _check_agent("agy"), lambda s: _update_agent("agy", s), True, False),
        "android": ("mobile.sdk", "Android SDK", _check_android, _no_update, False, False),
        "jdk": ("mobile.jdk", "JDK", _check_jdk, _update_jdk, True, False),
        "gradle": ("mobile.gradle", "Gradle", _check_gradle, _update_gradle, True, False),
        "kotlinc": ("mobile.kotlin", "Kotlin", _check_kotlinc, _update_kotlinc, True, False),
        "flutter": ("mobile.flutter", "Flutter SDK", _check_flutter, _update_flutter, True, False),
        "maestro": ("mobile.maestro", "Maestro", _check_maestro, _update_maestro, True, False),
        "llamacpp": ("llamacpp", "llama.cpp", _check_llamacpp, _update_llamacpp, True, False),
        "colibri": ("colibri", "Colibri", _check_colibri, _update_colibri, True, False),
        "phpstan": ("php", "PHPStan", _check_phpstan, _update_phpstan, True, False),
        "dotnet": ("dotnet", ".NET SDK", _check_dotnet, _update_dotnet, True, False),
        # a new build comes out almost every day: by hand unless switched on
        "sdcpp": ("imagegen", "stable-diffusion.cpp", _check_sdcpp, _update_sdcpp, False, False),
        "wsl": ("wsl", "WSL", _check_wsl, _update_wsl, False, True),
    }
    from . import skillpacks
    for k, v in skillpacks.PACKS.items():
        p[f"pack.{k}"] = (f"pack.{k}", v["name"], (lambda x=k: _check_pack(x)), (lambda s, x=k: _update_pack(x)), not v.get("program"), False)
    for pid, (mod, _, name) in WINGET.items():
        # winget installs for all users ask for admin; Ollama / Docker stop what runs: manual unless switched on
        p[pid] = (mod, name, (lambda x=pid: _check_winget(x)), (lambda s, x=pid: _update_winget(x, s)), False,
                  pid != "lmstudio")  # LM Studio installs for the user: no Windows prompt
    return p


# what moves with what (shown on the screen; the Android update itself installs the JDK / Gradle it needs)
RELATED = {"android": ["gradle", "jdk"], "flutter": ["jdk"], "jdk": ["gradle"], "gradle": ["jdk"], "kotlinc": ["jdk"]}


def auto_on(pid: str) -> bool:
    cfg = _auto_cfg()
    if pid in cfg.get("auto", {}):
        return bool(cfg["auto"][pid])
    if pid.startswith("agent."):  # the switch the providers page used before (2026-12-22)
        from . import external_agents as ext
        a = (ext._cfg().get(pid.split(".", 1)[1]) or {}).get("auto_update")
        if a is not None:
            return a is not False
    return bool(_pieces().get(pid, (None,) * 5)[4])


def set_auto(pid: str, on: bool) -> None:
    cfg = _auto_cfg()
    save_settings({"module_updates": {**cfg, "auto": {**(cfg.get("auto") or {}), pid: bool(on)}}})


async def check(pid: str) -> dict:
    mod, name, chk, _upd, _auto, admin = _pieces()[pid]
    try:
        r = await chk()
    except Exception as e:  # noqa: BLE001 - one piece never stops the others
        r = {"found": True, "installed": "", "latest": "", "error": str(e)[:200]}
    if r.get("found") is False:
        r = {"found": False}
    else:
        r.setdefault("outdated", _newer(r.get("latest", ""), r.get("installed", "")) and not r.get("managed"))
    r.update(id=pid, module=mod, name=name, admin=admin, related=RELATED.get(pid, []), checked_at=time.time())
    async with _state_lock():
        d = _state()
        old = d.get(pid) or {}  # a fresh check replaces the last one; a failure is said only while it is still behind
        keep = ("result_at", "updated_at") + (("result", "output") if r.get("outdated") else ())
        d[pid] = {**{k: old[k] for k in keep if k in old}, **r}
        _save_state(d)
    return d[pid]


_SL = asyncio.Lock()


def _state_lock() -> asyncio.Lock:
    return _SL


# what is at work (the page shows it whenever it is opened); step: {"phase": "download" | "install" | "admin", "done", ...}
NOW: dict = {"checking": False, "now": "", "queue": [], "step": None, "by_user": False}
_CANCEL = asyncio.Event()  # the update at work is not wanted any more


async def check_all() -> dict:
    if NOW["checking"]:
        return status()
    NOW["checking"] = True
    try:
        await _winget(force=True)
        pieces = list(_pieces())
        # sdkmanager and the network calls overlap; winget is read once above
        await asyncio.gather(*(check(p) for p in pieces), return_exceptions=True)
    finally:
        NOW["checking"] = False
    d = _state()
    d["_checked_at"] = time.time()
    _save_state(d)
    return status()


def behind() -> list[str]:
    d = _state()
    return [p for p in _pieces() if (s := d.get(p) or {}).get("found") and s.get("outdated") and not s.get("managed")]


_WORK: list = [None]


def enqueue(pids: list[str]) -> None:
    """Updates one after another, on the server: leaving the page neither stops them nor hides them."""
    NOW["queue"] += [p for p in pids if p not in NOW["queue"] and p != NOW["now"]]
    if NOW["queue"] and (_WORK[0] is None or _WORK[0].done()):
        _WORK[0] = aside.background(_work())


def cancel(pid: str) -> None:
    """Out of the queue; the one at work stops while it downloads (what is here already is used next time). An
    installer that runs is left to end: cut in the middle it would leave a half program."""
    if pid in NOW["queue"]:
        NOW["queue"].remove(pid)
    elif pid == NOW["now"] and (NOW["step"] or {}).get("phase") == "download":
        _CANCEL.set()


async def _work() -> None:
    while NOW["queue"]:
        try:
            await update(NOW["queue"][0], by_user=True)
        except Exception:  # noqa: BLE001 - the next one still gets its turn
            pass


async def update(pid: str, by_user: bool = False) -> dict:
    """One piece now, then a fresh check and fresh machine descriptions."""
    try:
        async with _lock:
            _CANCEL.clear()
            NOW.update(now=pid, step=None, by_user=by_user)
            if pid in NOW["queue"]:
                NOW["queue"].remove(pid)
            return await _update(pid)
    finally:
        if NOW["now"] == pid:
            NOW.update(now="", step=None)
        if pid in NOW["queue"]:
            NOW["queue"].remove(pid)


async def _update(pid: str) -> dict:
    st = _state().get(pid) or await check(pid)
    if not st.get("found"):
        return {**st, "result": "not_found"}
    _mod, _name, _chk, upd, _a, _adm = _pieces()[pid]
    try:
        ok, out = await upd(st)
    except Exception as e:  # noqa: BLE001
        ok, out = False, str(e)[:400]
    res = "ok" if ok else out if out in ("busy", "cancelled", "declined") else "failed"
    NOW["step"] = {"phase": "check"}
    refresh_info()
    if ok:
        try:  # a new Java, Gradle or Flutter folder: the AIQ_* variables follow it
            from . import tool_homes
            await asyncio.to_thread(tool_homes.publish)
        except Exception:  # noqa: BLE001 - the next start of the app writes them
            pass
    st = await check(pid)
    for other in RELATED.get(pid, []):  # what moved with it (JDK / Gradle after Android)
        if other in _pieces():
            await check(other)
    async with _state_lock():
        d = _state()
        d[pid] = {**d.get(pid, {}), "result": res, "result_at": time.time(), "output": out[-600:]}
        if ok:
            d[pid]["updated_at"] = time.time()
        _save_state(d)
    return d[pid]


async def daily() -> None:
    """Every few hours: check when the last check is a day old, then update what is behind and switched to automatic.
    A check made by hand no longer postpones the updates (they were skipped until a day after the last check)."""
    if time.time() - float(_state().get("_checked_at") or 0) >= DAY:
        await check_all()
    for pid in _pieces():
        st = _state().get(pid) or {}
        # agy without winget: its latest version is unknown, its own update command finds out
        due = st.get("outdated") or (pid == "agent.agy" and st.get("installed") and not st.get("latest"))
        if not (st.get("found") and due and auto_on(pid)) or st.get("managed"):
            continue
        if st.get("result") != "busy" and time.time() - float(st.get("result_at") or 0) < DAY:
            continue  # tried today
        await update(pid)


def refresh_info() -> None:
    """Every cached description of this machine is dropped: the next model request, MCP call and screen read the new
    versions (system / software info, the agents list, the Modules page)."""
    try:
        from .tools import sysinfo
        sysinfo._cache.clear()
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import external_agents as ext
        ext._FOUND.clear()
        ext._CACHE["at"] = 0
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import main
        main._MODULES["at"] = 0.0
        main._MODULES["data"] = None
    except Exception:  # noqa: BLE001
        pass


def status() -> dict:
    d = _state()
    pieces = _pieces()
    rows = []
    for pid, (mod, name, _c, _u, _a, admin) in pieces.items():
        st = d.get(pid) or {"id": pid, "module": mod, "name": name, "admin": admin}
        rows.append({**st, "id": pid, "module": mod, "name": name, "auto": auto_on(pid), "admin": admin,
                     "related": RELATED.get(pid, [])})
    return {"checked_at": d.get("_checked_at"), "items": rows, "level_now": dict(LEVEL_NOW),
            "checking": NOW["checking"], "now": NOW["now"], "queue": list(NOW["queue"]), "step": NOW["step"]}
