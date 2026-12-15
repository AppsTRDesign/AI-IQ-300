"""AI IQ 300 setup wizard: a local page served by the Python standard library that runs installer.py's own steps.

The page (index.html / app.js / style.css / i18n.json) walks through language, required tools, optional modules,
summary, install and finish. Progress is the installer's own step state plus the bytes the network adapters really
received since the install started, so "downloaded / total / remaining" follows the download, not a fixed budget.

The same page is the in-app package manager: the app starts `installer.py --wizard --manage` and opens the URL it
prints, so the wizard and the app always show the same catalog and run the same steps.

Only 127.0.0.1, a random port and a per-run token in every API call: other pages in the browser cannot drive it."""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANGS = ("tr", "en", "ja", "zh", "ar", "pt", "fr")
CORE_STEPS = ("deps", "venv", "pip", "browser", "npm", "build")
# Download sizes of the required tools (MB, the installers winget / Homebrew fetch); a found tool downloads nothing.
DEP_MB = {"git": 68, "gh": 14, "node": 31, "ffmpeg": 95}


# --- bytes received by this computer (all adapters, loopback excluded) ----------------------------------------------
def rx_bytes() -> int | None:
    try:
        if os.name == "nt":
            out = subprocess.run(["netstat", "-e"], capture_output=True, text=True, timeout=8,
                                 creationflags=0x08000000).stdout  # CREATE_NO_WINDOW
            for line in out.splitlines():
                nums = re.findall(r"\d+", line)
                if len(nums) == 2 and int(nums[0]) > 1000:
                    return int(nums[0])  # the first line with two large numbers: bytes received / sent
            return None
        if sys.platform == "darwin":
            out = subprocess.run(["netstat", "-ib"], capture_output=True, text=True, timeout=8).stdout
            seen, total = set(), 0
            for line in out.splitlines()[1:]:
                cols = line.split()
                if len(cols) >= 10 and cols[2].startswith("<Link#") and not cols[0].startswith("lo") and cols[0] not in seen:
                    seen.add(cols[0])
                    total += int(cols[6]) if cols[6].isdigit() else 0
            return total
        total = 0
        for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
            name, _, rest = line.partition(":")
            if name.strip() != "lo":
                total += int(rest.split()[0])
        return total
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


class Meter:
    """Bytes downloaded since start() and the speed over the last ~8 s.

    The counters are summed sample by sample: Windows `netstat -e` gives a 32-bit counter that starts again at 0 after
    4.29 GB (a 600 MB Docker download on a machine at 3 GB showed "0 MB" and no speed for the whole step)."""

    WRAP = 2 ** 32

    def __init__(self) -> None:
        self.base = None
        self.last = None
        self.now = 0
        self.samples: list[tuple[float, int]] = []
        self.on = False

    def start(self) -> None:
        self.base = self.last = rx_bytes()
        self.now = 0
        self.samples = [(time.monotonic(), 0)]
        self.on = self.base is not None
        if self.on:
            threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while self.on:
            time.sleep(1)
            v = rx_bytes()
            if v is None or self.last is None:
                continue
            step = v - self.last
            if step < 0:  # a 32-bit counter went round; a reset adapter (step far below -WRAP/2) adds nothing
                step = step + self.WRAP if self.last < self.WRAP and -step > self.WRAP // 2 else 0
            self.last = v
            self.now += step
            self.samples.append((time.monotonic(), self.now))
            self.samples = [s for s in self.samples if s[0] >= time.monotonic() - 8]

    def speed(self) -> float:
        if len(self.samples) < 2:
            return 0.0
        (t0, b0), (t1, b1) = self.samples[0], self.samples[-1]
        return (b1 - b0) / (t1 - t0) if t1 > t0 else 0.0


# --- the install run ------------------------------------------------------------------------------------------------
class Run:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.ui = None
        self.steps: list = []
        self.mb: dict[str, float] = {}
        self.state = "idle"  # idle · running · done · failed
        self.notes: list[str] = []
        self.log: list[str] = []
        self.meter = Meter()
        self.t0 = 0.0
        self.t1 = 0.0
        self.total_mb = 0.0
        self.log_file = ""
        self.step_key = ""  # the step the byte mark below belongs to
        self.step_mark = 0  # meter bytes when that step started


