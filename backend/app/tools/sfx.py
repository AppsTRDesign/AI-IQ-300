"""Sound effects made on this computer: about fifty sounds drawn with numpy (no download, no licence, no key), any length, any seed.

Stands alone (numpy only), so skills/sound/kit/sfx.py uses it without the app. make(name, seconds, seed) -> float32 mono at 48 kHz.
"""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SR = 48000
TAU = 2 * np.pi


def _t(s: float) -> np.ndarray:
    return np.arange(max(1, int(s * SR))) / SR


def _sweep(f0: float, f1: float, s: float, curve: float = 1.0) -> np.ndarray:
    t = _t(s) / s
    f = f0 * (f1 / f0) ** (t ** curve)
    return np.sin(TAU * np.cumsum(f) / SR)


def _exp(s: float, k: float, attack: float = .003) -> np.ndarray:
    t = _t(s)
    return np.minimum(1, t / attack) * np.exp(-t * k)


def _band(x: np.ndarray, lo: float, hi: float, soft: float = .25) -> np.ndarray:
    F, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (np.maximum(f, 1) / hi) ** (2 / soft)) / (1 + (lo / np.maximum(f, 1)) ** (2 / soft)) if lo else 1 / (1 + (f / hi) ** (2 / soft))
    return np.fft.irfft(F * g, len(x))


def _moving(r, s: float, centre, width: float = .6) -> np.ndarray:
    """Noise whose band moves: centre(0..1) in Hz, width in octaves."""
    n, hop, win = int(s * SR), 256, 1024
    x, out, w = r.standard_normal(n + win), np.zeros(n + win), np.hanning(win)
    f = np.maximum(np.fft.rfftfreq(win, 1 / SR), 20)
    for i in range(0, n, hop):
        g = np.exp(-.5 * (np.log2(f / centre(i / n)) / width) ** 2)
        out[i:i + win] += np.fft.irfft(np.fft.rfft(x[i:i + win] * w) * g, win) * w
    return out[:n] / (np.abs(out[:n]).max() + 1e-9)


def _put(out: np.ndarray, x: np.ndarray, at: float, v: float = 1.0) -> None:
    i = int(at * SR)
    if 0 <= i < len(out):
        n = min(len(x), len(out) - i)
        out[i:i + n] += x[:n] * v


def _room(x: np.ndarray, s: float, wet: float, r, bright: float = 5000) -> np.ndarray:
    ir = _band(r.standard_normal(int(s * SR)) * np.exp(-_t(s) * 6.5 / s), 150, bright)
    n = len(x) + len(ir)
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    y /= np.abs(y).max() + 1e-9
    return np.concatenate([x, np.zeros(len(ir))]) * (1 - wet) + y * wet * (np.abs(x).max() + 1e-9)


def _bell(f: float, s: float, k: float = 5, parts=((1, 1), (2.76, .45), (5.4, .22), (8.93, .1))) -> np.ndarray:
    t = _t(s)
    return sum(a * np.sin(TAU * f * m * t) * np.exp(-t * k * (1 + m * .35)) for m, a in parts) * np.minimum(1, t / .002)


def _brass(f, s: float, bend: float = 0) -> np.ndarray:
    t = _t(s)
    fr = f * 2 ** (bend * np.clip((t - s * .35) / (s * .65), 0, 1) / 12) * (1 + .008 * np.sin(TAU * 5.5 * t) * np.minimum(1, t * 4))
    p, e = np.cumsum(fr) / SR, np.minimum(1, t / .05) * np.minimum(1, (s - t) / .06)
    return sum(np.sin(TAU * p * h) / h ** (1.9 - .7 * e) for h in range(1, 11)) * e


def _drum(r, f=180, s=.22, noise=.8) -> np.ndarray:
    return _sweep(f * 1.7, f, s, .4) * _exp(s, 22) + noise * _band(r.standard_normal(len(_t(s))), 900, 9000) * _exp(s, 26)


def _cymbal(r, s=1.4, k=3.2) -> np.ndarray:
    return _band(r.standard_normal(len(_t(s))), 4500, 16000) * _exp(s, k, .001)


def _drops(r, s, per, lo, hi, k, v=1.0) -> np.ndarray:
    out = np.zeros(int(s * SR))
    for a in np.sort(r.uniform(0, s, r.poisson(per * s))):
        f = np.exp(r.uniform(np.log(lo), np.log(hi)))
        _put(out, np.sin(TAU * f * _t(.03)) * _exp(.03, k, .0005), a, v * r.uniform(.2, 1))
    return out


