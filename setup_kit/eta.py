"""How long an install still takes: one calculation for the console dashboard (installer.py) and the setup wizard
(setup_kit/wizard). Bytes come from the tools' own numbers, else from the network adapters' counter; a finished
step's real time and size correct the steps still to come. Until 2026-12-22 the console added up fixed step weights and
showed another time than the wizard. Standard library only."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path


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
        self.t_start = 0.0  # when the marks were set (eta.start)
        self.log_file = ""
        self.cur_key = ""  # the step the marks below belong to
        self.cur_mark = 0  # meter bytes when that step started
        self.cur_got = 0.0  # MB the current step has received
        self.parsed = False  # the current step's numbers come from its tool
        self.pre = 0.0  # MB counted for the current step before its tool printed its first number
        self.hist: list[tuple[float, float]] = []  # (time, MB received in the whole run), last 8 s: the speed shown
        self.flow: list[tuple[float, float]] = []  # (seconds, MB) of the downloads, the last AVG_SECS of them: the average
        self.flow_t = 0.0  # when bytes last arrived
        self.load_t = 0.0  # since when a file has been on its way (0: none)
        self.rate = 0.0  # bytes/s, that average: every time left is worked out with it
        # One number carries the whole page (2026-12-28, "100 % in one place, 77 % in the other, the time grows when the
        # speed drops"): the work done, in seconds at the average speed. The step's bar, the percentage and the time left
        # all move by the same share of what is left, so they reach their ends together and none of them goes back.
        self.step_f = 0.0  # the current step's bar, 0..1
        self.step_raw = 0.0  # what its tool / its bytes say (may go back when a size becomes known)
        self.idle = 0.0  # seconds of the current step in which no bytes came: installing, unpacking
        self.shown = 0.0  # the percentage
        self.eta = None  # the time left shown
        self.eta_t = 0.0
        self.late = 0.0  # seconds for which the real time left has been far above the shown one
        self.cur_left = None
        self.took = 0.0  # seconds finished steps really needed for installing, and what the catalog said: the ratio
        self.said = 0.0  # corrects the steps still to come
        self.scale = 1.0
        self.inst = 0.0  # the current step's install seconds, before the scale
        self.over = False  # the last step runs past its prediction: "finishing", not a standing clock


ASSUMED_BPS = 4e6  # before a download is measured
WEIGHT_BPS = 10e6  # step weights (seconds) were set for about this speed
AVG_SECS = 60.0  # downloads are averaged over this long: a dip of a few seconds does not move the time left


def _inst(run: Run, s) -> float:
    """A step's install time without its download, as the catalog says it."""
    return max(2.0, s.weight - run.est.get(s.key, 0.0) * 1e6 / WEIGHT_BPS)


def _count_bytes(run: Run, ui, key: str) -> bool:
    """The current step's MB: received so far and in all. True: a file is on its way (its tool says so)."""
    est = run.est.get(key, 0.0)
    got, size = ui.dl_bytes()
    if got > 0 or size > 0:  # the tool's own numbers
        if not run.parsed:  # what the computer counted before the tool's first number stays counted (never back)
            run.pre = run.cur_got if getattr(ui, "scripted", False) else 0.0
        run.parsed = True
        run.cur_got = max(run.cur_got, run.pre + got / 1e6)
        done, total = ui.count
        if key == "pip" and total:  # many files, sizes known one by one: what is left follows the requirements
            run.mb[key] = run.cur_got + max((size - got) / 1e6, est * max(0.0, 1 - done / total))
        elif key == "searxng":  # docker layers appear one by one
            run.mb[key] = max(size / 1e6, est, run.cur_got)
        elif getattr(ui, "scripted", False):
            # one of our setup scripts (several downloads one after another, its fraction weighted by MB): the
            # known files plus what its fraction says is still to come, never more than the estimate says
            left_known = max(0.0, size - got) / 1e6
            whole = run.cur_got + max(left_known, est * max(0.0, 1 - ui.sub))
            run.mb[key] = max(size / 1e6, run.cur_got + left_known, min(whole, est))
        else:
            run.mb[key] = max(size / 1e6, run.cur_got)
    elif not run.parsed:  # no numbers from the tool: the adapters' counter, never more than this step's size
        here = min(max(0.0, (run.meter.now - run.cur_mark) / 1e6), est * 0.98) if est >= 1 else 0.0
        run.cur_got = max(run.cur_got, here)
    run.mb[key] = max(run.mb.get(key, 0.0), run.cur_got)
    return size - got > 5e5


