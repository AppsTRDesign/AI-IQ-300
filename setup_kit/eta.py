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
        self.inst = 0.0  # of which installing, before the scale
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
            if run.inst >= 2:
                # How long its install part really took against the prediction: the steps to come follow. Its download is
                # left out (its speed is measured on its own): a file larger than its estimate made the installs to come
                # look slow too.
                took = now - run.step_t - (run.cur_got * 1e6 / run.rate if run.rate else 0.0)
                ratio = min(4.0, max(0.25, took / run.inst))
                run.scale = min(4.0, max(0.25, 0.5 * run.scale + 0.5 * ratio))
        run.cur_key, run.cur_mark, run.cur_got, run.parsed, run.pre = key, run.meter.now, 0.0, False, 0.0
        run.step_t, run.pred, run.inst = now, 0.0, 0.0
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
    moved = len(run.hist) > 1 and got_all > run.hist[-2][1]
    inst = moving_speed(run) if moved else 0.0  # unpacking and installing between two downloads is no slow download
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
            run.inst = inst_secs(cur) / run.scale  # unscaled: the scale is learned against it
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


def moving_speed(run: Run) -> float:
    """Bytes per second over the parts of the last ~8 s in which bytes really arrived."""
    got = secs = 0.0
    for (t0, b0), (t1, b1) in zip(run.hist, run.hist[1:]):
        if b1 > b0 and t1 > t0:
            got, secs = got + b1 - b0, secs + t1 - t0
    return got * 1e6 / secs if secs >= 0.9 else 0.0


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
    run.mb, run.acc, run.hist, run.rate, run.eta = dict(run.est), {}, [], 0.0, None
    run.scale, run.pred, run.step_t, run.shown = 1.0, 0.0, time.monotonic(), 0.0
    run.cur_key, run.cur_got, run.parsed = "", 0.0, False
    run.meter.start()
    return run