def _bed(r, s, lo, hi, tilt=1.0) -> np.ndarray:
    x = _band(r.standard_normal(int(s * SR)), lo, hi, .5)
    F, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    x = np.fft.irfft(F / np.maximum(f, 40) ** (tilt / 2), len(x))
    return x / (np.abs(x).max() + 1e-9)


def _slow(r, s, per=.4) -> np.ndarray:
    k = max(4, int(s * per) + 3)
    return np.interp(_t(s), np.linspace(0, s, k), r.uniform(.25, 1, k))


# ---------------------------------------------------------------- the sounds: (group, natural length, can be endless, how)
def _whoosh(r, s):
    return _moving(r, s, lambda p: 250 * 14 ** (np.sin(np.pi * p) ** 1.2)) * np.sin(np.pi * np.clip(_t(s) / s, 0, 1) ** .8) ** 2


def _swish(r, s):
    return _moving(r, s, lambda p: 900 + 6500 * p, .5) * np.sin(np.pi * (_t(s) / s) ** .5) ** 3


def _riser(r, s):
    p = _t(s) / s
    return (_moving(r, s, lambda q: 200 * 40 ** q, .5) * .8 + .35 * _sweep(110, 880, s, 1.6) + .25 * _sweep(165, 1320, s, 1.6)) * p ** 2.2 * np.minimum(1, (s - _t(s)) / .015)


def _fall(r, s):
    return (_moving(r, s, lambda q: 6000 * .03 ** q, .5) + .3 * _sweep(700, 70, s)) * _exp(s, 2.6 / s, .01)


def _impact(r, s):
    x = _sweep(130, 34, s, .35) * _exp(s, 3.2 / s * 1.5) * 1.2 + .7 * _band(r.standard_normal(len(_t(s))), 60, 2600) * _exp(s, 16) + .3 * _band(r.standard_normal(len(_t(s))), 2000, 9000) * _exp(s, 45, .0005)
    return _room(np.tanh(x * 1.6), min(1.6, s), .25, r, 2500)


def _subdrop(r, s):
    return np.tanh(1.6 * _sweep(95, 26, s, .6)) * _exp(s, 2 / s, .01)


def _glitch(r, s):
    out, a = np.zeros(int(s * SR)), 0.0
    while a < s:
        d = r.choice([.02, .03, .05, .08])
        k = r.integers(4)
        t = _t(d)
        x = np.sign(np.sin(TAU * r.uniform(90, 2400) * t)) if k == 0 else r.standard_normal(len(t)) if k == 1 else np.sin(TAU * r.uniform(300, 5000) * t) if k == 2 else np.zeros(len(t))
        _put(out, np.round(x * 4) / 4, a, .6)
        a += d
    return out


def _tape(r, s):
    p = _t(s) / s
    f = np.maximum(.02, 1 - p) ** 1.4
    ph = np.cumsum(f) / SR
    return sum(np.sin(TAU * h * ph) * a for h, a in ((220, .5), (277, .4), (330, .4), (110, .6))) * np.minimum(1, (s - _t(s)) / .1)


def _reverse(r, s):
    return _cymbal(r, s, 3 / s)[::-1]


def _click(r, s):
    out = np.zeros(int(s * SR))
    _put(out, _band(r.standard_normal(480), 1800, 9000) * _exp(.01, 500, .0002), 0)
    _put(out, _band(r.standard_normal(480), 1200, 6000) * _exp(.01, 600, .0002), .055, .6)
    return out


def _pop(r, s):
    return _sweep(330, 1150, s, .7) * _exp(s, 30, .002)


def _bubble(r, s):
    out = np.zeros(int(s * SR))
    for i in range(3):
        _put(out, _sweep(300 + 120 * i, 800 + 260 * i, .09, .7) * _exp(.09, 28), i * .1)
    return out


def _tick(r, s):
    return np.sin(TAU * 2400 * _t(s)) * _exp(s, 160, .0004) + .4 * np.sin(TAU * 5200 * _t(s)) * _exp(s, 260, .0004)


def _ding(r, s):
    return _bell(1318.5, s, 3.4)


