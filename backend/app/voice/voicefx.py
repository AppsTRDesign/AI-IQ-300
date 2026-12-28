"""What happens to a voice after it was spoken: characters (telephone, robot, monster ...) and moods for engines that cannot act.

Stands alone (only the ffmpeg command's filter text), so the skill kit uses it without the app. chain(name, amount, sr) -> an -af string.
"""
from __future__ import annotations


def pitch(semitones: float, sr: int) -> str:
    """Higher or lower with the length kept."""
    f = 2 ** (semitones / 12)
    tempo, parts = 1 / f, []
    while tempo < .5 or tempo > 2:
        step = .5 if tempo < .5 else 2.0
        parts.append(f"atempo={step}")
        tempo /= step
    return ",".join([f"asetrate={int(sr * f)}", f"aresample={sr}", *parts, f"atempo={tempo:.5f}"])


# {a}: how strong (0-1), {p:N}: N semitones, {m:lo:hi}: a value between the two at that strength
FX: dict[str, tuple[str, str]] = {
    "telephone": ("a phone line", "highpass=f=320,highpass=f=320,lowpass=f=3300,lowpass=f=3300,acompressor=threshold=-24dB:ratio=6:makeup=3,asoftclip=type=tanh:threshold={m:1:.5}"),
    "radio": ("an old radio", "highpass=f=450,lowpass=f=4800,equalizer=f=1800:t=q:w=1:g=6,acompressor=threshold=-26dB:ratio=8:makeup=4,asoftclip=type=tanh:threshold={m:.9:.35}"),
    "megaphone": ("a megaphone in the open", "highpass=f=600,lowpass=f=4200,equalizer=f=2200:t=q:w=1.2:g=9,volume={m:2:5},asoftclip=type=tanh,aecho=.9:.7:110|230:{m:.12:.3}|{m:.06:.18}"),
    "walkie-talkie": ("a hand radio", "highpass=f=700,lowpass=f=2600,volume={m:3:9},asoftclip=type=hard:threshold=.6,acrusher=bits={m:9:5}:mode=log:aa=1,lowpass=f=3000"),
    "robot": ("a machine voice, one flat note", "afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=1024:overlap=.75,volume=1.6"),
    "cyborg": ("half machine", "asplit[v][x];[x]tremolo=f=52:d=.95,chorus=.6:.9:22|31:.4|.32:.25|.4:2|1.3[y];[v][y]amix=inputs=2:weights='{m:1:.2} 1':normalize=0"),
    "alien": ("a voice from elsewhere", "{p:3},vibrato=f=7:d={m:.2:.6},chorus=.6:.9:45|58|37:.4|.35|.3:.5|.7|.6:2.2|1.6|1.9,aecho=.8:.7:70:.25"),
    "monster": ("deep and big", "{p:-6},lowshelf=f=160:g=6,asoftclip=type=atan:threshold={m:1:.5},aecho=.9:.7:45|90:.3|.2"),
    "demon": ("two voices, one far below", "asplit[v][x];[x]{p:-10},volume=1.3[y];[v]{p:-4}[z];[z][y]amix=inputs=2:normalize=0,asoftclip=type=tanh,aecho=.8:.8:140|310:.3|.2"),
    "giant": ("a slow giant", "{p:-8},atempo={m:.95:.8},lowshelf=f=130:g=7,aecho=.85:.75:90|200:.28|.18"),
    "chipmunk": ("small and fast", "{p:8},atempo={m:1.05:1.25}"),
    "child": ("a younger voice", "{p:4.5},highshelf=f=5000:g=2"),
    "older": ("an older voice", "{p:-1.5},vibrato=f=5.2:d={m:.05:.22},atempo=.94,highshelf=f=5200:g=-5"),
    "whisper": ("a whisper", "afftfilt=real='hypot(re,im)*cos((random(0)*2-1)*2*3.14)':imag='hypot(re,im)*sin((random(1)*2-1)*2*3.14)':win_size=256:overlap=.8,highpass=f=350,highshelf=f=3500:g=4,volume=1.7"),
    "cave": ("a cave", "aecho=.8:.88:180|390|640:{m:.2:.5}|{m:.15:.38}|{m:.08:.25},lowpass=f=7000"),
    "hall": ("a large hall", "aecho=.85:.8:37|61|97|139|191:{m:.12:.3}|{m:.1:.26}|{m:.09:.22}|{m:.07:.18}|{m:.05:.14}"),
    "bathroom": ("a tiled room", "aecho=.9:.8:11|19|29|41:{m:.2:.42}|{m:.17:.36}|{m:.14:.3}|{m:.1:.22},highshelf=f=4000:g=2"),
    "stadium": ("a stadium announcer", "highpass=f=180,equalizer=f=1500:t=q:w=1:g=4,aecho=.85:.8:260|520|790:{m:.25:.5}|{m:.15:.33}|{m:.08:.2}"),
    "underwater": ("under water", "lowpass=f={m:900:350},lowpass=f={m:900:350},vibrato=f=2.2:d=.4,chorus=.7:.9:55:.4:.6:2,volume=2.4"),
    "next-room": ("behind a wall", "lowpass=f={m:1100:380},lowpass=f={m:1100:380},volume=1.8,aecho=.9:.6:25:.2"),
    "dream": ("a dream or a memory", "chorus=.6:.9:40|60:.35|.3:.3|.4:1.6|2,aecho=.8:.85:320|640:{m:.2:.45}|{m:.12:.3},highshelf=f=6000:g=-4"),
    "thoughts": ("a thought inside the head", "highpass=f=140,aecho=.9:.75:23|47:{m:.2:.45}|{m:.12:.3},lowpass=f=6500,volume=.9"),
    "old-record": ("a worn record", "highpass=f=260,lowpass=f=4200,vibrato=f=.9:d={m:.08:.3},acrusher=bits=10:mode=log:aa=1"),
    "video-game": ("an 8-bit voice", "acrusher=bits={m:7:3}:samples={m:6:18}:mode=lin:aa=0,lowpass=f=7000"),
    "choir": ("many of the same voice", "chorus=.5:.9:20|33|47|61:.45|.4|.38|.33:.25|.4|.3|.5:2|1.6|2.3|1.9,aecho=.85:.8:60|130:.2|.15"),
    "announcer": ("a big, close trailer voice", "{p:-2.5},lowshelf=f=140:g=5,equalizer=f=3000:t=q:w=1:g=3,acompressor=threshold=-24dB:ratio=5:attack=5:release=90:makeup=4,aecho=.9:.6:40:{m:.05:.2}"),
}