def make_ui(I, run: Run):  # noqa: N803 - the installer module
    class WebUI(I.UI):
        """The installer's own dashboard state without the terminal drawing; the page polls it."""

        def draw(self) -> None:
            pass

        def clear(self) -> None:
            pass

        def line(self, text: str) -> None:
            super().line(text)
            t = text.rstrip()
            if t:
                with run.lock:
                    run.log.append(t[:400])
                    del run.log[:-300]

        def result(self, s) -> None:
            mark = {"ok": "[OK]", "warn": "[!]", "fail": "[X]", "skip": "[-]"}.get(s.state, "")
            print(f" {mark} {I.tr(s.key)}  {I.fmt(s.secs)}  {s.note}".rstrip(), flush=True)

    return WebUI


def step_mb(I, key: str, chosen: set[str], sizes: dict[str, float]) -> float:  # noqa: N803
    """The download a step brings, from the module sizes the catalog / registry give."""
    by_step = {"deps": ["deps"], "ffmpeg": ["ffmpeg"], "pip": ["core"], "tools": ["php"], "wsl": ["wsl"],
               "searxng": ["searxng"], "docker": ["docker"], "java": ["java.env"], "voices": ["voices"],
               "llamacpp": ["llamacpp"], "agents": ["agents"]}
    if key == "mobile":
        return sum(sizes.get(m, 0) for m in chosen if m.startswith("mobile."))
    if key == "tts":
        return sum(sizes.get(m, 0) for m in chosen if m.startswith("tts."))
    if key == "pip":
        return sizes.get("core", 0) * 0.55
    if key == "browser":
        return sizes.get("core", 0) * 0.3
    if key == "npm":
        return sizes.get("core", 0) * 0.15
    return sum(sizes.get(m, 0) for m in by_step.get(key, []))


def start_install(I, run: Run, chosen: set[str], profile: str, manage: bool, sizes: dict[str, float],  # noqa: N803
                  remove: list[str] | None = None) -> None:
    I.LOG_DIR.mkdir(parents=True, exist_ok=True)
    steps, choices, verified, notes = I.build_plan(chosen, profile)
    info_core = sizes.get("core", 1) == 0
    if manage and info_core:  # the app is running from this venv: never rebuild it under itself
        for s in steps:
            if s.key in CORE_STEPS and s.state != "skip":
                s.state, s.note = "skip", "app"
    before = I.previous()
    state = I.restore(steps, choices)
    if remove:  # the module manager's removals run first, after restore (a removal is never "already done")
        steps[:0] = I.removal_steps(remove)
    if manage:  # the module manager adds to an install: the console installer's resume choices stay as they were
        if before.get("choices"):
            state["choices"] = before["choices"]
        state["complete"] = True
        I.atomic_json(I.STATE, state)
    ui = make_ui(I, run)(steps)
    with run.lock:
        run.ui, run.steps, run.notes = ui, steps, notes + verified
        run.mb = {s.key: step_mb(I, s.key, chosen, sizes) for s in steps}
        run.total_mb = sum(v for k, v in run.mb.items() if next(s for s in steps if s.key == k).state == "wait")
        run.state, run.t0, run.log_file = "running", time.monotonic(), ui.log.name
    run.meter.start()

    def work() -> None:
        ok = False
        try:
            ok = ui.run(state)
        except Exception as e:  # noqa: BLE001 - shown on the page, the console keeps the trace
            ui.line(f"[X] {type(e).__name__}: {e}")
        finally:
            try:
                ui.log.close()
            except OSError:
                pass
            run.meter.on = False
            if ok:
                if not manage:
                    I.save_profile(profile)
                if not any(s.state == "warn" for s in steps):
                    state["complete"] = True
                    I.atomic_json(I.STATE, state)
            with run.lock:
                run.state, run.t1 = ("done" if ok else "failed"), time.monotonic()
            print(" " + ("[OK] Setup finished" if ok else "[X] Setup stopped") + f" · {ui.log.name}", flush=True)

    threading.Thread(target=work, daemon=True).start()