def _notify(r, s):
    out = np.zeros(int(s * SR))
    _put(out, _bell(1046.5, .7, 6), 0)
    _put(out, _bell(1568, .9, 5), .13)
    return out


def _error(r, s):
    out = np.zeros(int(s * SR))
    for a in (0, .17):
        _put(out, np.tanh(2 * np.sin(TAU * 165 * _t(.13)) + np.sin(TAU * 247 * _t(.13))) * np.minimum(1, (.13 - _t(.13)) / .02), a, .6)
    return out


def _success(r, s):
    out = np.zeros(int(s * SR))
    for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
        _put(out, _bell(f, .9, 4.5), i * .09)
    return out


def _typing(r, s):
    out, a = np.zeros(int(s * SR)), .02
    while a < s - .05:
        v = r.uniform(.5, 1)
        _put(out, _band(r.standard_normal(1400), 700 * v, 6500) * _exp(1400 / SR, 150, .0004), a, v)
        _put(out, np.sin(TAU * r.uniform(170, 240) * _t(.03)) * _exp(.03, 120), a, .35)
        a += r.uniform(.07, .19) if r.random() > .1 else r.uniform(.25, .4)
    return out


def _camera(r, s):
    out = np.zeros(int(s * SR))
    for a, v in ((0, 1), (.07, .55), (.13, .9)):
        _put(out, _band(r.standard_normal(1900), 900, 8500) * _exp(1900 / SR, 130, .0004), a, v)
    return out


def _coin(r, s):
    out = np.zeros(int(s * SR))
    sq = lambda f, d, k: np.sign(np.sin(TAU * f * _t(d))) * .5 * _exp(d, k)  # noqa: E731
    _put(out, sq(987.8, .08, 6), 0)
    _put(out, sq(1318.5, s - .08, 7), .08)
    return _band(out, 200, 9000)


def _boing(r, s):
    t = _t(s)
    f = 190 * (1 + .55 * np.sin(TAU * (9 - 4 * t / s) * t) * np.exp(-t * 3.2)) * (1 + .5 * t / s)
    p = np.cumsum(f) / SR
    return (np.sin(TAU * p) + .5 * np.sin(TAU * 2 * p) + .25 * np.sin(TAU * 3 * p)) * _exp(s, 3.4 / s)


def _slide(a, b):
    def go(r, s):
        t = _t(s)
        f = a * (b / a) ** (t / s) * (1 + .012 * np.sin(TAU * 7 * t))
        p = np.cumsum(f) / SR
        return (np.sin(TAU * p) + .12 * np.sin(TAU * 2 * p) + .02 * r.standard_normal(len(t))) * np.minimum(1, t / .03) * np.minimum(1, (s - t) / .05)
    return go


def _bonk(r, s):
    return _bell(310, s, 13, ((1, 1), (1.51, .7), (2.3, .5), (3.9, .2))) + .5 * _band(r.standard_normal(len(_t(s))), 500, 4000) * _exp(s, 90, .0004)


def _squeak(r, s):
    t = _t(s)
    p = np.cumsum(900 + 900 * np.sin(np.pi * t / s) + 60 * np.sin(TAU * 38 * t)) / SR
    return (np.sin(TAU * p) + .4 * np.sin(TAU * 2 * p)) * np.sin(np.pi * t / s) ** .6


def _roll(r, s):
    out, a, p = np.zeros(int(s * SR)), 0.0, 0
    while a < s - .3:
        _put(out, _drum(r, 190, .12, .9), a, .25 + .6 * (a / s) * (.85 + .15 * (p % 2)))
        a += r.uniform(.036, .044)
        p += 1
    _put(out, _drum(r, 150, .25, 1), s - .3, 1.2)
    _put(out, _cymbal(r, .3, 6), s - .3, .7)
    return out


def _rimshot(r, s):
    out = np.zeros(int(s * SR))
    _put(out, _drum(r, 210, .2), 0)
    _put(out, _drum(r, 130, .25), .2)
    _put(out, _drum(r, 80, .25, .2), .42, .9)
    _put(out, _cymbal(r, max(.3, s - .42), 4), .42, .9)
    return out


def _trombone(r, s):
    out, n = np.zeros(int(s * SR)), s / 4.6
    for i, f in enumerate((293.7, 277.2, 261.6, 246.9)):
        _put(out, _brass(f, n * (1.9 if i == 3 else .92), -1.6 if i == 3 else -.3), i * n * .95)
    return _band(out, 90, 3800)


