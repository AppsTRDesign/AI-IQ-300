"""One emotion system for every voice: a mood (happy, sad, whisper ...) plus the intensity (the emotion slider 0..1)
and inline cues in the text ([laughs], [whispers], [sad] ...). Every engine acts them out as well as it can:

- tags       ElevenLabs v3 / v4: audio tags read by the model (inline cues kept, the mood's tag leads)
- direction  Gemini TTS, OpenAI gpt-4o-mini-tts: a spoken direction ("speak sadly, softly ...") from mood + cues
- style      Azure Speech: SSML express-as style (voices that have it) + a pitch/rate nudge
- moods      local voice packs with their own styles (Seda, Ahenk, Fish, Pocket ...): the mood mapped to the pack's
- intensity  Chatterbox: the exaggeration follows the intensity (stronger for loud moods)
- prosody    everything else (Piper, Kokoro, Edge, other packs): the finished sentence is shaped (voicefx.MOOD: pitch, pace, tone,
             trembling, whispering); [sighs], [gasps] and [pause] become real sounds and silence; Google: pitch and rate

Inline cues are removed for every engine that cannot act them out, so a bracket is never read aloud. Used by the
spoken replies, text_to_speech, the video studio voice-over, the clone studio and the previews alike (render.py)."""
from __future__ import annotations

import re

from .cloud import MOODS, TAG, strip_tags  # noqa: F401 - re-exported for the callers

# the words local packs use for each mood, best first (a pack's own list decides which one exists)
SYN = {"neutral": ["neutral", "normal"],
       "happy": ["happy", "mutlu", "(happy)", "cheerful"],
       "excited": ["excited", "(excited)", "happy", "mutlu", "(happy)"],
       "calm": ["calm", "sakin", "(calm)"],
       "sad": ["sad", "üzgün", "(sad)"],
       "angry": ["angry", "kızgın", "(angry)"],
       "surprised": ["surprised", "şaşkın", "excited", "(excited)"],
       "whisper": ["whisper", "whisper/neutral", "(whispering)"],
       "curious": ["happy", "mutlu", "(happy)"],
       "mysterious": ["whisper/calm", "whisper", "(whispering)", "calm", "sakin"],
       "sarcastic": ["neutral"],
       "fearful": ["fearful", "whisper/fearful", "sad", "üzgün", "(sad)"],
       "tender": ["calm", "sakin", "(calm)"],
       "serious": ["neutral", "calm", "sakin"]}
LOUD = {"excited", "angry", "surprised", "happy", "fearful"}


def clean(mood: str | None) -> str:
    m = str(mood or "").strip().lower()
    return m if m in MOODS and m != "neutral" else ""


def pack_mood(moods: list[str], mood: str) -> str:
    """The pack's own word for the mood ('' when it has none)."""
    have = {m.lower(): m for m in moods or []}
    for w in SYN.get(mood, []):
        if w in have:
            return have[w]
    return ""


def first_cue(text: str) -> str:
    """A leading inline cue that names a mood ([sad] Ah ...) is that sentence's mood on engines without tags."""
    m = TAG.match(text.strip())
    if not m:
        return ""
    c = m.group(1).strip().lower()
    return {"whispers": "whisper", "laughs": "happy", "chuckles": "happy", "sighs": "sad", "gasps": "surprised",
            "crying": "sad", "shouting": "angry"}.get(c, c if c in MOODS else "")


INLINE = {"nefes": {"laughs": "[gül]", "chuckles": "[gül]", "sighs": "[iç çek]", "exhales": "[iç çek]", "whispers": "[fısılda]", "whisper": "[fısılda]"},
          "fish": None}  # packs that act tags themselves; None: any words in brackets
SOUNDS = {"sighs": "sigh", "exhales": "sigh", "gasps": "gasp", "inhales": "gasp"}
SILENCE = {"pause": .6, "short pause": .35, "long pause": 1.2}


def inline(engine: str, text: str) -> str:
    known = INLINE[engine]
    return text if known is None else re.sub(r"\s{2,}", " ", TAG.sub(lambda m: (known.get(m.group(1).strip().lower(), "") + " "), text)).strip()