def progress(I, run: Run) -> dict:  # noqa: N803
    with run.lock:
        ui, steps = run.ui, list(run.steps)
        if not ui:
            return {"state": run.state}
        now = time.monotonic()
        active = [s for s in steps if s.state != "skip"] or steps
        cur = ui.cur
        if cur and run.step_key != cur.key:
            run.step_key, run.step_mark = cur.key, run.meter.now
        step_mb_got = (run.meter.now - run.step_mark) / 1e6 if cur else 0.0
        cur_mb = run.mb.get(cur.key, 0) if cur else 0
        # winget / npm often print no percentage: a download step then moves with the bytes it has received
        # (up to 90 %, the rest is the install itself)
        sub = ui.sub if cur else 0.0
        if cur and cur_mb >= 5 and step_mb_got > 0.5:
            sub = max(sub, min(0.9, step_mb_got / cur_mb * 0.9))
        total_w = sum(s.weight for s in active) or 1
        done_w = sum(s.weight for s in active if s.state in ("ok", "warn", "fail"))
        frac = (done_w + (cur.weight * sub if cur else 0)) / total_w
        elapsed_step = now - ui.cur_t if cur else 0
        left = I.UI.remaining(elapsed_step, sub, cur.weight) if cur else 0
        future = sum(s.weight for s in active if s.state == "wait" and s is not cur)
        eta_w = None if left is None else left + future
        got_mb = run.meter.now / 1e6
        speed = run.meter.speed()
        done_mb = sum(run.mb.get(s.key, 0) for s in active if s.state in ("ok", "warn"))
        total = max(run.total_mb, got_mb)
        # bytes left: what the steps still to come bring, plus what the current step has not received yet
        cur_left = max(0.0, cur_mb - step_mb_got) if step_mb_got > 0.5 else cur_mb * (1 - (ui.part if ui.package else sub))
        bytes_left = max(0.0, sum(run.mb.get(s.key, 0) for s in active if s.state == "wait" and s is not cur)
                         + max(0.0, cur_left))
        eta_b = bytes_left * 1e6 / speed if speed > 50_000 else None
        eta = max(x for x in (eta_w, eta_b) if x is not None) if (eta_w is not None or eta_b is not None) else None
        if run.state != "running":
            eta, frac = 0, 1.0 if run.state == "done" else frac
        return {
            "state": run.state, "fraction": round(min(1.0, frac), 4), "elapsed": round((run.t1 or now) - run.t0),
            "eta": None if eta is None else round(eta), "downloaded_mb": round(got_mb, 1),
            "total_mb": round(total, 1), "done_mb": round(done_mb, 1), "speed_mbs": round(speed / 1e6, 2),
            "measured": run.meter.base is not None,
            "current": None if not cur else {"key": cur.key, "title": I.tr(cur.key), "sub": round(sub, 4),
                                            "got_mb": round(step_mb_got, 1), "mb": round(cur_mb),
                                            "part": round(ui.part, 4), "item": ui.item, "package": ui.package,
                                            "last": ui.last[:240], "eta": None if left is None else round(left)},
            "steps": [{"key": s.key, "title": I.tr(s.key), "state": s.state, "note": s.note, "secs": round(s.secs),
                       "mb": round(run.mb.get(s.key, 0)), "weight": round(s.weight),
                       "children": [{"label": c[0], "secs": round(c[1]), "code": c[2]} for c in s.children[-6:]]}
                      for s in steps],
            "log": run.log[-80:], "log_file": run.log_file, "notes": run.notes,
        }


# --- what is here, what can be chosen ---------------------------------------------------------------------------------
def dep_rows(I) -> list[dict]:  # noqa: N803
    I.refresh_path()
    rows = [{"id": "python", "version": sys.version.split()[0], "ok": sys.version_info[:2] == (3, 12), "mb": 0}]
    for name in ("git", "gh", "node"):
        v = I.dep_version(name)
        rows.append({"id": name, "version": v, "ok": bool(v), "mb": 0 if v else DEP_MB[name]})
    return rows