def _tada(r, s):
    out = np.zeros(int(s * SR))
    for f in (392, 523.25, 659.25):
        _put(out, _brass(f, .16), 0, .5)
    for f in (523.25, 659.25, 783.99, 1046.5):
        _put(out, _brass(f, max(.4, s - .24)), .2, .5)
    _put(out, _cymbal(r, max(.4, s - .24), 2.6), .2, .7)
    return out


def _scratch(r, s):
    out = np.zeros(int(s * SR))
    for a, d, up in ((0, .13, 1), (.14, .1, 0), (.26, max(.1, s - .28), 1)):
        x = _moving(r, d, (lambda p: 600 * 6 ** p) if up else (lambda p: 3600 * .2 ** p), .35) * np.sin(np.pi * _t(d) / d) ** .5
        _put(out, x[:len(_t(d))], a)
    return out


def _steps(r, s):
    out, a = np.zeros(int(s * SR)), .02
    while a < s - .1:
        v = r.uniform(.8, 1)
        _put(out, _band(r.standard_normal(4800), 60, 900) * _exp(.1, 45, .002), a, v)
        _put(out, _band(r.standard_normal(2400), 900, 4200) * _exp(.05, 80, .001), a + .05, .3 * v)
        a += r.uniform(.47, .53)
    return out


def _knock(r, s):
    out = np.zeros(int(s * SR))
    for a in (0, .19, .38):
        _put(out, _bell(170, .16, 26, ((1, 1), (1.8, .6), (3.1, .4))) + .4 * _band(r.standard_normal(7680), 300, 2500) * _exp(.16, 80, .0005), a)
    return _room(out, .25, .15, r, 2500)[:len(out)]


def _applause(r, s):
    out = np.zeros(int(s * SR))
    claps = [_band(r.standard_normal(1200), f, f * 3.2) * _exp(.025, 190, .0004) for f in (700, 900, 1100, 1300, 1600)]
    for a in r.uniform(0, s, int(170 * s)):
        _put(out, claps[r.integers(5)], a, r.uniform(.15, .8))
    t = _t(s)
    return _room(out, .5, .3, r, 6000)[:len(out)] * np.minimum(1, t / (.18 * s)) * np.minimum(1, (s - t) / (.35 * s))


def _explosion(r, s):
    t = _t(s)
    x = _moving(r, s, lambda p: 900 * .06 ** p + 35, 1.3) * _exp(s, 4.2 / s, .004) * 1.3 + _sweep(90, 28, s, .4) * _exp(s, 4 / s) + .5 * _band(r.standard_normal(len(t)), 1500, 9000) * _exp(s, 22, .0005)
    return np.tanh(1.8 * x)


def _laser(r, s):
    p = np.cumsum(2600 * .05 ** (_t(s) / s)) / SR
    return (np.sin(TAU * p) + .5 * np.sign(np.sin(TAU * p))) * _exp(s, 3 / s)


def _power(up):
    def go(r, s):
        out, notes = np.zeros(int(s * SR)), [262, 330, 392, 523, 659, 784, 1047]
        if not up:
            notes = [523, 494, 466, 392, 330, 262]
        d = s / (len(notes) + 1.5)
        for i, f in enumerate(notes):
            x = _t(d * (2.4 if i == len(notes) - 1 else 1))
            _put(out, np.sign(np.sin(TAU * f * x)) * .5 * np.exp(-x * 4), i * d)
        return _band(out, 120, 8000)
    return go


def _alarm(r, s):
    t = _t(s)
    return np.tanh(2 * np.sin(TAU * np.where((t * 4 % 1) < .5, 880, 660) * t)) * ((t * 8 % 1) < .82)


def _siren(r, s):
    t = _t(s)
    p = np.cumsum(850 + 450 * np.sin(TAU * t / 2.4)) / SR
    return np.sin(TAU * p) + .35 * np.sin(TAU * 2 * p) + .15 * np.sin(TAU * 3 * p)


def _phone(r, s):
    t = _t(s)
    return (np.sin(TAU * 440 * t) + np.sin(TAU * 480 * t)) * (.5 + .5 * np.sign(np.sin(TAU * 20 * t))) * ((t % 3) < 1.6) * np.minimum(1, (s - t) / .02)


