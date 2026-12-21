"""AI IQ 300 setup wizard: a local page served by the Python standard library that runs installer.py's own steps.

The page (index.html / app.js / style.css / i18n.json) walks through language, required tools, optional modules,
summary, install and finish. Downloads are counted per step from the tools' own numbers (pip --progress-bar raw,
winget's "12 MB / 600 MB", docker pull layers); a step whose tool prints none falls back to the network adapters'
counter, capped at that step's size, so other programs' traffic never inflates it (2026-12-16: "1.9 GB" grew to
"3.9 GB / 3.9 GB" while Windows downloaded something else). A finished step's real size replaces its estimate, so
the total follows the real downloads, and the time left counts down smoothly from bytes left / measured speed plus
the install time of the steps still to come.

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
import traceback
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANGS = ("tr", "en", "de", "fr", "pt", "ar", "ja", "zh")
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
        self.mb: dict[str, float] = {}  # MB per step: the estimate, then the real size once it is known
        self.est: dict[str, float] = {}  # the catalog's estimate (kept)
        self.acc: dict[str, float] = {}  # MB a finished step really brought
        self.state = "idle"  # idle · running · done · failed
        self.notes: list[str] = []
        self.log: list[str] = []
        self.meter = Meter()
        self.t0 = 0.0
        self.t1 = 0.0
        self.log_file = ""
        self.cur_key = ""  # the step the marks below belong to
        self.cur_mark = 0  # meter bytes when that step started
        self.cur_got = 0.0  # MB the current step has received
        self.parsed = False  # the current step's numbers come from its tool
        self.pre = 0.0  # MB counted for the current step before its tool printed its first number
        self.hist: list[tuple[float, float]] = []  # (time, MB received in the whole run) for the speed
        self.rate = 0.0  # bytes/s while bytes are moving (smoothed)
        self.eta = None  # the time left shown (smoothed, counts down)
        self.eta_t = 0.0
        self.cur_left = None
        self.sub_last = -1.0  # the current step's fraction when it last moved, and when (see account)
        self.sub_t = 0.0
        # 2026-12-16 ("not in sync, no professional download feel"): the steps' install times come from the catalog;
        # a finished step's real time against its prediction scales the steps still to come, and the percentage is
        # elapsed / (elapsed + time left), so the bar, the percentage and the time left always tell the same story
        self.scale = 1.0
        self.pred = 0.0  # the current step's predicted seconds when it started
        self.step_t = 0.0  # when the current step started
        self.shown = 0.0  # the percentage shown so far (it never goes back)
        self.over = False  # the last step runs past its prediction: "finishing", not a standing clock


ASSUMED_BPS = 4e6  # before a download is measured
WEIGHT_BPS = 10e6  # step weights (seconds) were set for about this speed


def account(run: Run) -> None:
    """Moves the byte marks on: called every half second while installing (and on every poll). Lock held."""
    ui = run.ui
    if not ui:
        return
    cur = ui.cur
    key = cur.key if cur else ""
    now = time.monotonic()
    if key != run.cur_key:
        if run.cur_key:  # the step that just ended: its real download replaces the estimate
            run.acc[run.cur_key] = run.cur_got
            run.mb[run.cur_key] = run.cur_got
            if run.pred >= 3:  # how long it really took against the prediction: the steps to come follow
                ratio = min(4.0, max(0.25, (now - run.step_t) / run.pred))
                run.scale = min(4.0, max(0.25, 0.5 * run.scale + 0.5 * ratio))
        run.cur_key, run.cur_mark, run.cur_got, run.parsed, run.pre = key, run.meter.now, 0.0, False, 0.0
        run.step_t, run.pred = now, 0.0
    if cur:
        est = run.est.get(key, 0.0)
        got, size = ui.dl_bytes()
        if got > 0 or size > 0:  # the tool's own numbers
            if not run.parsed:  # what the computer counted before the tool's first number stays counted (never back)
                run.pre = run.cur_got if getattr(ui, "scripted", False) else 0.0
            run.parsed = True
            run.cur_got = run.pre + got / 1e6
            done, total = ui.count
            if key == "pip" and total:  # many files, sizes known one by one: what is left follows the requirements
                run.mb[key] = run.cur_got + est * max(0.0, 1 - done / total)
            elif key == "searxng":  # docker layers appear one by one
                run.mb[key] = max(size / 1e6, est, run.cur_got)
            elif getattr(ui, "scripted", False):
                # one of our setup scripts (several downloads one after another, its fraction weighted by MB): the
                # known files plus what its fraction says is still to come, never the estimate frozen at the start
                left_known = max(0.0, size - got) / 1e6
                run.mb[key] = max(size / 1e6, run.cur_got + max(left_known, est * max(0.0, 1 - ui.sub)))
            else:
                run.mb[key] = max(size / 1e6, run.cur_got)
        elif not run.parsed:  # no numbers from the tool: the adapters' counter, never more than this step's size
            run.cur_got = min(max(0.0, (run.meter.now - run.cur_mark) / 1e6), est * 0.98) if est >= 1 else 0.0
        run.mb[key] = max(run.mb.get(key, 0.0), run.cur_got)
    got_all = sum(run.acc.values()) + run.cur_got
    run.hist.append((now, got_all))
    run.hist = [h for h in run.hist if h[0] >= now - 8]
    inst = speed(run)
    if inst > 50_000:
        run.rate = inst if not run.rate else 0.25 * inst + 0.75 * run.rate
    # the time left: this step + the steps to come, each = install time + its bytes at the measured speed
    bps = run.rate or ASSUMED_BPS
    active = [s for s in run.steps if s.state != "skip"]

    def inst_secs(s) -> float:
        return max(2.0, (s.weight - run.est.get(s.key, 0.0) * 1e6 / WEIGHT_BPS) * run.scale)

    future = sum(inst_secs(s) + run.mb.get(s.key, 0.0) * 1e6 / bps for s in active if s.state == "wait" and s is not cur)
    left = 0.0
    run.over = False
    if cur:
        e = now - ui.cur_t
        cur_mb = run.mb.get(key, 0.0)
        if not run.pred:
            run.pred = inst_secs(cur) + cur_mb * 1e6 / bps
        dl_left = max(0.0, cur_mb - run.cur_got) * 1e6 / bps
        sub = step_fraction(run, cur)
        if abs(sub - run.sub_last) > 1e-4 or run.sub_t < ui.cur_t:
            run.sub_last, run.sub_t = sub, max(now, ui.cur_t)
        model = max(0.0, inst_secs(cur) + cur_mb * 1e6 / bps - e)
        if cur_mb >= 5 and dl_left > 1:  # still downloading: bytes left, then its install part
            left = dl_left + inst_secs(cur) * (1 - min(1.0, sub))
        elif e >= 3 and 0.03 <= sub < 1 and now - run.sub_t < 10:
            # 2026-12-18 ("2:31 in one place, 2:13 in the other, and it keeps growing"): the fraction is trusted only
            # while it moves. A counter stuck on its last item (npm's "1 / 12" during one long `npm run build`)
            # turned "elapsed x 11 more" into a time left that grew 11 s every second. Never more than one more
            # prediction of the step either.
            left = min(0.5 * (e * (1 - sub) / sub) + 0.5 * model, model + run.pred)
        else:
            left = model
        # 2026-12-21 ("0:04 for minutes while Flutter unpacked"): the last step past its prediction with nothing
        # left to measure says "finishing" instead of a clock that stands still
        run.over = left < 3.0 and future < 1 and e > run.pred
        left = max(left, 3.0)  # still running: a few seconds, never 0:00 or a time that climbs
    run.cur_left = left
    raw = left + future
    if run.eta is None:
        run.eta = raw
    else:  # counts down by the time passed and moves a little towards the new estimate
        expect = max(0.0, run.eta - (now - run.eta_t))
        # a shorter new estimate is taken faster than a longer one: the time left drops to the truth quickly once a
        # download's real size or speed is known, and never jumps up by much at a time
        run.eta = expect + (0.35 if raw < expect else 0.12) * (raw - expect)
    run.eta_t = now


def speed(run: Run) -> float:
    """Bytes per second over the last ~8 s of counted downloads."""
    if len(run.hist) < 2:
        return 0.0
    (t0, b0), (t1, b1) = run.hist[0], run.hist[-1]
    return (b1 - b0) * 1e6 / (t1 - t0) if t1 - t0 >= 1 else 0.0


def shown_speed(run: Run, cur) -> float:
    """The speed shown: the counted downloads' own; a step whose tool prints no bytes (npm, wsl, apt) shows this
    computer's download speed while it runs, instead of a dash (2026-12-21: "the speed never works")."""
    own = speed(run)
    if own > 0 or not cur or run.parsed or run.est.get(cur.key, 0.0) < 1:
        return own
    return run.meter.speed() if run.meter.on else 0.0


