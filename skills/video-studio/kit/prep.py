"""Raw footage made ready in one step: pauses cut out, another shape, even loudness, noise taken away, still hand, pieces cut and joined, smaller file.
Usage: pauses <in> <out> [--db -34] [--least 0.6] [--keep 0.15]  |  shape <in> <out> 9:16|1:1|4:5|16:9 [--by crop|blur|face]  |  loud <in> <out> [--to -14]  |  clean <in> <out>
       steady <in> <out>  |  cut <in> <out> 0:12-0:31.5 1:02-1:20  |  join <out> <a> <b> ... [--fade 0.4]  |  small <in> <out> --mb 25  |  speed <in> <out> 1.25  |  info <in>

-14 LUFS is what YouTube, Spotify, TikTok and Instagram play at. The source stays. The result goes on with edit_video.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ff import ENC, clock, info, run, wk  # noqa: E402


def sec(t: str) -> float:
    s = 0.0
    for p in t.split(":"):
        s = s * 60 + float(p)
    return s


def keep(src: str, out: str, parts: list[tuple[float, float]], audio: bool, video: bool) -> None:
    lines, names = [], ""
    for i, (a, b) in enumerate(parts):
        if video:
            lines.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}]")
            names += f"[v{i}]"
        if audio:
            d = b - a
            lines.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0, d - .012):.3f}:d=0.012[a{i}]")
            names += f"[a{i}]"
    lines.append(f"{names}concat=n={len(parts)}:v={int(video)}:a={int(audio)}" + ("[v]" if video else "") + ("[a]" if audio else ""))
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "f.txt"
        f.write_text(";\n".join(lines), encoding="utf-8")
        run("-i", src, "-/filter_complex", f, *(["-map", "[v]"] if video else []), *(["-map", "[a]"] if audio else []), *(ENC if video else []), out)


def face(src: str, i: dict) -> float | None:
    """Where the face stands from left (0-1), over twelve moments."""
    import cv2
    c = cv2.VideoCapture(str(src))
    look = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    at = []
    for k in range(12):
        c.set(cv2.CAP_PROP_POS_MSEC, i["dur"] * (k + .5) / 12 * 1000)
        ok, im = c.read()
        if not ok:
            continue
        g = cv2.cvtColor(cv2.resize(im, (640, round(im.shape[0] * 640 / im.shape[1]))), cv2.COLOR_BGR2GRAY)
        f = look.detectMultiScale(g, 1.15, 6, minSize=(36, 36))
        if len(f):
            x, _, w, _ = max(f, key=lambda r: r[2] * r[3])
            at.append((x + w / 2) / 640)
    return sorted(at)[len(at) // 2] if len(at) >= 3 else None


def main(argv: list[str]) -> None:
    plain, o = wk.args([a if not re.fullmatch(r"-\d.*", a) else "\0" + a for a in argv])
    plain, o = [p.replace("\0", "") for p in plain], {k: v.replace("\0", "") for k, v in o.items()}
    act = plain[0] if plain else ""
    if len(plain) < 2 or act not in ("pauses", "shape", "loud", "clean", "steady", "cut", "join", "small", "speed", "info"):
        print(__doc__)
        raise SystemExit(2)
    if act == "join":
        out, src = plain[1], plain[2:]
        parts = [info(f) for f in src]
        if len(src) < 2:
            raise SystemExit("two or more pieces")
        w, h, fps = parts[0]["w"], parts[0]["h"], round(parts[0]["fps"]) or 30
        fade, lines, ins = float(o.get("fade", 0)), [], []
        for i, (f, p) in enumerate(zip(src, parts)):
            ins += ["-i", f]
            lines.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p,settb=AVTB[v{i}]")
            lines.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{p['dur']:.3f}[a{i}]" if p["audio"] else f"anullsrc=r=48000:cl=stereo,atrim=0:{p['dur']:.3f}[a{i}]")
        if fade:
            v, a, t = "[v0]", "[a0]", parts[0]["dur"]
            for i in range(1, len(src)):
                lines += [f"{v}[v{i}]xfade=transition=fade:duration={fade}:offset={t - fade:.3f}[x{i}]", f"{a}[a{i}]acrossfade=d={fade}[y{i}]"]
                v, a, t = f"[x{i}]", f"[y{i}]", t + parts[i]["dur"] - fade
        else:
            lines.append("".join(f"[v{i}][a{i}]" for i in range(len(src))) + f"concat=n={len(src)}:v=1:a=1[v][a]")
            v, a = "[v]", "[a]"
        run(*ins, "-filter_complex", ";".join(lines), "-map", v, "-map", a, *ENC, out)
    else:
        src = plain[1]
        i = info(src)
        if act == "info":
            print(f"{clock(i['dur'])}, {i['w']}x{i['h']}, {i['fps']:.2f} fps, {i['codec']} {i['pix']}, {'sound' if i['audio'] else 'NO sound'}, {i['size'] / 1e6:.1f} MB")
            if i["audio"]:
                s = run("-i", src, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-")
                d = json.loads(s[s.rfind("{"):s.rfind("}") + 1])
                print(f"loudness {d['input_i']} LUFS (goal -14), peak {d['input_tp']} dB" + (" CLIPS" if float(d["input_tp"]) > 0 else ""))
            return
        if len(plain) < 3:
            raise SystemExit("in and out")
        out = plain[2]
        if Path(out).resolve() == Path(src).resolve():
            raise SystemExit("a new file: the source stays")
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        if act in ("pauses", "loud", "clean") and not i["audio"]:
            raise SystemExit("it has no sound")
        same = ["-c:v", "copy"] if i["w"] else []
        snd = [] if out.lower().endswith((".mp3", ".wav", ".flac", ".ogg")) else ["-c:a", "aac", "-b:a", "192k"]
        if act == "pauses":
            s = run("-i", src, "-vn", "-af", f"silencedetect=n={o.get('db', '-34')}dB:d={o.get('least', '0.6')}", "-f", "null", "-")
            quiet = list(zip(map(float, re.findall(r"silence_start: (-?[\d.]+)", s)), [*map(float, re.findall(r"silence_end: ([\d.]+)", s)), i["dur"]]))
            pad, at, parts = float(o.get("keep", .15)), 0.0, []
            for a, b in quiet:
                if a + pad - at > .1:
                    parts.append((at, min(a + pad, i["dur"])))
                at = max(at, b - pad)
            if i["dur"] - at > .15:
                parts.append((at, i["dur"]))
            if not quiet or not parts:
                raise SystemExit(f"no pauses under {o.get('db', '-34')} dB" if not quiet else "everything counts as silence: a lower --db, like -45")
            keep(src, out, parts, True, bool(i["w"]))
            print(f"{len(quiet)} pauses out, {i['dur'] - sum(b - a for a, b in parts):.1f} s shorter")
        elif act == "cut":
            parts = [tuple(map(sec, p.split("-"))) for p in plain[3:]]
            if not parts or any(len(p) != 2 or p[0] >= p[1] or p[1] > i["dur"] + .1 for p in parts):
                raise SystemExit(f"pieces like 0:12-0:31.5, inside {clock(i['dur'])}")
            keep(src, out, parts, i["audio"], bool(i["w"]))
        elif act == "shape":
            m = re.fullmatch(r"(\d+):(\d+)", plain[3] if len(plain) > 3 else "")
            if not m:
                raise SystemExit("shape like 9:16")
            r = int(m[1]) / int(m[2])
            W, H = {(9, 16): (1080, 1920), (1, 1): (1080, 1080), (4, 5): (1080, 1350), (16, 9): (1920, 1080)}.get((int(m[1]), int(m[2])), (round(1080 * max(1, r) / 2) * 2, round(1080 * max(1, r) / r / 2) * 2))
            by = o.get("by", "crop")
            if by == "blur":
                f = f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=28:3,eq=brightness=-0.08[g];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[c];[g][c]overlay=(W-w)/2:(H-h)/2"
            else:
                x = face(src, i) if by == "face" else .5
                if x is None:
                    print("no face found: cut in the middle")
                    x = .5
                f = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:x='min(max(iw*{x:.4f}-ow/2,0),iw-ow)':y=(ih-oh)/2"
            run("-i", src, "-vf", f + ",setsar=1", *ENC, *([] if i["audio"] else ["-an"]), out)
        elif act == "loud":
            goal = f"loudnorm=I={o.get('to', '-14')}:TP=-1.2:LRA=11"
            s = run("-i", src, "-vn", "-af", goal + ":print_format=json", "-f", "null", "-")
            d = json.loads(s[s.rfind("{"):s.rfind("}") + 1])
            run("-i", src, "-af", f"{goal}:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true,aresample=48000", *same, *snd, out)
            print(f"from {d['input_i']} to {o.get('to', '-14')} LUFS")
        elif act == "clean":
            run("-i", src, "-af", "highpass=f=75,afftdn=nr=14:nf=-32:tn=1,deesser=i=0.25,acompressor=threshold=-20dB:ratio=2.5:attack=12:release=180:makeup=2", *same, *snd, out)
        elif act == "steady":
            with tempfile.TemporaryDirectory(dir=".") as t:
                trf = Path(t).name + "/t.trf"
                run("-i", src, "-vf", f"vidstabdetect=shakiness=6:accuracy=12:result={trf}", "-an", "-f", "null", "-")
                run("-i", src, "-vf", f"vidstabtransform=input={trf}:smoothing=18:optzoom=1,unsharp=5:5:0.4", *ENC, out)
        elif act == "speed":
            k = float(plain[3])
            if not .5 <= k <= 4:
                raise SystemExit("0.5 to 4")
            run("-i", src, *(["-vf", f"setpts=PTS/{k}"] if i["w"] else []), *(["-af", f"atempo={min(k, 2)}" + (f",atempo={k / 2}" if k > 2 else "")] if i["audio"] else []), *(ENC if i["w"] else snd), out)
        elif act == "small":
            rate = float(o.get("mb", 25)) * 8000 * .97 / i["dur"] - (128 if i["audio"] else 0)
            if rate < 120:
                raise SystemExit(f"{clock(i['dur'])} does not fit {o.get('mb', 25)} MB watchably: shorter, or more MB")
            h = 1080 if rate > 2600 else 720 if rate > 1100 else 480
            with tempfile.TemporaryDirectory() as t:
                two = ["-vf", f"scale=-2:'min({h},ih)'", "-c:v", "libx264", "-b:v", f"{rate:.0f}k", "-preset", "slow", "-pix_fmt", "yuv420p", "-passlogfile", str(Path(t) / "p")]
                run("-i", src, *two, "-pass", "1", "-an", "-f", "null", "-")
                run("-i", src, *two, "-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out)
    j = info(out)
    print(f"written: {out}: {clock(j['dur'])}, " + (f"{j['w']}x{j['h']}, " if j["w"] else "") + f"{j['size'] / 1e6:.1f} MB")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