def _heart(r, s):
    out, a = np.zeros(int(s * SR)), .02
    while a < s - .3:
        _put(out, _sweep(75, 42, .16, .6) * _exp(.16, 20, .008), a)
        _put(out, _sweep(65, 38, .14, .6) * _exp(.14, 24, .008), a + .2, .7)
        a += .86
    return out


def _clock(r, s):
    out = np.zeros(int(s * SR))
    for i in range(int(np.ceil(s * 2))):
        _put(out, _band(r.standard_normal(960), 1700 if i % 2 else 2500, 7000) * _exp(.02, 300, .0003), i * .5 + .01, .8)
    return out


def _rain(r, s):
    return _bed(r, s, 500, 11000, .4) * .55 * (.85 + .15 * _slow(r, s)) + _drops(r, s, 90, 1500, 6500, 170, .5)


def _wind(r, s):
    v = _slow(r, s, .5)
    return _moving(r, s, lambda p: 220 + 520 * v[min(len(v) - 1, int(p * len(v)))], .55) * v + .4 * _bed(r, s, 40, 400) * v


def _waves(r, s):
    t = _t(s)
    v = (.5 + .5 * np.sin(TAU * t / 7.3 - 1.4)) ** 2.4
    return _bed(r, s, 90, 7000, 1) * (.18 + v) + .3 * _bed(r, s, 2500, 12000, .2) * np.roll(v, int(.7 * SR))


def _thunder(r, s):
    out = np.zeros(int(s * SR))
    for a in np.sort(r.uniform(0, s * .5, 7)):
        d = min(s - a, r.uniform(1, 2.6))
        _put(out, _band(r.standard_normal(len(_t(d))), 28, r.uniform(140, 420)) * _exp(d, 3 / d, .05), a, r.uniform(.4, 1))
    _put(out, _band(r.standard_normal(len(_t(.5))), 300, 6000) * _exp(.5, 11, .001), .02, .5)
    return np.tanh(3 * out / (np.abs(out).max() + 1e-9))


def _fire(r, s):
    return .5 * _bed(r, s, 60, 900, 1.2) * _slow(r, s, 3) + _drops(r, s, 22, 900, 5000, 260, 1.1)


def _stream(r, s):
    return .35 * _bed(r, s, 350, 5000, .8) + _drops(r, s, 55, 350, 1500, 90, .45)


def _birds(r, s):
    out, a = .02 * _bed(r, s, 500, 6000), .1
    while a < s - .5:
        f, n, d = r.uniform(2400, 4600), r.integers(2, 7), r.uniform(.05, .12)
        v = r.uniform(.25, 1)
        for i in range(n):
            _put(out, _sweep(f * r.uniform(.9, 1.3), f * r.uniform(.8, 1.2), d) * np.sin(np.pi * _t(d) / d), a + i * d * 1.5, v)
        a += n * d * 1.5 + r.uniform(.15, .9)
    return out


def _night(r, s):
    t = _t(s)
    a = np.sin(TAU * 4300 * t) * (np.sin(TAU * 27 * t) > 0) * ((t * 1.45 % 1) < .45)
    b = np.sin(TAU * 3650 * t) * (np.sin(TAU * 31 * t) > .2) * (((t + .4) * 1.05 % 1) < .38)
    return .5 * _band(a, 2500, 9000) + .3 * _band(b, 2500, 9000) + .05 * _bed(r, s, 80, 1500)


def _crowd(r, s):
    """Many voices without words: noise in the vowels' bands, moving at a talker's pace."""
    out = np.zeros(int(s * SR))
    for _ in range(9):
        f = r.uniform(300, 750)
        out += (_band(r.standard_normal(len(out)), f, f * 1.5) + .5 * _band(r.standard_normal(len(out)), f * 2.6, f * 3.4)) * np.clip(_slow(r, s, 5) * 1.5 - .5, 0, 1) * r.uniform(.4, 1)
    return _room(out, .6, .4, r, 3500)[:len(out)]


def _hum(r, s):
    t = _t(s)
    return sum(np.sin(TAU * 50 * h * t + h) / h ** 1.2 for h in (1, 2, 3, 4, 6)) + .5 * _bed(r, s, 100, 1500, 1)


def _breath(inward):
    def go(r, s):
        p = _t(s) / s
        x = _moving(r, s, (lambda q: 900 + 1700 * q) if inward else (lambda q: 2100 - 1300 * q), .7)
        return x * (p ** 1.3 * np.minimum(1, (1 - p) / .12) if inward else np.minimum(1, p / .12) * (1 - p) ** 1.5)
    return go