# semitones, pace, then what is done to the tone; at full strength
MOOD: dict[str, tuple[float, float, str]] = {
    "happy": (1.3, 1.05, "highshelf=f=3000:g={m:0:3}"),
    "excited": (2.2, 1.12, "highshelf=f=2800:g={m:0:4},volume={m:1:1.25}"),
    "calm": (-.7, .93, "highshelf=f=4000:g={m:0:-3}"),
    "sad": (-1.7, .86, "highshelf=f=3000:g={m:0:-6},vibrato=f=4.6:d={m:.001:.07},volume={m:1:.8}"),
    "angry": (-.9, 1.07, "equalizer=f=2600:t=q:w=1:g={m:0:6},acompressor=threshold=-24dB:ratio=5:makeup=2,asoftclip=type=tanh:threshold={m:1:.55}"),
    "surprised": (2.6, 1.05, "highshelf=f=3000:g={m:0:3}"),
    "whisper": (0, .94, "whisper"),
    "curious": (1.0, 1.0, "highshelf=f=3500:g={m:0:2}"),
    "mysterious": (-2.0, .86, "highshelf=f=3500:g={m:0:-4},aecho=.9:.7:60|130:{m:.02:.2}|{m:.01:.12}"),
    "sarcastic": (-.6, .93, "equalizer=f=1200:t=q:w=1:g={m:0:3}"),
    "fearful": (1.4, 1.1, "vibrato=f=7:d={m:.001:.13},tremolo=f=6.5:d={m:.01:.3},highshelf=f=3000:g={m:0:-2}"),
    "tender": (-.6, .92, "lowshelf=f=220:g={m:0:3},highshelf=f=4200:g={m:0:-4},volume={m:1:.85}"),
    "serious": (-1.3, .96, "lowshelf=f=170:g={m:0:3},equalizer=f=2500:t=q:w=1:g={m:0:2}"),
}


def _fill(text: str, a: float, sr: int) -> str:
    out, i = [], 0
    while (j := text.find("{", i)) >= 0:
        k = text.index("}", j)
        what, *v = text[j + 1:k].split(":")
        out += [text[i:j], pitch(float(v[0]) * (.5 + a / 2), sr) if what == "p" else f"{float(v[0]) + (float(v[1]) - float(v[0])) * a:.4g}"]
        i = k + 1
    return "".join(out) + text[i:]


def chain(name: str, amount: float = .6, sr: int = 48000) -> str:
    """The filter of a character; a mood's name gives the mood."""
    a = max(0.0, min(1.0, float(amount)))
    if name in FX:
        return _fill(FX[name][1], a, sr)
    if name.removeprefix("mood-") in MOOD:
        return mood(name.removeprefix("mood-"), a, sr)
    raise KeyError(name)


def mood(name: str, amount: float, sr: int, pace: bool = True) -> str:
    st, speed, tone = MOOD[name]
    a = max(0.0, min(1.0, float(amount)))
    if tone == "whisper":
        tone = FX["whisper"][1]
    parts = [pitch(st * a, sr)] if abs(st * a) > .05 else []
    if pace and abs(speed - 1) * a > .004:
        parts.append(f"atempo={1 + (speed - 1) * a:.4f}")
    return ",".join([*parts, _fill(tone, a, sr)])