def step_fraction(run: Run, cur) -> float:
    """The current step's progress: the installer's own fraction, or its bytes (a download is 90 % of it)."""
    sub = run.ui.sub
    cur_mb = run.mb.get(cur.key, 0.0)
    if cur_mb >= 5 and run.cur_got > 0.5:
        sub = max(sub, min(0.9, run.cur_got / cur_mb * 0.9))
    return min(0.999, sub)


def make_ui(I, run: Run):  # noqa: N803 - the installer module
    class WebUI(I.UI):
        """The installer's own dashboard state without the terminal drawing; the page polls it."""

        def draw(self) -> None:
            pass

        def clear(self) -> None:
            pass

        def line(self, text: str) -> None:
            super().line(text)
            t = I.plain(text).rstrip()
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
    by_step = {"pip": ["core"], "tools": ["php"], "java": ["java.env"]}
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
    return sum(sizes.get(m, 0) for m in by_step.get(key, [key]))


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
        run.est = {s.key: (step_mb(I, s.key, chosen, sizes) if s.state == "wait" else 0.0) for s in steps}
        run.mb, run.acc, run.hist, run.rate, run.eta = dict(run.est), {}, [], 0.0, None
        run.scale, run.pred, run.step_t, run.shown = 1.0, 0.0, time.monotonic(), 0.0
        run.cur_key, run.cur_got, run.parsed = "", 0.0, False
        run.state, run.t0, run.t1, run.log_file = "running", time.monotonic(), 0.0, ui.log.name
    run.meter.start()

    def tracker() -> None:  # the counts move on even when no page is polling
        while run.state == "running":
            with run.lock:
                account(run)
            time.sleep(0.5)

    threading.Thread(target=tracker, daemon=True).start()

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
                account(run)
                run.state, run.t1 = ("done" if ok else "failed"), time.monotonic()
            print(" " + ("[OK] Setup finished" if ok else "[X] Setup stopped") + f" · {ui.log.name}", flush=True)

    threading.Thread(target=work, daemon=True).start()


