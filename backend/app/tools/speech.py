"""Speech <-> text for the agent.

speech_to_text: any audio or video file -> a transcript with timestamps and an .srt subtitle file (faster-whisper on
the CPU, offline; the model downloads once). text_to_speech: text -> a finished recording from the voice catalog
(local Piper / Kokoro / Chatterbox voices, then Microsoft's online voices), with the studio finish, timings and dialogs
(backend/app/voice)."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path

_MODELS: dict = {}
SIZES = ("tiny", "base", "small", "medium")


def _stamp(t: float, comma: bool = True) -> str:
    h, rest = divmod(t, 3600)
    m, s = divmod(rest, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", "," if comma else ".")


def _transcribe(path: Path, size: str, lang: str | None, minutes: float) -> tuple[list[tuple[float, float, str]], str]:
    from ..config import hf_env
    hf_env()  # the model downloads from Hugging Face on first use: quiet, signed in when a key is saved
    from faster_whisper import WhisperModel
    size = size if size in SIZES else "base"
    model = _MODELS.get(size) or WhisperModel(size, device="cpu", compute_type="int8")
    _MODELS[size] = model
    # The audio is decoded with ffmpeg (16 kHz mono), not by faster-whisper's own PyAV reader: PyAV 19 dropped the
    # argument it passes ("open() got an unexpected keyword argument 'metadata_errors'"), so every transcript failed.
    from ..voice.engines import decode
    audio, _ = decode(path.read_bytes(), 16000)
    segments, info = model.transcribe(audio, language=lang or None, vad_filter=True, beam_size=1)
    out = []
    for s in segments:
        if minutes and s.start > minutes * 60:
            break
        out.append((s.start, s.end, s.text.strip()))
    return out, info.language


async def speech_to_text(path: Path, out_dir: Path, lang: str | None = None, size: str = "base",
                         minutes: float = 0) -> dict:
    """{language, text, srt, txt, segments}: writes <name>.srt and <name>.txt next to the working folder."""
    segs, found = await asyncio.to_thread(_transcribe, path, size, lang, minutes)
    srt = out_dir / f"{path.stem}.srt"
    txt = out_dir / f"{path.stem}.txt"
    srt.write_text("\n".join(f"{i + 1}\n{_stamp(a)} --> {_stamp(b)}\n{t}\n" for i, (a, b, t) in enumerate(segs)),
                   encoding="utf-8")
    txt.write_text("\n".join(t for _, _, t in segs) + "\n", encoding="utf-8")
    return {"language": found, "text": table(segs), "srt": srt, "txt": txt, "segments": len(segs),
            "duration": segs[-1][1] if segs else 0}


def _mmss(t: float) -> str:
    m, s = divmod(int(t), 60)
    return f"{m // 60}:{m % 60:02d}:{s:02d}" if m >= 60 else f"{m:02d}:{s:02d}"


def table(segs: list[tuple[float, float, str]]) -> str:
    """The transcript as a Markdown table (start-end | text): shown to the user as it is, readable at a glance."""
    if not segs:
        return ""
    rows = [f"| {_mmss(a)}–{_mmss(b)} | {t.replace('|', '/')} |" for a, b, t in segs]
    return "| Time | Text |\n|---|---|\n" + "\n".join(rows)


_OWN_LANG = re.compile(r"(?:^|:)([a-z]{2,3})[-_][A-Z]")


def reading_lang(asked: str, voice: str = "", fallback: str = "") -> str:
    """The language a text is read in: the one asked for, else the chosen voice's own (a German voice without a
    language was backed up by Turkish ones), else `fallback`. A multilingual voice has none of its own."""
    from ..tts import lang_code
    from ..voice.packs import PACKS
    if str(asked or "").strip():
        return lang_code(str(asked))
    engine = voice.split(":", 1)[0] if ":" in voice else ""
    if engine == "kokoro" or engine in PACKS:
        from ..voice.render import lang_of
        return lang_of(voice)
    if engine == "chatterbox":  # chatterbox:ref-Name@tr
        return lang_code(voice.rsplit("@", 1)[1] if "@" in voice else fallback)
    m = _OWN_LANG.search(voice)
    return lang_code(m.group(1) if m else fallback)


async def voice_name(vid: str) -> str:
    """The name people know a voice by (an ElevenLabs id says nothing to them)."""
    from .. import tts
    from ..voice import catalog, cloud
    try:
        for v in await catalog.local_voices() + await cloud.voices() + await tts.voices():
            if v["id"] == vid:
                return v["name"]
    except Exception:  # noqa: BLE001 - offline: the id is shown
        pass
    return vid


async def voice_examples(lang: str) -> str:
    """Voices this user really has for a language (and an English one), as id examples for a model."""
    from ..voice import render
    out: list[str] = []
    for code in dict.fromkeys((lang, "en")):
        found = await render.candidates(code)
        for g in ("female", "male"):
            if v := next((v for v in found if v["gender"] == g), None):
                out.append(f'"{v["id"]}" ({code}, {g})')
    return " | ".join(out)


def swap_note(swaps: list[dict]) -> str:
    """The voices that were asked for and did not read, in words for the model. '' when there are none."""
    why = {"off": "its service is switched off in Settings > Voices", "failed": "it failed"}
    return "; ".join(f"the voice {s['from']} was not used ({why[s['why']]}), {s['to']} read instead"
                     for s in swaps) + ". Tell the user." if swaps else ""


async def text_to_speech(text: str, target: Path, lang: str = "tr", voice: str = "", gender: str = "",
                         rate: float | None = None, **tone) -> dict:
    """Any length, any voice of the catalog, the studio finish; tone: pitch, emotion, pause, preset, room,
    speakers ({name: voice id | female | male} for 'Name: line' dialogs), srt (write subtitles next to it).
    The result's "swaps" names every chosen voice another one stood in for: [{from, to, why: off | failed}]."""
    from ..voice import render
    voice = (voice or "").strip().removeprefix("edge:")
    gender = (gender or "").lower()
    lang = reading_lang(lang, voice)
    speakers = tone.pop("speakers", None)
    speakers = speakers if isinstance(speakers, dict) else {}
    if voice and not speakers:  # one voice was chosen: it reads every line of a dialog too, not a voice per name
        speakers = {name: voice for name, _ in render.parse_dialog(text, {}) or []}
    res = await render.render(text, target, voice=voice, lang=lang, gender=gender, rate=rate, speakers=speakers,
                              **{k: v for k, v in tone.items() if v is not None})
    heard = {s["speaker"] for s in res["segments"]}
    dialog = heard - {None}
    cfg = render.settings()
    asked = [str(v).strip().removeprefix("edge:") for n, v in speakers.items() if n in dialog] if dialog else \
        [voice or ("" if gender else (cfg["defaults"] or {}).get(res["lang"]) or "")]  # none chosen: the user's default
    used = res["voices"]
    res["swaps"] = [{"from": v, "to": next((u for u in used if u != v), res["voice"]),
                     "why": "failed" if render.usable(v, cfg) else "off"}
                    for v in dict.fromkeys(asked) if v and v not in ("female", "male")
                    and (v not in used or (not dialog and len(used) > 1))]
    res["dialog"] = bool(dialog)
    return res
