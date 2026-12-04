"""One emotion system for every voice: a mood (happy, sad, whisper ...) plus the intensity (the emotion slider 0..1)
and inline cues in the text ([laughs], [whispers], [sad] ...). Every engine acts them out as well as it can:

- tags       ElevenLabs v3 / v4: audio tags read by the model (inline cues kept, the mood's tag leads)
- direction  Gemini TTS, OpenAI gpt-4o-mini-tts: a spoken direction ("speak sadly, softly ...") from mood + cues
- style      Azure Speech: SSML express-as style (voices that have it) + a pitch/rate nudge
- moods      local voice packs with their own styles (Seda, Ahenk, Fish, Pocket ...): the mood mapped to the pack's
- intensity  Chatterbox: the exaggeration follows the intensity (stronger for loud moods)
- prosody    everything else (Piper, Kokoro, Google, Edge, other packs): a small rate nudge only

Inline cues are removed for every engine that cannot act them out, so a bracket is never read aloud. Used by the
spoken replies, text_to_speech, the video studio voice-over, the clone studio and the previews alike (render.py)."""
from __future__ import annotations

import re

from .cloud import _NUDGE, MOODS, TAG, strip_tags  # noqa: F401 - re-exported for the callers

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


def local_opts(engine: str, text: str, opts: dict) -> tuple[str, dict]:
    """(text without cues, opts with the pack mood / intensity / rate nudge) for a non-cloud engine."""
    feel = first_cue(text) or clean(opts.get("feel"))
    text = strip_tags(text)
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
        return text, out
    r = _NUDGE.get(feel, (0.0, 1.0))[1]
    out["rate"] = float(opts.get("rate") or 1.0) * (1 + (r - 1) * emo)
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


def has_cues(text: str) -> bool:
    return bool(re.search(TAG, text or ""))