def catalog_state(I, manage: bool) -> dict:  # noqa: N803
    names = I.tr("tts_names").split()
    info = I.detect()
    deps = dep_rows(I)
    info["deps"] = all(d["ok"] for d in deps)
    info["ffmpeg"] = bool(I.dep_version("ffmpeg"))
    packs = I.pack_table()
    gb = I.nvidia_gb()
    groups = I.catalog.build("en", names, packs, info)
    tiers = I.catalog.tts_tiers(names)
    out_groups = []
    for g in groups:
        items = []
        for it in g.items:
            mb = it.mb
            if it.id == "deps":
                mb = sum(d["mb"] for d in deps)
            row = {"id": it.id, "mb": mb, "minutes": it.minutes, "locked": it.locked, "needs": list(it.needs or ()),
                   "label": it.title}
            if it.id.startswith("tts."):
                n = it.id[4:]
                p = packs.get(n) or {}
                row.update(tier=tiers.get(n), fit=p.get("fit"), pack=p.get("label") or n)
            items.append(row)
        out_groups.append({"id": g.id, "items": items})
    sets = I.catalog.presets(I.PROFILES, names, bool(gb))
    installed = installed_modules(info, names)
    try:
        prof = json.loads(I.PROFILE_FILE.read_text(encoding="utf-8")).get("profile")
    except (OSError, ValueError, AttributeError):
        prof = None
    disk = shutil.disk_usage(I.ROOT)
    return {
        "platform": "windows" if os.name == "nt" else "macos" if sys.platform == "darwin" else "linux",
        "version": (I.ROOT / "VERSION").read_text(encoding="utf-8").strip() if (I.ROOT / "VERSION").exists() else "",
        "root": str(I.ROOT), "free_gb": round(disk.free / 1e9, 1), "nvidia_gb": gb, "manage": manage,
        "deps": deps, "groups": out_groups, "installed": sorted(installed),
        "removable": sorted(m for m in installed if I.removable(m)), "profile": prof or "ultimate",
        "presets": {k: sorted(v) for k, v in sets.items()}, "profile_order": list(I.PROFILE_ORDER),
        "offline": bool(I.net_problem(1)), "lang": I.LANG,
        "admin_needed": ["wsl", "docker"] if os.name == "nt" else [],
    }


def installed_modules(info: dict, names: list[str]) -> set[str]:
    mob = info.get("mobile") or {}
    w = info.get("wsl") or {}
    have = {"deps"} if info.get("deps") else set()
    for key, ok in (("core", info.get("core")), ("php", info.get("php")), ("wsl", w.get("ready")),
                    ("searxng", info.get("searxng")), ("docker", info.get("docker")), ("java.env", info.get("java_env")),
                    ("voices", info.get("voices")), ("llamacpp", info.get("llamacpp")), ("ffmpeg", info.get("ffmpeg")),
                    ("mobile.sdk", mob.get("sdk_found") and mob.get("jdk")), ("mobile.emulator", mob.get("images")),
                    ("mobile.maestro", mob.get("maestro")), ("agents", info.get("agents"))):
        if ok:
            have.add(key)
    have |= {f"tts.{n}" for n in (info.get("tts") or set())}
    return have


# --- HTTP -------------------------------------------------------------------------------------------------------------
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png"}


