"""Subtitles from speech or a text: heard, cut for reading, checked, turned into .srt / .vtt / word-by-word .ass, burned in.
Usage: hear <video|audio> <out.srt> [--lang tr] [--model small] [--words]  |  check <file.srt>  |  fix <in.srt> <out.srt> [--chars 42] [--cps 17]
       convert <in.srt> <out.vtt|.ass|.txt>  |  shift <in.srt> <out.srt> -0.8  |  burn <video> <file.srt|.ass> <out.mp4> [--style plain|box|pop] [--size 5]

At most two lines, 42 characters each (vertical video 26), 17 characters a second. --words writes <out>.words.json for word-by-word captions; pop needs it beside the srt.
Read what was heard: names and foreign words are often wrong.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ff import ENC, clock, exe, info, run, wk  # noqa: E402


def t2s(t: str) -> float:
    h, m, s = ([0, 0, 0] + [float(x) for x in t.replace(",", ".").split(":")])[-3:]
    return h * 3600 + m * 60 + s


def s2t(s: float, dot: str = ",") -> str:
    ms = max(0, round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{dot}{ms % 1000:03d}"


def read(f: str) -> list[dict]:
    t = Path(f).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    out = [{"a": t2s(m[1]), "b": t2s(m[2]), "t": m[3].strip()} for m in re.finditer(r"(\d+:[\d:.,]+)\s*-->\s*(\d+:[\d:.,]+)[^\n]*\n(.*?)(?=\n\s*\n|\Z)", t, re.S)]
    if not out:
        raise SystemExit(f"{f}: no subtitles in it")
    return out


def fold(t: str, n: int) -> str:
    """One or two lines of about the same length, cut at a comma or a small word when one is near."""
    t = " ".join(t.split())
    if len(t) <= n:
        return t
    best = min((m.start() for m in re.finditer(" ", t)), key=lambda k: abs(k - len(t) / 2) - (6 if t[k - 1] in ",;:" else 0) + (100 if max(k, len(t) - k - 1) > n else 0), default=0)
    return t[:best] + "\n" + t[best + 1:] if best else t


def cut(rows: list[dict], chars: int, cps: float) -> list[dict]:
    out = []
    for r in rows:
        t, n = " ".join(r["t"].split()), 2 * chars
        parts = []
        while len(t) > n:
            k = max((m.end() for m in re.finditer(r"[.!?…,;:]\s", t[:n + 1])), default=0)
            k = k if k > n * .4 else t.rfind(" ", 0, n + 1)
            k = k if k > 0 else n
            parts.append(t[:k].strip())
            t = t[k:].strip()
        parts.append(t)
        whole, a = sum(map(len, parts)), r["a"]
        for p in parts:
            b = a + (r["b"] - r["a"]) * len(p) / max(1, whole)
            out.append({"a": a, "b": b, "t": fold(p, chars)})
            a = b
    for x, y in zip(out, [*out[1:], {"a": 1e9}]):  # longer on the screen where there is room before the next
        need = max(1.0, len(x["t"].replace("\n", " ")) / cps)
        x["b"] = min(max(x["b"], x["a"] + need), y["a"] - .04, x["a"] + 7)
    return out


def write(rows: list[dict], f: str, words: list | None = None, size: float = 5, style: str = "plain", w: int = 1920, h: int = 1080) -> None:
    p = Path(f)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix == ".srt":
        s = "\n".join(f"{i}\n{s2t(r['a'])} --> {s2t(r['b'])}\n{r['t']}\n" for i, r in enumerate(rows, 1))
    elif p.suffix == ".vtt":
        s = "WEBVTT\n\n" + "\n".join(f"{s2t(r['a'], '.')} --> {s2t(r['b'], '.')}\n{r['t']}\n" for r in rows)
    elif p.suffix == ".txt":
        s = " ".join(r["t"].replace("\n", " ") for r in rows) + "\n"
    elif p.suffix == ".ass":
        a = lambda x: f"{int(x // 3600)}:{int(x // 60 % 60):02d}:{x % 60:05.2f}"  # noqa: E731
        px, low = round(h * size / 100 * ((.9 if style == 'pop' else .62) if h > w else 1)), round(h * (.2 if h > w else .07))
        border = "3,{0},0".format(round(px * .28)) if style == "box" else f"1,{max(2, px // 14)},{max(1, px // 28)}"
        s = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
             f"Style: D,{'Arial Black' if style == 'pop' else 'Arial'},{px},&H00FFFFFF,&H00FFFFFF,{'&H40000000' if style == 'box' else '&H00101010'},&H80000000,-1,0,0,0,100,100,0,0,{border},2,{w // 14},{w // 14},{low},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
        clean = lambda t: t.replace("{", "(").replace("}", ")").replace("\n", "\\N")  # noqa: E731
        if style == "pop" and words:
            groups, now = [], []
            for x in words:
                if now and (len(now) >= 4 or sum(len(q["t"]) + 1 for q in now) + len(x["t"]) > 20 or x["a"] - now[-1]["b"] > .5 or now[-1]["t"][-1:] in ".!?"):
                    groups.append(now)
                    now = []
                now.append(x)
            groups += [now] if now else []
            for g, nxt in zip(groups, [*groups[1:], None]):
                for i, x in enumerate(g):
                    end = g[i + 1]["a"] if i + 1 < len(g) else min(x["b"] + .25, nxt[0]["a"] if nxt else 1e9)
                    s += f"Dialogue: 0,{a(x['a'])},{a(end)},D,,0,0,0,," + " ".join(f"{{\\c&H2AD4FF&\\fscx108\\fscy108}}{clean(q['t'])}{{\\r}}" if q is x else clean(q["t"]) for q in g) + "\n"
        else:
            s += "".join(f"Dialogue: 0,{a(r['a'])},{a(r['b'])},D,,0,0,0,,{clean(r['t'])}\n" for r in rows)
    else:
        raise SystemExit(".srt, .vtt, .ass or .txt")
    p.write_text(s, encoding="utf-8")
    if p.name != "s.ass":
        print(f"written: {f}: {len(rows)} subtitles")


def faults(rows: list[dict], chars: int, cps: float) -> list[str]:
    say = []
    for i, r in enumerate(rows, 1):
        t, d = r["t"].replace("\n", " "), r["b"] - r["a"]
        at = f"{i} ({clock(r['a'])})"
        if d <= 0:
            say.append(f"{at}: ends before it starts")
        elif len(t) / d > cps * 1.15:
            say.append(f"{at}: {len(t) / d:.0f} characters a second, too fast to read")
        if r["t"].count("\n") > 1:
            say.append(f"{at}: {r['t'].count(chr(10)) + 1} lines")
        if (m := max(map(len, r["t"].split("\n")))) > chars:
            say.append(f"{at}: a line of {m}")
        if i < len(rows) and rows[i]["a"] < r["b"] - .001:
            say.append(f"{at}: runs into the next")
    return say


def main(argv: list[str]) -> None:
    heard = "--words" in argv
    plain, o = wk.args([("\0" + a if re.fullmatch(r"-\d.*", a) else a) for a in argv if a != "--words"])
    plain = [p.replace("\0", "") for p in plain]
    if len(plain) < 2 or plain[0] not in ("hear", "check", "fix", "convert", "shift", "burn"):
        print(__doc__)
        raise SystemExit(2)
    act, chars, cps = plain[0], int(o.get("chars", 42)), float(o.get("cps", 17))
    if act == "check":
        rows = read(plain[1])
        say = faults(rows, chars, cps)
        print(f"{len(rows)} subtitles, to {clock(rows[-1]['b'])}\n" + ("- " + "\n- ".join(say[:30]) + "\nfix puts most of it right" if say else "nothing to object"))
        raise SystemExit(1 if say else 0)
    if len(plain) < 3:
        raise SystemExit("in and out")
    if act == "hear":
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise SystemExit("faster-whisper is missing: pip install faster-whisper") from None
        i = info(plain[1])
        if not i["audio"]:
            raise SystemExit("it has no sound")
        if i["w"] and i["h"] > i["w"] and "chars" not in o:
            chars = 26
        print(f"listening to {clock(i['dur'])} (the model {o.get('model', 'small')} is loaded once)...", flush=True)
        m = WhisperModel(o.get("model", "small"), device="cpu", compute_type="int8")
        import subprocess

        import numpy as np
        # decoded here: the library's own reader fails with newer PyAV
        raw = subprocess.run([exe(), "-v", "error", "-nostdin", "-i", plain[1], "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
        segs, about = m.transcribe(np.frombuffer(raw, np.int16).astype(np.float32) / 32768, language=o.get("lang"), word_timestamps=True, vad_filter=True)
        words = []
        for s in segs:
            words += [{"a": round(w.start, 3), "b": round(w.end, 3), "t": w.word.strip(), "p": round(w.probability, 2)} for w in s.words if w.word.strip()]
            print(f"  {clock(s.end)}", end="\r", flush=True)
        if not words:
            raise SystemExit("no speech heard")
        rows, now = [], []
        for w in words:
            if now and (w["a"] - now[-1]["b"] > .7 or len(" ".join(q["t"] for q in now)) + len(w["t"]) + 1 > 2 * chars or now[-1]["t"][-1:] in ".!?…" and len(" ".join(q["t"] for q in now)) > chars * .5):
                rows.append(now)
                now = []
            now.append(w)
        rows.append(now)
        rows = cut([{"a": g[0]["a"], "b": g[-1]["b"], "t": " ".join(q["t"] for q in g)} for g in rows], chars, cps)
        write(rows, plain[2])
        if heard:
            Path(plain[2]).with_suffix(".words.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        weak = [f"{w['t']} ({clock(w['a'])})" for w in words if w["p"] < .45]
        print(f"language: {about.language}" + (f"\nheard with doubt, look at them: {', '.join(weak[:15])}" if weak else ""))
    elif act == "fix":
        rows = cut(read(plain[1]), chars, cps)
        write(rows, plain[2])
        print("\n".join(faults(rows, chars, cps)[:10]) or "clean")
    elif act == "convert":
        write(read(plain[1]), plain[2])
    elif act == "shift":
        d = float(plain[3])
        write([{**r, "a": r["a"] + d, "b": r["b"] + d} for r in read(plain[1]) if r["b"] + d > 0], plain[2])
    else:
        v, sub, out = plain[1], plain[2], plain[3] if len(plain) > 3 else str(Path(plain[1]).with_stem(Path(plain[1]).stem + "-sub"))
        i = info(v)
        with tempfile.TemporaryDirectory(dir=".") as t:
            f = Path(t).name + "/s.ass"
            if sub.endswith(".ass"):
                Path(f).write_bytes(Path(sub).read_bytes())
            else:
                w = Path(sub).with_suffix(".words.json")
                style = o.get("style", "plain")
                if style == "pop" and not w.is_file():
                    raise SystemExit(f"pop needs {w.name}: hear ... --words")
                write(read(sub), f, json.loads(w.read_text(encoding="utf-8")) if style == "pop" else None, float(o.get("size", 5)), style, i["w"], i["h"])
            run("-i", v, "-vf", f"ass={f}", *ENC[:8], *(["-c:a", "copy"] if i["audio"] else ["-an"]), "-movflags", "+faststart", out)
        print(f"written: {out}; look at it: video-studio/sheet")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
