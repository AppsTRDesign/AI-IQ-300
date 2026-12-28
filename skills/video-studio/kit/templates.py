"""Whole videos from ready templates: hook, scenes, moving texts, cuts on the beat, music and closing card, as a Video Studio project.
Usage: list [--json]  |  show <template>
       make <template> <videos/name.mp4> --media "a.jpg|b.mp4|c.jpg" --title "..." [--sub "..."] [--items "line|line = value|..."] [--brand "..."] [--cta "ornek.com"]
            [--price "79 TL"] [--old "110 TL"] [--logo logo.png] [--for tiktok|reels|shorts|story|post|square|youtube] [--size 9:16|16:9|1:1|4:5] [--theme sunset] [--accent #ff5500]
            [--music upbeat|song.mp3|none] [--say "line|line"] [--seconds 20] [--words talk.words.json] [--caption caption-pop|caption-box|caption-clean] [--lang tr]
       beats <song.mp3>   tempo and where the beats fall

It writes videos/<name>.timeline.json and the moving layers beside it (videos/<name>-parts). Then: edit_video {"base": "videos/<name>.timeline.json"} renders it, and any change goes with the same call.
Items: one per scene; "Latte = 85 TL" gives name and value, "12500+ = happy customers" a counting number, "words = who" a quote. No media: moving grounds are used. A talking video: its words are heard by itself.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion  # noqa: E402
from _ff import exe, info, wk  # noqa: E402
from _parts import PARTS, RECIPES, THEMES  # noqa: E402

FOR = {"tiktok": "9:16", "reels": "9:16", "shorts": "9:16", "story": "9:16", "post": "4:5", "square": "1:1", "youtube": "16:9", "linkedin": "1:1", "x": "16:9"}
MOST = {"shorts": 180, "reels": 180, "story": 60, "x": 140}
MUSIC = {"corporate", "upbeat", "lofi", "cinematic", "acoustic", "electronic", "ambient", "calm"}
TAKES = {"title", "sub", "items", "brand", "cta", "price", "old", "logo", "for", "size", "theme", "accent", "music", "say", "seconds", "words", "caption", "lang", "media"}
PICS, VIDS = {".jpg", ".jpeg", ".png", ".webp"}, {".mp4", ".mov", ".webm", ".mkv", ".m4v"}


def beats(song: str) -> tuple[float, float, float]:
    """Tempo, the first beat's time, and how sure (0-1): the rise of loudness compared with itself later on."""
    import numpy as np
    raw = subprocess.run([exe(), "-v", "error", "-t", "120", "-i", song, "-ac", "1", "-ar", "11025", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    if len(x) < 11025 * 4:
        raise SystemExit(f"{song}: too short to find a beat")
    hop, win = 128, 512
    f = np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win).astype(np.float32)
    s = np.log1p(40 * np.abs(np.fft.rfft(f, axis=1)))
    rise = np.maximum(0, np.diff(s, axis=0)).sum(1)
    rise = rise - np.convolve(rise, np.ones(43) / 43, "same")
    rise = np.maximum(rise, 0)
    fps, n = 11025 / hop, len(rise)
    F = np.abs(np.fft.rfft(rise - rise.mean(), 2 * n)) ** 2
    ac = np.fft.irfft(F)[:n]
    best, bpm = -1.0, 120.0
    for b in np.arange(60, 181, .25):
        lag = 60 * fps / b
        v = sum(np.interp(lag * k, np.arange(n), ac) * w for k, w in ((1, 1), (2, .6), (4, .4))) * np.exp(-.5 * (np.log2(b / 118) / .8) ** 2)
        if v > best:
            best, bpm = v, float(b)
    lag = 60 * fps / bpm
    at = np.arange(0, lag, 1)
    grid = [np.interp(np.arange(a, n - 1, lag), np.arange(n), rise).mean() for a in at]
    first = float(at[int(np.argmax(grid))]) / fps + win / 2 / 11025
    return round(bpm, 1), round(first % (60 / bpm), 3), round(min(1.0, float(np.max(grid)) / (rise.mean() * 6 + 1e-9)), 2)


def listed(text: str) -> list[str]:
    return [x.strip() for x in str(text or "").split("|") if x.strip()]


def media(text: str) -> list[str]:
    out = []
    for m in listed(text):
        p = Path(m)
        got = sorted(f.as_posix() for f in p.iterdir() if f.suffix.lower() in PICS | VIDS) if p.is_dir() else [p.as_posix()]
        for f in got:
            if not Path(f).is_file() or Path(f).suffix.lower() not in PICS | VIDS:
                raise SystemExit(f"{f}: a picture or video that exists (jpg, png, webp, mp4, mov, webm)")
        out += got
    return out


class Build:
    def __init__(self, name: str, out: str, o: dict):
        self.r, self.o = RECIPES[name], o
        self.out = Path(out)
        if self.out.suffix != ".mp4" or self.out.is_absolute():
            raise SystemExit("the second word is the video to come, inside the working folder: videos/name.mp4")
        if bad := set(o) - TAKES:
            raise SystemExit(f"not known: --{', --'.join(sorted(bad))}")
        if o.get("for") and o["for"] not in FOR:
            raise SystemExit("--for: " + ", ".join(FOR))
        self.size = o.get("size") or FOR.get(o.get("for", "")) or self.r["aspects"].split()[0]
        self.W, self.H = motion.size(self.size)
        self.theme = o.get("theme") or self.r["theme"]
        self.dir = self.out.parent / f"{self.out.stem}-parts"
        self.flat = bool(self.r.get("device") or self.r.get("ground")) or not o.get("media")  # texts stand on the theme's own ground, not on a picture
        self.jobs: list[tuple[str, str, dict]] = []
        self.scenes: list[dict] = []
        self.clips: list[dict] = []
        texts = " ".join(str(o.get(k, "")) for k in ("title", "sub", "items", "brand", "cta"))
        self.lang = o.get("lang") or ("tr" if re.search("[ğışİĞŞ]", texts) else "en")
        self.v = {k: str(o.get(k, "")) for k in ("title", "sub", "brand", "cta", "price", "old")}

    def part(self, name: str, vals: dict, secs: float, place: str = "") -> str:
        ext = ".mp4" if PARTS[name].get("solid") else ".webm"
        opt = {"size": f"{self.W}x{self.H}", "theme": self.theme, "seconds": f"{secs:.2f}", "lang": self.lang, **({"flat": "1"} if self.flat else {}), **({"accent": self.o["accent"]} if self.o.get("accent") else {}), **({"place": place} if place else {}), **vals}
        for n, f, was in self.jobs:
            if n == name and was == opt:
                return f
        f = (self.dir / f"{len(self.jobs) + 1:02d}-{name}{ext}").as_posix()
        self.jobs.append((name, f, opt))
        return f

    def layer(self, name: str, vals: dict, start: float, secs: float, place: str = "") -> None:
        empty = {k: "" for k in PARTS[name]["f"]}
        if PARTS[name]["f"] and not any(str(x).strip() for x in vals.values()):
            return
        self.clips.append({"type": "video", "src": self.part(name, {**empty, **vals}, secs, place), "start": round(max(0, start), 3), "x": 0, "y": 0, "scale": 1, "volume": 0, "name": name})

    def fill(self, vals: dict, extra: dict | None = None) -> dict:
        v = {**self.v, **(extra or {})}
        return {k: re.sub(r"\{(\w+)\}", lambda m: str(v.get(m[1], "")), t) for k, t in vals.items()}

    def run(self) -> dict:
        r, o = self.r, self.o
        files, items = media(o.get("media", "")), listed(o.get("items"))
        song = o.get("music", r["music"])
        song = "" if song == "none" else song
        if song and song not in MUSIC and not Path(song).is_file():
            raise SystemExit(f"--music: {', '.join(sorted(MUSIC))}, none or a sound file")
        if r.get("talk"):
            total = self.talk(files)
        else:
            total = self.show(files, items, song)
        if r.get("progress"):
            self.layer("progress", {}, 0, total)
        if o.get("for") in MOST and total > MOST[o["for"]]:
            print(f"note: {total:.0f} s; {o['for']} takes at most {MOST[o['for']]} s")
        self.dir.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(3) as pool:  # each part is its own process with its own browser
            for name, said in pool.map(self.draw, self.jobs):
                for line in said.splitlines():
                    if line.startswith("note:"):
                        print(f"{name}: {line[6:]}")
        spec = {"width": self.W, "height": self.H, "fps": 30, "scenes": self.scenes, "clips": self.clips, "look": r["look"] if r["look"] != "none" else None, "output": self.out.as_posix()}
        if song:
            spec["music"] = {"src": song, "volume": .3 if r.get("talk") else .55 if o.get("say") else .8}
        if o.get("logo"):
            if not Path(o["logo"]).is_file():
                raise SystemExit(f"{o['logo']} is not there")
            spec["logo"] = {"src": o["logo"], "position": "top_right", "size": .14}
        spec = {k: v for k, v in spec.items() if v is not None}
        f = self.out.with_name(self.out.stem + ".timeline.json")
        f.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
        return {"project": f.as_posix(), "seconds": round(total, 1), "size": self.size, "scenes": len(self.scenes), "layers": len(self.clips)}

    def draw(self, job: tuple[str, str, dict]) -> tuple[str, str]:
        name, f, opt = job
        argv = [sys.executable, str(Path(__file__).with_name("motion.py")), "make", name, f]
        for k, v in opt.items():
            argv.append(f"--{k}={v}")
        p = subprocess.run(argv, capture_output=True, encoding="utf-8", errors="replace", creationflags=0x08000000 if sys.platform == "win32" else 0)
        if p.returncode:
            raise SystemExit(f"{name}: {(p.stderr or p.stdout).strip()[-400:]}")
        return name, p.stdout

    def stick(self, item: str, secs: float) -> str:
        """act:mood+act@place = words / words   or   (a told line)"""
        left, _, right = (x.strip() for x in item.partition("="))
        if not right:
            left, right = "talk", left
        acts, _, place = left.partition("@")
        a, _, b = (x.strip() for x in acts.partition("+"))
        line = " ".join(re.findall(r"\((.*?)\)", right))
        said = re.sub(r"\(.*?\)", "", right).strip()
        one, _, two = (x.strip() for x in said.partition(" / "))
        return self.part("stick-scene", {"action": a, "text": one, "action2": b, "text2": two, "at": place.strip() or "none", "line": line}, secs)

    def ground(self, secs: float) -> dict:
        g = self.r.get("ground") or {"sale": "ground-stripes"}.get(self.o.get("_name", ""), "ground-mesh")
        return {"src": self.part(g, {}, secs), "dur": secs}

    def show(self, files: list[str], items: list[str], song: str) -> float:
        r, o = self.r, self.o
        beat = r["beat"]
        if r.get("stick") and not items:
            raise SystemExit(r["about"])
        if r.get("chat"):
            beat = max(4, len(items) * .85 + 2)
        n_open = 1 if r.get("open") else 0
        n = max(len(items), len(files) - (n_open if len(files) > len(items) else 0)) if not (r.get("chat") or r.get("ground") or r.get("end")) else 1 if r.get("chat") else 0
        if not n and not n_open and not r.get("end"):
            raise SystemExit("give --media and --items")
        close = 3.6 if r.get("close") else 0
        first = max(2.6, beat) if n_open else 0
        if o.get("seconds"):
            left = float(o["seconds"]) - first - close
            if n and left / n < 1:
                raise SystemExit(f"{o['seconds']} s is too short for {n} scenes")
            beat = left / n if n else beat
            first = float(o["seconds"]) - close if not n else first
        td = 0 if r.get("wipe") or r.get("motion") == "none" else .5
        shift = 0.0
        if song and song not in MUSIC:  # the user's own song: every cut falls on one of its beats
            bpm, at, sure = beats(song)
            if sure >= .25:
                one = 60 / bpm
                beat, first = max(1, round((beat - td) / one)) * one + td, max(1, round((first - at) / one)) * one + at if first else 0
                print(f"cuts on the beat of {Path(song).name}: {bpm:g} a minute")
        lens = ([first] if n_open else []) + [beat] * n + ([close] if close else [])
        if r.get("end"):
            lens = [float(o.get("seconds") or beat)]
        at, starts = shift, []
        for i, d in enumerate(lens):  # an overlapping cut eats its length
            starts.append(at)
            at += d - (td if i + 1 < len(lens) else 0)
        shown = files if files else []
        k = 0
        for i, d in enumerate(lens):
            last = bool(close) and i == len(lens) - 1
            if last:
                sc = {"src": self.part("end-card", {"name": self.v["brand"] or self.v["title"], "text": self.v["sub"] if self.v["brand"] else "", "cta": self.v["cta"], **({"image": o["logo"]} if o.get("logo") else {"image": ""})}, d), "dur": d}
            elif r.get("stick"):
                sc = {"src": self.stick(items[i], d), "dur": round(d, 3), "motion": "none"}
            elif shown and not r.get("device"):
                src = shown[k % len(shown)]
                sc = {"src": src, "dur": round(d, 3), "motion": r.get("motion", "auto") if Path(src).suffix.lower() in PICS else None, "volume": 0}
                if Path(src).suffix.lower() in VIDS and (have := info(src)["dur"]) < d:
                    sc["stretch"] = True
                    if have * 2.5 < d:
                        raise SystemExit(f"{src} lasts {have:.1f} s, the scene {d:.1f} s: a longer clip or shorter --seconds")
                k += 1
            else:
                sc = self.ground(round(d, 3))
            sc = {a: b for a, b in sc.items() if b is not None}
            sc["transition"] = ("cut" if not td else r.get("transition", "fade"))
            if td:
                sc["transition_dur"] = td
            self.scenes.append(sc)
            if r.get("dark") and not last:
                self.layer("shade", {}, starts[i], d)
        if n_open:
            name, vals = r["open"]
            if r.get("count"):
                self.layer("countdown", {"from": "3"}, 0, min(3, lens[0]), "top" if self.H > self.W else "bottom")
            self.layer(name, self.fill(vals), .1, lens[0] - .1 - td, "")
        if r.get("title_first"):
            self.layer(r["title_first"][0], self.fill(r["title_first"][1]), .2, max(1, min(beat, 3) - .3))
        if r.get("pin"):
            self.layer(r["pin"][0], self.fill(r["pin"][1]), .3, max(1, lens[0] - .5), "top")
        price = r.get("extra") if self.v["price"] else None
        for i in range(n):
            j = i + n_open
            s, d = starts[j] + (.15 if not td else td), lens[j] - (.15 if not td else td * 2)
            if r.get("stick"):
                continue
            if r.get("chat"):
                self.layer("chat", {"lines": "|".join(items)}, s, d)
                continue
            if r.get("device") and shown:
                self.layer("device", {"image": shown[i % len(shown)]}, s, d)
            if i < len(items):
                left, _, right = (x.strip() for x in items[i].partition("="))
                m = re.match(r"(\D*)([\d.,]*\d)(.*)", left)
                whole = m[2] if m else ""
                whole = re.sub(r"[.,](?=\d{3}(\D|$))", "", whole).replace(",", ".")
                it = {"item": left, "value": right, "who": right, "n": i + 1, "of": len(items), "number": whole, "pre": m[1] if m else "", "unit": m[3] if m else ""}
                name, vals, *place = r["each"]
                place = place[0] if place else ""
                if name == "count-up" and not whole:
                    raise SystemExit(f'"{items[i]}": this template counts numbers, write "12500+ = happy customers"')
                if price and i == n - 1:
                    place = "top"
                self.layer(name, self.fill(vals, it), s, d, place)
        if price:
            self.layer(price[0], self.fill(price[1]), starts[n_open + n - 1] + .5, lens[n_open + n - 1] - .5 - td, "bottom")
        if r.get("sticker") and n:
            self.layer(r["sticker"][0], self.fill(r["sticker"][1]), starts[n_open] + .2, starts[n_open + n - 1] + lens[n_open + n - 1] - starts[n_open] - .3, "top")
        if r.get("wipe"):
            w = PARTS[r["wipe"]]["sec"]
            for s in starts[1:]:
                self.layer(r["wipe"], {}, s - w / 2, w)
        for i, line in enumerate(listed(o.get("say"))):
            if i < len(self.scenes):
                self.scenes[i]["say"] = line
        return starts[-1] + lens[-1]

    def talk(self, files: list[str]) -> float:
        r, o = self.r, self.o
        if len(files) != 1 or Path(files[0]).suffix.lower() not in VIDS:
            raise SystemExit("this template needs --media with one talking video")
        i = info(files[0])
        if not i["audio"]:
            raise SystemExit(f"{files[0]} has no sound")
        full = i["dur"]
        self.scenes.append({"src": files[0], "dur": round(full, 3), "fit": "cover", "transition": "fade", "transition_dur": .5})
        w = o.get("words")
        if not w:
            self.dir.mkdir(parents=True, exist_ok=True)
            srt = self.dir / "talk.srt"
            print("hearing the words...")
            p = subprocess.run([sys.executable, str(Path(__file__).with_name("subtitles.py")), "hear", files[0], str(srt), "--words", *(["--lang", o["lang"]] if o.get("lang") else [])], capture_output=True, encoding="utf-8", errors="replace")
            w = str(srt.with_suffix("")) + ".words.json"
            if p.returncode or not Path(w).is_file():
                raise SystemExit(f"the words were not heard: {(p.stderr or p.stdout).strip()[-400:]}")
            print(f"read them for wrong names before rendering: {w} (then the same command with --words {w})")
        self.dir.mkdir(parents=True, exist_ok=True)
        cap = (self.dir / "captions.webm").as_posix()
        style = o.get("caption") or r["caption"]
        lay = [sys.executable, str(Path(__file__).with_name("motion.py")), "captions", w, cap, f"--style={style}", f"--size={self.W}x{self.H}", f"--theme={self.theme}", f"--lang={self.lang}", *([f"--accent={o['accent']}"] if o.get("accent") else [])]
        p = subprocess.run(lay, capture_output=True, encoding="utf-8", errors="replace")
        if p.returncode:
            raise SystemExit((p.stderr or p.stdout).strip()[-400:])
        self.clips.append({"type": "video", "src": cap, "start": 0, "x": 0, "y": 0, "scale": 1, "volume": 0, "name": style})
        hook = r["hook"]
        self.layer(hook[0], self.fill(hook[1]), .2, min(4, full / 2), hook[2])
        if self.v["brand"]:
            self.layer(r["name"][0], self.fill(r["name"][1]), min(4.6, full / 2 + .3), min(4, full / 2 - .4), "top")  # below are the captions
        if not r.get("close"):
            return full
        self.scenes.append({"src": self.part("end-card", {"name": self.v["brand"] or self.v["title"], "text": self.v["sub"], "cta": self.v["cta"], "image": o.get("logo", "")}, 4), "dur": 4})
        return full + 3.5


def main(argv: list[str]) -> None:
    if not argv:
        raise SystemExit(__doc__)
    as_json = "--json" in argv
    cmd, *rest = [a for a in argv if a != "--json"]
    plain, o = motion.fields(rest)
    if cmd == "list":
        if as_json:
            print(json.dumps({"templates": [{"id": k, "about": r["about"], "sizes": r["aspects"].split(), "theme": r["theme"], "music": r["music"], "talk": bool(r.get("talk"))} for k, r in RECIPES.items()],
                              "themes": {k: v[:4] for k, v in THEMES.items()}, "music": sorted(MUSIC), "platforms": FOR, "sizes": list(motion.SIZES)}))
            return
        for k, r in RECIPES.items():
            print(f"{k}: {r['about']}. {r['aspects']}, {r['theme']}, {r['music'] or 'own sound'}")
        print("themes: " + ", ".join(THEMES))
    elif cmd == "beats":
        bpm, at, sure = beats(plain[0])
        print(f"{bpm:g} beats a minute, the first at {at} s, one every {60 / bpm:.3f} s, sure {sure:.0%}")
    elif cmd in ("show", "make"):
        if not plain or plain[0] not in RECIPES:
            raise SystemExit(f"no template {plain[0] if plain else ''}: " + ", ".join(RECIPES))
        r = RECIPES[plain[0]]
        if cmd == "show":
            uses = [r[k][0] for k in ("open", "title_first", "each", "extra", "sticker", "name", "hook", "pin") if r.get(k)] + [x for x in (r.get("caption"), r.get("wipe"), "end-card" if r.get("close") else "") if x]
            takes = " ".join(sorted("--" + k for k in ("title", "sub", "brand", "price", "old") if f"{{{k}}}" in json.dumps(r)))
            print(f"{plain[0]}: {r['about']}\nsizes {r['aspects']}; theme {r['theme']}; music {r['music'] or 'the video own sound'}; a scene {r['beat'] or '-'} s\nparts: {', '.join(uses)}\ntakes: --media {takes} {'' if r.get('talk') else '--items '}--cta --logo")
            return
        if len(plain) != 2:
            raise SystemExit("make <template> <videos/name.mp4> ...")
        d = Build(plain[0], plain[1], o).run()
        print(json.dumps(d) if as_json else f"written: {d['project']}: {d['size']}, {d['seconds']} s, {d['scenes']} scenes, {d['layers']} layers\nnow render it: edit_video {{\"base\": \"{d['project']}\"}}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