def _pipe(x, sr: int, af: str):
    """Samples through an ffmpeg filter; as they were when it fails (a plain reading is better than none)."""
    import subprocess
    import sys

    import numpy as np

    from .engines import ffmpeg
    p = subprocess.run([ffmpeg(), "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0", "-af", af, "-ar", str(sr), "-ac", "1", "-f", "f32le", "pipe:1"],
                       input=np.ascontiguousarray(x, dtype=np.float32).tobytes(), capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
    y = np.frombuffer(p.stdout, np.float32)
    return y if p.returncode == 0 and len(y) else x


def act(x, sr: int, feel: str, emo: float, cues: list[str] = ()):
    """A sentence read plainly, given its mood by hand; its breaths and pauses in front of it."""
    import numpy as np

    from . import voicefx
    if feel in voicefx.MOOD:
        x = _pipe(x, sr, voicefx.mood(feel, .3 + .7 * emo, sr))
    front = []
    for c in cues:
        if c in SILENCE:
            front.append(np.zeros(int(sr * SILENCE[c]), dtype=np.float32))
        elif c in SOUNDS:
            from ..tools import sfx
            s = sfx.make(SOUNDS[c])
            loud = float(np.sqrt((np.asarray(x) ** 2).mean())) or .05
            s = np.interp(np.arange(int(len(s) * sr / sfx.SR)) * sfx.SR / sr, np.arange(len(s)), s) * loud / (float(np.sqrt((s ** 2).mean())) + 1e-9) * .5
            front += [s.astype(np.float32), np.zeros(int(sr * .12), dtype=np.float32)]
    return np.concatenate([*front, x]) if front else x


def effect(x, sr: int, name: str, amount: float = .6):
    """A character over a finished reading: telephone, robot, monster, cave ... (voicefx.FX)."""
    from . import voicefx
    if name not in voicefx.FX:
        from .engines import VoiceError
        raise VoiceError(f"no voice effect {name!r}: {', '.join(voicefx.FX)}")
    return _pipe(x, sr, voicefx.chain(name, amount, sr))


def local_opts(engine: str, text: str, opts: dict) -> tuple[str, dict]:
    """(text without cues, opts with the pack mood / intensity / rate nudge) for a non-cloud engine."""
    feel = first_cue(text) or clean(opts.get("feel"))
    if engine in INLINE:
        if feel == "whisper" and INLINE[engine] and not first_cue(text):
            text = "[whispers] " + text
        from . import packs
        word = pack_mood((packs.info(engine) or {}).get("moods") or [], feel) if feel else ""
        return inline(engine, text), {**opts, "mood": word} if word else opts
    cues = [c for m in TAG.findall(text) if (c := m.strip().lower()) in SOUNDS or c in SILENCE]
    text = strip_tags(text)
    if cues:
        opts = {**opts, "_act": ("", 0.0, cues)}
    if not feel:
        return text, opts
    emo = max(0.0, min(1.0, float(opts.get("emotion", 0.5))))
    out = dict(opts)
    from . import packs
    if engine in packs.PACKS:
        word = pack_mood((packs.info(engine) or {}).get("moods") or [], feel)
        if word:
            out["mood"] = word
            return text, out
    if engine == "chatterbox":
        out["emotion"] = min(1.0, emo + (0.25 if feel in LOUD else -0.15 if feel in ("calm", "tender", "whisper") else 0))
        out["_act"] = (feel, emo if feel == "whisper" else emo * .4, cues)
        return text, out
    out["_act"] = (feel, emo, cues)
    return text, out


def support(vid: str) -> dict:
    """How a voice acts emotion: {kind, moods (the ones it really has), cues (inline [tags] acted out)}."""
    from . import cloud, engines, packs
    engine = engines.engine_of(vid)
    if engine in cloud.CLOUD:
        model = cloud.model_of(engine)
        if cloud.tags_supported(engine, model):
            return {"kind": "tags", "moods": MOODS, "cues": True, "model": model}
        if engine in ("gemini", "openai") and cloud.EXPRESSIVE.search(model):
            return {"kind": "direction", "moods": MOODS, "cues": True, "model": model}
        if engine == "azure":
            return {"kind": "style", "moods": MOODS, "cues": False}
        return {"kind": "prosody", "moods": MOODS, "cues": False, "model": model}
    if engine in packs.PACKS:
        if engine in INLINE:
            return {"kind": "tags", "moods": MOODS, "cues": True}
        have = (packs.info(engine) or {}).get("moods") or []
        ms = [m for m in MOODS if m == "neutral" or pack_mood(have, m)]
        if len(ms) > 1:
            return {"kind": "moods", "moods": ms, "cues": False, "pack_moods": have}
    if engine == "chatterbox":
        return {"kind": "intensity", "moods": MOODS, "cues": False}
    return {"kind": "prosody", "moods": MOODS, "cues": False}


def table() -> list[dict]:
    """Every engine the user has and how it acts emotion (the guide and the studio badges)."""
    from . import cloud, packs, render
    rows = []
    for e in render.engine_order():
        if e in cloud.CLOUD:
            vid = f"{e}:x"
        elif e in packs.PACKS:
            vid = f"{e}:default"
        else:
            vid = f"{e}:x"
        s = support(vid)
        rows.append({"engine": e, **{k: v for k, v in s.items() if k != "pack_moods"}})
    return rows


HOW = {"tags": "acts [tags] before a sentence itself ([laughs], [whispers], [sad], [excited] ...)", "direction": "is directed by the mood and the [cues]",
       "style": "has its own speaking styles for the moods", "moods": "has its own moods", "intensity": "follows the intensity (emotion 0-1); the rest is shaped afterwards",
       "prosody": "reads plainly; mood and [cues] are shaped afterwards (pitch, pace, tone, breaths), laughing is not possible"}


def lines() -> str:
    """The user's voices by what they can act, for the skill `sound` ({VOICES} in its text)."""
    from . import cloud, packs, render
    kinds: dict[str, list[str]] = {}
    for r in table():
        e = r["engine"]
        name = (packs.PACKS.get(e) or {}).get("name") or (cloud.CLOUD.get(e) or {}).get("name") or e
        kinds.setdefault(r["kind"], []).append(name + (f" ({r['model']})" if r.get("model") else ""))
    rows = [f"- **{k}** ({', '.join(v)}): {HOW[k]}" for k, v in kinds.items()]
    main = (render.settings().get("defaults") or {})
    return "\n".join(rows) + (("\nDefault voices: " + ", ".join(f"{k} = {v}" for k, v in list(main.items())[:8] if v)) if any(main.values()) else "")


def note(vid: str) -> str:
    """One line for the model: how the voice that read acts emotion."""
    s = support(vid)
    return f"This voice {HOW[s['kind']]}" + (f": {', '.join(m for m in s['moods'] if m != 'neutral')}" if s["kind"] == "moods" else "") + "."


def has_cues(text: str) -> bool:
    return bool(re.search(TAG, text or ""))