def _average(run: Run, now: float, came: float) -> None:
    """Bytes per second over the last AVG_SECS of downloading. The gaps between two downloads (unpacking, installing)
    are no slow download; a gap inside one is, up to half a minute."""
    if came <= 0:
        return
    gap = now - max(run.flow_t, run.load_t) if run.flow_t else 0.5
    secs = max(0.5, min(gap, 30.0)) if run.load_t else gap if gap <= 3 else 0.5
    run.flow_t = now
    run.flow.append((max(secs, 0.05), came))
    total = 0.0
    for i in range(len(run.flow) - 1, -1, -1):
        total += run.flow[i][0]
        if total >= AVG_SECS:
            run.flow = run.flow[i:]
            break
    secs, mb = sum(f[0] for f in run.flow), sum(f[1] for f in run.flow)
    if secs >= 2 and mb >= 1:
        run.rate = max(20_000.0, mb * 1e6 / secs)


def _ramp(x: float) -> float:
    """Seconds passed / seconds expected -> how far: straight to 80 %, then ever slower, never the end."""
    return x if x < 0.8 else 1 - 0.2 * 2.718281828 ** (-(x - 0.8) / 0.4)


def account(run: Run) -> None:
    """Moves the marks on: called every half second while installing (and on every poll). Lock held."""
    ui = run.ui
    if not ui:
        return
    cur = ui.cur
    key = cur.key if cur else ""
    now = time.monotonic()
    dt = min(5.0, max(0.0, now - run.eta_t)) if run.eta_t else 0.0
    before = sum(run.acc.values()) + run.cur_got
    if key != run.cur_key:
        if run.cur_key:  # the step that just ended: its real download replaces the estimate
            run.acc[run.cur_key] = run.mb[run.cur_key] = run.cur_got
            if run.idle >= 0.05 * run.inst:  # (one that found everything in place says nothing about this computer)
                run.took += min(run.idle, 6 * run.inst)
                run.said += run.inst
                run.scale = min(4.0, max(0.2, (40 + run.took) / (40 + run.said)))
        run.cur_key, run.cur_mark, run.cur_got, run.parsed, run.pre = key, run.meter.now, 0.0, False, 0.0
        run.step_f = run.step_raw = run.idle = 0.0
        run.inst = _inst(run, cur) if cur else 0.0
    loading = _count_bytes(run, ui, key) if cur else False
    came = sum(run.acc.values()) + run.cur_got - before
    cur_mb = run.mb.get(key, 0.0)
    if not run.parsed and came < 0.05:  # other programs' trickle on the adapters: this step is installing, not loading
        came_dl = 0.0
    else:
        came_dl = came
    if loading and not run.load_t:  # a new file: the wait before it was unpacking or installing
        run.load_t = max(run.eta_t, now - 0.5)
    _average(run, now, came_dl)
    if not loading:
        run.load_t = 0.0
    if came_dl <= 0 and not loading:
        run.idle += dt
    run.hist.append((now, before + came))
    run.hist = [h for h in run.hist if h[0] >= now - 8]
    bps = run.rate or ASSUMED_BPS

    left = done = 0.0
    if cur:
        inst = run.inst * run.scale
        cost = inst + cur_mb * 1e6 / bps
        if getattr(ui, "scripted", False):  # our own scripts weigh their parts by MB
            raw = ui.sub
        else:  # its bytes and its install time, each with its own share
            q = 1 - (1 - _ramp(run.idle / max(inst, 0.1))) * (1 - ui.sub)
            raw = (min(run.cur_got, cur_mb) * 1e6 / bps + inst * q) / cost
        raw = min(0.995, raw)
        if raw > run.step_raw:  # the same share of what is left: a size that grew later never pulls the bar back
            done = (1 - run.step_f) * (raw - run.step_raw) / (1 - run.step_raw)
        elif getattr(ui, "scripted", False) and not loading:  # unpacking: its script is silent, the clock is not
            done = (1 - run.step_f) * 0.5 * dt / ((1 - run.step_f) * cost + 10)
        run.step_raw = raw
        done = max(0.0, min(done, 0.995 - run.step_f))
        run.step_f += done
        done *= cost
        left = max(1.0, (1 - run.step_f) * cost)
    future = sum(_inst(run, s) * run.scale + run.mb.get(s.key, 0.0) * 1e6 / bps
                 for s in run.steps if s.state == "wait" and s is not cur)
    real = left + future
    share = done / (done + real) if done + real > 0 else 0.0
    run.shown = min(0.995, run.shown + (1 - run.shown) * share)
    if run.eta is None or now - run.t_start < 8:
        run.eta = real  # the first seconds: nothing is measured yet
    else:
        run.eta *= 1 - share
        if real < run.eta:  # less than thought: down to it within some seconds
            run.eta += (1 - 2.718281828 ** (-dt / 8)) * (real - run.eta)
            run.late = 0.0
        elif real > 1.5 * run.eta + 15:  # far more, and it stays so: said once, never second by second
            run.late += dt
            if run.late >= 40:
                run.eta, run.late = real, 0.0
        else:
            run.late = 0.0
    run.eta_t = now
    run.cur_left = run.eta * left / real if real > 0 else None
    # 2026-12-21 ("0:04 for minutes while Flutter unpacked"): the last step past its prediction with nothing left to
    # measure says "finishing" instead of a clock that stands still
    run.over = bool(cur) and future < 1 and not loading and run.eta < 4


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
    """The current step's bar (see account)."""
    return run.step_f if cur.key == run.cur_key else 0.0


