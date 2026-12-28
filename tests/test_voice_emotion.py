"""The one emotion system (voice/emotion.py): moods and inline cues reach every engine its own way, a bracket is never
read aloud, subtitles never show one. Fake HTTP client; no real request."""
import asyncio

import numpy as np

from app.config import save_settings, set_secret
from app.voice import cloud, emotion, engines, render
from test_cloud_voices import FakeClient, Resp, _fake  # noqa: F401
from test_cloud_voices import _clean_keys  # noqa: F401


def _reset():
    save_settings({"voice_cloud": {"models": {s: "" for s in cloud.CLOUD}}})
    cloud._MODELS.clear()


def test_cues_and_moods_per_service(monkeypatch):
    _reset()
    for n, k in (("elevenlabs_api_key", "a"), ("openai_api_key", "b"), ("gemini_api_key", "c"), ("google_tts_api_key", "d"),
                 ("azure_speech_key", "e")):
        set_secret(n, k)
    save_settings({"voice_cloud": {"azure_region": "westeurope"}})
    import base64
    pcm = (np.ones(480, dtype="<i2") * 10).tobytes()
    _fake(monkeypatch, {"text-to-speech/": Resp(200, content=b"mp3"), "audio/speech": Resp(200, content=b"mp3"),
                        "generateContent": Resp(200, {"candidates": [{"content": {"parts": [{"inlineData": {
                            "mimeType": "audio/L16;rate=24000", "data": base64.b64encode(pcm).decode()}}]}}]}),
                        "text:synthesize": Resp(200, {"audioContent": base64.b64encode(b"mp3").decode()}),
                        "cognitiveservices/v1": Resp(200, content=b"mp3")})
    o = {"feel": "sad", "emotion": 0.9}
    # ElevenLabs v2: no tags (the cue is removed)
    asyncio.run(cloud.synth("elevenlabs", "v", "[laughs] Merhaba.", o))
    assert FakeClient.calls[-1][2]["json"]["text"] == "Merhaba."
    # v3: the cue stays, the mood's tag leads only when the text brings none
    save_settings({"voice_cloud": {"models": {"elevenlabs": "eleven_v3"}}})
    asyncio.run(cloud.synth("elevenlabs", "v", "[laughs] Merhaba.", o))
    assert FakeClient.calls[-1][2]["json"]["text"] == "[laughs] Merhaba."
    asyncio.run(cloud.synth("elevenlabs", "v", "Merhaba.", o))
    assert FakeClient.calls[-1][2]["json"]["text"] == "[sorrowful] Merhaba."
    # OpenAI gpt-4o-mini-tts: direction, the cue out of the text
    asyncio.run(cloud.synth("openai", "nova", "[whispers] Sır.", o))
    b = FakeClient.calls[-1][2]["json"]
    assert b["input"] == "Sır." and "sadly" in b["instructions"] and "whisper" in b["instructions"]
    # Gemini: the direction in front of the text
    asyncio.run(cloud.synth("gemini", "Kore", "Merhaba.", o))
    p = FakeClient.calls[-1][2]["json"]["contents"][0]["parts"][0]["text"]
    assert p.startswith("Speak sadly") and p.endswith("Merhaba.")
    # Google: pitch nudge (not on Chirp 3 HD)
    asyncio.run(cloud.synth("google", "tr-TR-Wavenet-A", "Merhaba.", o))
    assert FakeClient.calls[-1][2]["json"]["audioConfig"]["pitch"] < 0
    asyncio.run(cloud.synth("google", "tr-TR-Chirp3-HD-Kore", "Merhaba.", o))
    assert "pitch" not in FakeClient.calls[-1][2]["json"]["audioConfig"]
    # Azure: SSML style
    asyncio.run(cloud.synth("azure", "tr-TR-EmelNeural", "Merhaba & selam.", o))
    ssml = FakeClient.calls[-1][2]["content"].decode()
    assert "express-as style='sad'" in ssml and "&amp;" in ssml and "xmlns:mstts" in ssml
    _reset()


def test_local_packs_get_their_own_mood_word(monkeypatch):
    from app.voice import packs
    monkeypatch.setattr(packs, "info", lambda e: {"moods": ["mutlu", "üzgün", "sakin"]} if e == "pocket" else
                        {"moods": ["(happy)", "(whispering)"]} if e == "fish" else None)
    t, o = emotion.local_opts("pocket", "[sad] Ah, olmadı.", {"emotion": 0.5})
    assert t == "Ah, olmadı." and o["mood"] == "üzgün"  # the leading cue is the sentence's mood
    t, o = emotion.local_opts("fish", "Psst.", {"feel": "whisper", "emotion": 0.5})
    assert o["mood"] == "(whispering)"
    t, o = emotion.local_opts("chatterbox", "Yaşasın!", {"feel": "excited", "emotion": 0.5})
    assert o["emotion"] == 0.75
    t, o = emotion.local_opts("piper", "[whispers] Yavaş.", {"feel": "sad", "emotion": 1.0, "rate": 1.0})
    assert t == "Yavaş." and o["_act"][0] == "whisper" and o["rate"] == 1.0  # the mood is put on the finished voice, its pace too
    assert emotion.pack_mood(["neutral", "whisper/sad"], "whisper") == ""  # no plain whisper -> none
    assert emotion.support("pocket:default")["kind"] == "moods"
    assert emotion.support("piper:x")["kind"] == "prosody"


def test_cue_only_pieces_are_glued_and_subtitles_clean(monkeypatch, tmp_path):
    seen = []

    async def fake_synth(vid, text, opts):
        seen.append((text, opts.get("feel")))
        return (np.sin(np.arange(4800) / 5) * 0.3).astype(np.float32), 24000

    async def fake_chain(voice, lang, gender):
        return ["piper:x"]
    monkeypatch.setattr(engines, "synth", fake_synth)
    monkeypatch.setattr(render, "chain_for", fake_chain)
    monkeypatch.setattr(render.studio, "encode", lambda x, sr, target, *a: target.write_bytes(b"ID3"))
    out = asyncio.run(render.render("[laughs] Harika! [sighs] Neyse.", tmp_path / "a.mp3", voice="piper:x", mood="happy"))
    assert all(t.strip() for t, _ in seen) and all(f == "happy" for _, f in seen)
    assert all("[" not in s["text"] for s in out["segments"])