def serve(I, manage: bool = False, open_window: bool = True) -> int:  # noqa: N803
    token = secrets.token_urlsafe(18)
    run = Run()
    cache: dict = {}
    seen = [time.monotonic()]
    logo = I.ROOT / "frontend" / "public" / "favicon.svg"

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a) -> None:
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, data, code: int = 200) -> None:
            self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), TYPES[".json"])

        def _authed(self) -> bool:
            host = (self.headers.get("Host") or "").split(":")[0]
            return host in ("127.0.0.1", "localhost") and secrets.compare_digest(self.headers.get("X-Token", ""), token)

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                return self._send(200, (HERE / "index.html").read_bytes(), TYPES[".html"])
            if path == "/logo.svg" and logo.is_file():
                return self._send(200, logo.read_bytes(), TYPES[".svg"])
            if path in ("/app.js", "/style.css", "/i18n.json"):
                f = HERE / path[1:]
                return self._send(200, f.read_bytes(), TYPES[f.suffix])
            if not path.startswith("/api/"):
                return self._send(404, b"not found", "text/plain")
            if not self._authed():
                return self._json({"error": "token"}, 403)
            seen[0] = time.monotonic()
            if path == "/api/state":
                if "state" not in cache or "fresh" in self.path:
                    cache["state"] = catalog_state(I, manage)
                return self._json(cache["state"])
            if path == "/api/progress":
                return self._json(progress(I, run))
            if path == "/api/ping":
                return self._json({"ok": True})
            return self._json({"error": "unknown"}, 404)

        def do_POST(self) -> None:  # noqa: N802
            if not self._authed():
                return self._json({"error": "token"}, 403)
            seen[0] = time.monotonic()
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(min(n, 1 << 20)) or b"{}")
            except ValueError:
                return self._json({"error": "json"}, 400)
            path = self.path.split("?")[0]
            if path == "/api/install":
                if run.state == "running":
                    return self._json({"error": "running"}, 409)
                st = cache.get("state") or catalog_state(I, manage)
                known = {it["id"] for g in st["groups"] for it in g["items"]}
                chosen = {m for m in body.get("modules") or [] if m in known} | {"core", "deps"}
                if manage:  # the manager installs only what is new: installed modules are not checked or run again
                    chosen = {m for m in chosen if m not in st["installed"]} | {"core", "deps"}
                profile = body.get("profile") if body.get("profile") in I.PROFILE_ORDER else "ultimate"
                if body.get("lang") in ("tr", "en"):
                    I.LANG = body["lang"]
                sizes = {it["id"]: (0 if it["id"] in st["installed"] else it["mb"])
                         for g in st["groups"] for it in g["items"]}
                remove = []
                if manage:  # only installed modules this app can remove (never core, deps, wsl)
                    remove = [m for m in body.get("remove") or [] if m in st["installed"] and I.removable(m)]
                    chosen -= set(remove)
                start_install(I, run, chosen, profile, manage, sizes, remove)
                cache.pop("state", None)
                return self._json({"ok": True})
            if path == "/api/launch":
                if run.state == "running":
                    return self._json({"error": "running"}, 409)
                cmd = ["cmd.exe", "/c", "start", "", "run.bat"] if os.name == "nt" else ["bash", "run.sh"]
                subprocess.Popen(cmd, cwd=str(I.ROOT), stdin=subprocess.DEVNULL, start_new_session=os.name != "nt")
                return self._json({"ok": True})
            if path == "/api/open-log":
                f = Path(run.log_file or I.LOG_DIR)
                if os.name == "nt":
                    os.startfile(str(f))  # noqa: S606 - the user's own log file
                else:
                    subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(f)])
                return self._json({"ok": True})
            if path == "/api/close":
                threading.Thread(target=lambda: (time.sleep(0.3), httpd.shutdown()), daemon=True).start()
                return self._json({"ok": True})
            return self._json({"error": "unknown"}, 404)

    httpd = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("AIIQ_WIZARD_PORT") or 0)), H)
    port = httpd.server_address[1]
    lang = os.environ.get("AIIQ_LANG", "")[:2].lower()
    url = f"http://127.0.0.1:{port}/#t={token}" + (f"&lang={lang}" if lang in LANGS else "") + ("&manage=1" if manage else "")
    print(f"WIZARD_URL {url}", flush=True)
    print(" AI IQ 300 · " + ("Kurulum sihirbazı açıldı. Pencere açılmadıysa bu adresi tarayıcıda açın:"
                             if I.LANG == "tr" else "Setup wizard is open. If no window appeared, open this address:"), flush=True)
    print("   " + url, flush=True)

    def watchdog() -> None:  # the page pings every 3 s: closed window and nothing installing -> stop
        while True:
            time.sleep(5)
            if run.state != "running" and time.monotonic() - seen[0] > 90:
                httpd.shutdown()
                return

    threading.Thread(target=watchdog, daemon=True).start()
    if open_window:
        open_app_window(url)
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0 if run.state in ("done", "idle") else 4 if run.state == "running" else 1


def open_app_window(url: str) -> None:
    """A chromeless app window (Edge / Chrome --app) where one exists, else the default browser."""
    size = "--window-size=1040,760"
    cands: list[str] = []
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", ""), os.environ.get("LOCALAPPDATA", "")):
            cands += [rf"{base}\Microsoft\Edge\Application\msedge.exe", rf"{base}\Google\Chrome\Application\chrome.exe"]
    elif sys.platform == "darwin":
        cands += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    else:
        cands += [shutil.which(n) or "" for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge")]
    for exe in cands:
        if exe and Path(exe).is_file():
            try:
                subprocess.Popen([exe, f"--app={url}", size, "--no-first-run"], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except OSError:
                continue
    import webbrowser
    webbrowser.open(url)