def step_mb(key: str, chosen: set[str], sizes: dict[str, float]) -> float:
    """The download a step brings, from the module sizes the catalog / registry give."""
    by_step = {"pip": ["core"], "tools": ["php"], "java": ["java.env"]}
    if key == "mobile":
        return sum(sizes.get(m, 0) for m in chosen if m.startswith("mobile."))
    if key == "tts":
        return sum(sizes.get(m, 0) for m in chosen if m.startswith("tts."))
    if key == "packs":
        return sum(sizes.get(m, 0) for m in chosen if m.startswith("pack."))
    if key == "pip":
        return sizes.get("core", 0) * 0.55
    if key == "browser":
        return sizes.get("core", 0) * 0.3
    if key == "npm":
        return sizes.get("core", 0) * 0.15
    return sum(sizes.get(m, 0) for m in by_step.get(key, [key]))


def start(ui, steps: list, chosen: set[str], sizes: dict[str, float], run: Run | None = None) -> Run:
    """The marks of a new install (run: the wizard's own, kept by its page)."""
    run = run or Run()
    run.ui, run.steps = ui, steps
    run.est = {s.key: (step_mb(s.key, chosen, sizes) if s.state == "wait" else 0.0) for s in steps}
    run.mb, run.acc, run.hist, run.flow = dict(run.est), {}, [], []
    run.rate = run.flow_t = run.load_t = run.eta_t = run.shown = run.step_f = run.step_raw = run.idle = run.late = 0.0
    run.took = run.said = 0.0
    run.scale, run.eta, run.cur_left, run.over = 1.0, None, None, False
    run.t_start = time.monotonic()
    run.cur_key, run.cur_got, run.parsed = "", 0.0, False
    run.meter.start()
    return run