def progress(I, run: Run) -> dict:  # noqa: N803
    with run.lock:
        ui, steps = run.ui, list(run.steps)
        if not ui:
            return {"state": run.state}
        account(run)
        now = time.monotonic()
        active = [s for s in steps if s.state != "skip"] or steps
        cur = ui.cur
        sub = step_fraction(run, cur) if cur else 0.0
        total_w = sum(s.weight for s in active) or 1
        done_w = sum(s.weight for s in active if s.state in ("ok", "warn", "fail"))
        frac = (done_w + (cur.weight * sub if cur else 0)) / total_w
        elapsed = now - run.t0
        if run.eta is not None and elapsed >= 2:  # the same story as the time left (see Run.scale)
            frac = elapsed / (elapsed + max(0.0, run.eta))
        frac = run.shown = max(run.shown, min(0.995, frac))
        got = sum(run.acc.values()) + run.cur_got
        total = sum(run.mb.get(s.key, 0.0) for s in active if s.state != "fail")
        total = max(total, got)
        eta = run.eta
        if run.state != "running":
            eta, frac = 0, 1.0 if run.state == "done" else frac
        pkg = ui.dl.get(ui.package) if cur and ui.package else None
        return {
            "state": run.state, "fraction": round(min(1.0, frac), 4), "elapsed": round((run.t1 or now) - run.t0),
            "eta": None if eta is None else round(eta), "finishing": bool(run.over and run.state == "running"),
            "downloaded_mb": round(got, 1),
            "total_mb": round(total, 1), "speed_mbs": round(shown_speed(run, cur) / 1e6, 2), "measured": True,
            "current": None if not cur else {
                "key": cur.key, "title": I.tr(cur.key), "sub": round(sub, 4),
                "got_mb": round(run.cur_got, 1), "mb": round(run.mb.get(cur.key, 0.0), 1), "exact": run.parsed,
                "part": round(ui.part, 4), "item": ui.item, "package": ui.package,
                "scripted": bool(getattr(ui, "scripted", False)),
                "pkg_got_mb": round(pkg[0] / 1e6, 1) if pkg else None, "pkg_mb": round(pkg[1] / 1e6, 1) if pkg else None,
                "count": list(ui.count) if ui.count[1] else None,
                "last": ui.last[:240],
                # the step's time left is part of the whole time left: never more than it (both on the same clock)
                "eta": None if run.cur_left is None else round(min(run.cur_left, eta) if eta is not None else run.cur_left)},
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


def app_version(I) -> str:  # noqa: N803
    f = I.ROOT / "VERSION"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def catalog_state(I, manage: bool, tell=None) -> dict:  # noqa: N803
    """tell(id, value) is called as each check ends ("deps", "modules", "gpu", "net"): the page shows them live."""
    def check(cid: str, fn, show):
        value = fn()
        if tell:
            tell(cid, show(value))
        return value

    names = I.tr("tts_names").split()
    I.refresh_path()  # once, before the checks run side by side
    with ThreadPoolExecutor(4) as pool:
        f_deps = pool.submit(check, "deps", lambda: dep_rows(I), lambda r: f"{sum(d['ok'] for d in r)} / {len(r)}")
        f_info = pool.submit(check, "modules", I.detect, lambda r: "")
        f_gpu = pool.submit(check, "gpu", lambda: I.nvidia_gb(), lambda r: r)
        f_net = pool.submit(check, "net", lambda: not I.net_problem(1), lambda r: r)
        f_ff = pool.submit(I.dep_version, "ffmpeg")
        deps, info, gb, online = f_deps.result(), f_info.result(), f_gpu.result(), f_net.result()
        info["ffmpeg"] = bool(f_ff.result())
    info["deps"] = all(d["ok"] for d in deps)
    packs = I.pack_table()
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
    installed = installed_modules(I, info, names)
    agents = info.get("agents") or {}
    why = {f"agent.{c}": {"app": a["desktop"], "path": a["desktop_path"]} for c, a in agents.items() if a.get("desktop")}
    try:
        prof = json.loads(I.PROFILE_FILE.read_text(encoding="utf-8")).get("profile")
    except (OSError, ValueError, AttributeError):
        prof = None
    disk = shutil.disk_usage(I.ROOT)
    return {
        "platform": "windows" if os.name == "nt" else "macos" if sys.platform == "darwin" else "linux",
        "version": app_version(I),
        "root": str(I.ROOT), "free_gb": round(disk.free / 1e9, 1), "nvidia_gb": gb, "manage": manage,
        "deps": deps, "groups": out_groups, "installed": sorted(installed),
        "removable": sorted(m for m in installed if I.removable(m, agents)), "bundled": why,
        "profile": prof or "ultimate",
        "presets": {k: sorted(v) for k, v in sets.items()}, "profile_order": list(I.PROFILE_ORDER),
        "offline": not online, "lang": I.LANG,
        "admin_needed": ["wsl", "docker"] if os.name == "nt" else [],
    }


def installed_modules(I, info: dict, names: list[str]) -> set[str]:  # noqa: N803
    mob = info.get("mobile") or {}
    w = info.get("wsl") or {}
    have = {"deps"} if info.get("deps") else set()
    for key, ok in (("core", info.get("core")), ("php", info.get("php")), ("wsl", w.get("ready")),
                    ("searxng", info.get("searxng")), ("docker", info.get("docker")), ("java.env", info.get("java_env")),
                    ("voices", info.get("voices")), ("llamacpp", info.get("llamacpp")), ("ffmpeg", info.get("ffmpeg")),
                    ("ngrok", info.get("ngrok")),
                    # the SDK module brings the Kotlin code check; without it the module is not complete
                    ("mobile.sdk", mob.get("sdk_found") and mob.get("jdk") and mob.get("kotlinc")), ("mobile.emulator", mob.get("images")),
                    ("mobile.maestro", mob.get("maestro")), ("mobile.flutter", mob.get("flutter"))):
        if ok:
            have.add(key)
    have |= {I.AGENT_MOD[c] for c in (info.get("agents") or {}) if c in I.AGENT_MOD}
    have |= {f"tts.{n}" for n in (info.get("tts") or set())}
    return have


# --- HTTP -------------------------------------------------------------------------------------------------------------
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png"}


def serve(I, manage: bool = False, open_window: bool = True) -> int:  # noqa: N803
    token = secrets.token_urlsafe(18)
    run = Run()
    cache: dict = {}
    checks: dict = {}  # check id -> its result, filled while the first /api/state runs
    checking = threading.Lock()  # a reloaded page waits for the check under way instead of starting a second one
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
                # the page in the setup's language from the first byte: Edge / WebView2 offers to translate a page
                # whose lang says English while its text is another language (the page also says translate="no")
                html = (HERE / "index.html").read_text(encoding="utf-8").replace(
                    '<html lang="en"', f'<html lang="{I.LANG or "en"}"', 1)
                return self._send(200, html.encode("utf-8"), TYPES[".html"])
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
                with checking:
                    st = cache.get("state")
                    if st is None or "fresh" in self.path:
                        checks.clear()
                        try:
                            st = cache["state"] = catalog_state(I, manage, checks.__setitem__)
                        except Exception as e:  # noqa: BLE001 - the page says so and offers to try again
                            traceback.print_exc()
                            return self._json({"error": f"{type(e).__name__}: {e}"}, 500)
                return self._json(st)
            if path == "/api/checks":
                return self._json({"version": app_version(I), "done": dict(checks)})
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
                    remove = [m for m in body.get("remove") or [] if m in st["removable"]]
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