SOUNDS: dict[str, tuple[str, float, bool, object]] = {
    "whoosh": ("transition", .7, False, _whoosh), "swish": ("transition", .3, False, _swish), "riser": ("transition", 2.5, False, _riser), "fall": ("transition", 1.6, False, _fall),
    "impact": ("transition", 1.8, False, _impact), "sub-drop": ("transition", 1.8, False, _subdrop), "glitch": ("transition", .5, False, _glitch), "tape-stop": ("transition", 1, False, _tape),
    "reverse-cymbal": ("transition", 1.4, False, _reverse), "record-scratch": ("transition", .6, False, _scratch),
    "click": ("interface", .1, False, _click), "pop": ("interface", .13, False, _pop), "bubble": ("interface", .32, False, _bubble), "tick": ("interface", .06, False, _tick),
    "ding": ("interface", 1.4, False, _ding), "notification": ("interface", 1, False, _notify), "error": ("interface", .35, False, _error), "success": ("interface", 1.2, False, _success),
    "typing": ("interface", 2, True, _typing), "camera": ("interface", .25, False, _camera), "coin": ("interface", .6, False, _coin),
    "boing": ("cartoon", .9, False, _boing), "slide-up": ("cartoon", .6, False, _slide(420, 1900)), "slide-down": ("cartoon", .8, False, _slide(1900, 360)), "bonk": ("cartoon", .35, False, _bonk),
    "squeak": ("cartoon", .25, False, _squeak), "drum-roll": ("cartoon", 2.4, False, _roll), "rimshot": ("cartoon", 1.5, False, _rimshot), "sad-trombone": ("cartoon", 3, False, _trombone),
    "tada": ("cartoon", 1.6, False, _tada), "power-up": ("cartoon", .8, False, _power(True)), "game-over": ("cartoon", 1.3, False, _power(False)), "laser": ("cartoon", .4, False, _laser),
    "footsteps": ("real", 3, True, _steps), "knock": ("real", .7, False, _knock), "applause": ("real", 4, False, _applause), "crowd": ("real", 6, True, _crowd), "explosion": ("real", 2.6, False, _explosion),
    "alarm": ("real", 2, True, _alarm), "siren": ("real", 4.8, True, _siren), "phone-ring": ("real", 3, True, _phone), "heartbeat": ("real", 3.5, True, _heart), "clock": ("real", 4, True, _clock),
    "sigh": ("real", 1, False, _breath(False)), "gasp": ("real", .45, False, _breath(True)), "machine-hum": ("real", 5, True, _hum),
    "rain": ("place", 8, True, _rain), "wind": ("place", 8, True, _wind), "waves": ("place", 14.6, True, _waves), "thunder": ("place", 5, False, _thunder), "fire": ("place", 8, True, _fire),
    "stream": ("place", 8, True, _stream), "birds": ("place", 8, True, _birds), "night": ("place", 8, True, _night),
}
PEAK = {"place": .5, "interface": .6}


def make(name: str, seconds: float = 0, seed: int = 0) -> np.ndarray:
    group, natural, endless, how = SOUNDS[name]
    s = max(.03, min(600.0, float(seconds or natural)))
    r = np.random.default_rng(seed + sum(map(ord, name)))
    if endless and s > 30:  # a long bed is a piece that goes round with a soft seam
        one, n = make(name, 24, seed), int(s * SR)
        f = SR
        ring = one[:-f].copy()
        ring[:f] = one[:f] * np.linspace(0, 1, f) ** .5 + one[-f:] * np.linspace(1, 0, f) ** .5
        return np.resize(ring, n)
    x = np.asarray(how(r, s), dtype=np.float64)
    x = x - x.mean()
    n = min(len(x), int(.004 * SR))
    x[-n:] *= np.linspace(1, 0, n)
    if endless:
        f = min(len(x) // 4, int(.05 * SR))
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
    x = x / (np.abs(x).max() + 1e-9) * PEAK.get(group, .8)
    return (x * min(1.0, .2 / (float(np.sqrt((x ** 2).mean())) + 1e-9))).astype(np.float32)  # a steady tone would be far louder than a knock


def save(x: np.ndarray, f: Path) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(f), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
