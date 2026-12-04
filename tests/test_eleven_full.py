"""ElevenLabs full integration (library, add, Instant Voice Cloning, delete, live models, v3 settings) and the cloud
voice balance + usage ledger, with the fake HTTP client of test_cloud_voices. No real request, no real key."""
import asyncio

import numpy as np
import pytest

from app.config import set_secret
from app.voice import cloud
from test_cloud_voices import FakeClient, Resp, _fake  # noqa: F401 - the autouse key cleaner comes along
from test_cloud_voices import _clean_keys  # noqa: F401


@pytest.fixture(autouse=True)
def _fresh_usage(tmp_path, monkeypatch):
    monkeypatch.setattr(cloud, "USAGE_FILE", tmp_path / "voice_cloud_usage.json")
    cloud._MODELS.clear()
    yield
    cloud._MODELS.clear()
    from app.config import save_settings  # settings merge: an empty {} would keep the chosen model
    save_settings({"voice_cloud": {"models": {s: "" for s in cloud.CLOUD}}})


def test_library_add_clone_delete(monkeypatch):
    set_secret("elevenlabs_api_key", "el-k")
    _fake(monkeypatch, {
        "shared-voices": Resp(200, {"has_more": True, "voices": [
            {"voice_id": "v1", "public_owner_id": "o1", "name": "Deniz", "gender": "male", "language": "tr",
             "preview_url": "https://x.elevenlabs.io/a.mp3", "free_users_allowed": False, "cloned_by_count": 42},
            {"voice_id": "bad"}]}),
        "voices/add/o1/v1": Resp(200, {"voice_id": "acc1"}),
        "v1/voices/add": Resp(200, {"voice_id": "clone9"}),
        "v1/voices/clone9": Resp(200, {"status": "ok"}),
    })
    lib = asyncio.run(cloud.eleven_library(search="deniz", language="tr", sort="cloned_by_count"))
    assert lib["has_more"] and len(lib["voices"]) == 1
    v = lib["voices"][0]
    assert v["owner"] == "o1" and v["free"] is False and v["uses"] == 42 and v["preview"].startswith("https://")
    q = next(kw["params"] for m, u, kw in FakeClient.calls if "shared-voices" in u)
    assert q["search"] == "deniz" and q["language"] == "tr"
    cloud._LIST["elevenlabs"] = (0, "", [])
    assert asyncio.run(cloud.eleven_add("o1", "v1", "Deniz"))["voice"] == "elevenlabs:acc1"
    assert "elevenlabs" not in cloud._LIST  # the pickers list the new voice at once
    r = asyncio.run(cloud.eleven_clone("Benim sesim", b"RIFFwav", denoise=False))
    assert r["id"] == "clone9"
    kw = next(kw for m, u, kw in FakeClient.calls if u.endswith("/v1/voices/add"))
    assert kw["data"]["remove_background_noise"] == "false" and kw["files"]["files"][1] == b"RIFFwav"
    asyncio.run(cloud.eleven_delete("clone9"))
    assert any(m == "DELETE" and u.endswith("/v1/voices/clone9") for m, u, _ in FakeClient.calls)
    assert all("el-k" not in u for _, u, _ in FakeClient.calls)  # the key only in headers


def test_refusals_become_codes(monkeypatch):
    set_secret("elevenlabs_api_key", "el-k")
    _fake(monkeypatch, {"v1/voices/add": Resp(400, {"detail": {"status": "voice_limit_reached",
                                                               "message": "maximum amount of custom voices"}})})
    with pytest.raises(cloud.ElevenError) as e:
        asyncio.run(cloud.eleven_clone("x", b"w"))
    assert e.value.code == "voice_limit"
    _fake(monkeypatch, {"v1/voices/add": Resp(403, {"detail": {"status": "can_not_use_instant_voice_cloning",
                                                               "message": "upgrade your subscription"}})})
    with pytest.raises(cloud.ElevenError) as e:
        asyncio.run(cloud.eleven_clone("x", b"w"))
    assert e.value.code == "plan_required"
    set_secret("elevenlabs_api_key", None)
    with pytest.raises(cloud.ElevenError) as e:
        asyncio.run(cloud.eleven_library())
    assert e.value.code == "not_configured"


def test_live_models_join_the_choices(monkeypatch):
    set_secret("elevenlabs_api_key", "el-k")
    _fake(monkeypatch, {"v1/models": Resp(200, [
        {"model_id": "eleven_v3", "can_do_text_to_speech": True},
        {"model_id": "eleven_v4_preview", "can_do_text_to_speech": True},
        {"model_id": "eleven_old", "can_do_text_to_speech": True, "is_deprecated": True},
        {"model_id": "eleven_sts", "can_do_text_to_speech": False}])})
    assert asyncio.run(cloud.live_models("elevenlabs")) == ["eleven_v3", "eleven_v4_preview"]
    from app.config import save_settings
    save_settings({"voice_cloud": {"models": {"elevenlabs": "eleven_v4_preview"}}})
    assert cloud.model_of("elevenlabs") == "eleven_v4_preview"  # a discovered model can be chosen
    save_settings({"voice_cloud": {"models": {"elevenlabs": "made_up"}}})
    assert cloud.model_of("elevenlabs") == "eleven_multilingual_v2"


def test_v3_stability_and_usage_ledger(monkeypatch):
    from app.config import save_settings
    from app.voice import engines
    set_secret("elevenlabs_api_key", "el-k")
    set_secret("google_tts_api_key", "g-k")
    save_settings({"voice_cloud": {"models": {"elevenlabs": "eleven_v3"}}})
    cloud._MODELS["elevenlabs"] = (9e12, ["eleven_v3"])
    import base64
    _fake(monkeypatch, {"text-to-speech/": Resp(200, content=b"mp3"),
                        "text:synthesize": Resp(200, {"audioContent": base64.b64encode(b"mp3").decode()}),
                        "user/subscription": Resp(200, {"tier": "creator", "character_count": 1200,
                                                        "character_limit": 100000, "voice_limit": 30,
                                                        "voice_slots_used": 3, "can_use_instant_voice_cloning": True,
                                                        "next_character_count_reset_unix": 1767225600})})
    monkeypatch.setattr(engines, "decode", lambda data, sr=24000: (np.zeros(10, dtype=np.float32), sr))
    asyncio.run(cloud.synth("elevenlabs", "abc", "Merhaba dünya", {"emotion": 0.9, "rate": 1.4}))
    vs = next(kw["json"] for m, u, kw in FakeClient.calls if "text-to-speech/" in u)["voice_settings"]
    assert vs == {"stability": 0.0}  # v3: no speed/style, a discrete stability
    asyncio.run(cloud.synth("google", "tr-TR-Chirp3-HD-Achernar", "Selam", {}))
    asyncio.run(cloud.synth("google", "tr-TR-Wavenet-A", "Selam!!", {}))
    u = cloud.usage("google")
    assert u["month_chars"] == 12 and u["month_requests"] == 2 and u["tiers"] == {"chirp": 5, "wavenet": 7}
    rows = {r["id"]: r for r in asyncio.run(cloud.balance())}
    el = rows["elevenlabs"]
    assert el["exact"] and el["remaining"] == 98800 and el["tier"] == "creator" and el["voices_used"] == 3
    assert el["usage"]["month_chars"] == len("Merhaba dünya")
    g = rows["google"]
    assert not g["exact"] and {f["tier"]: f["remaining"] for f in g["free"]}["chirp"] == 1_000_000 - 5
    assert "openai" not in rows  # only keyed services


def test_balance_reports_a_key_without_user_scope(monkeypatch):
    set_secret("elevenlabs_api_key", "el-k")
    _fake(monkeypatch, {"user/subscription": Resp(401, {"detail": {"status": "missing_permissions",
                                                                   "message": "missing the permission user_read"}})})
    row = asyncio.run(cloud.balance())[0]
    assert row["error"] == "missing_permissions" and row["usage"]["month_chars"] == 0


def test_eleven_overrides_follow_model():
    from app.config import save_settings
    from app.voice import cloud
    base = {"stability": 0.5, "similarity_boost": 0.8, "style": 0.1}
    try:
        save_settings({"voice_cloud": {"eleven": {"stability": 0.8, "similarity": 0.6, "style": 0.4, "boost": True,
                                                  "lang": "tr", "format": "mp3_44100_192"}}})
        vs, extra, fmt = cloud.eleven_overrides("eleven_v3", base)
        assert vs["stability"] == 1.0 and "use_speaker_boost" not in vs and vs["similarity_boost"] == 0.8
        assert extra == {"language_code": "tr"} and fmt == "mp3_44100_192"
        vs, extra, fmt = cloud.eleven_overrides("eleven_multilingual_v2", base)
        assert vs == {"stability": 0.8, "similarity_boost": 0.6, "style": 0.4, "use_speaker_boost": True}
        assert extra == {}  # multilingual v2 takes no language_code
        save_settings({"voice_cloud": {"eleven": {"stability": None, "similarity": None, "style": None, "boost": None,
                                                  "lang": "", "format": "bogus"}}})
        vs, extra, fmt = cloud.eleven_overrides("eleven_flash_v2_5", base)
        assert vs == base and extra == {} and fmt == "mp3_44100_128"
    finally:
        save_settings({"voice_cloud": {"eleven": {k: None for k in ("stability", "similarity", "style", "boost", "lang", "format")}}})


def test_saved_voice_list_answers_first_and_refreshes(monkeypatch):
    import json as _json
    set_secret("elevenlabs_api_key", "sk_test_saved")
    fp = cloud._fp("elevenlabs")
    cloud.LIST_FILE.write_text(_json.dumps({"elevenlabs": {"fp": fp, "voices": [{"name": "old", "label": "Old"}]}}), encoding="utf-8")
    cloud._LIST.clear()
    cloud._SEEDED.discard("elevenlabs")
    fetched = []

    async def fake_fetch(sid, f):
        fetched.append(sid)
        return []
    monkeypatch.setattr(cloud, "_fetch", fake_fetch)

    async def run():
        first = await cloud._cached("elevenlabs")
        await asyncio.sleep(0)  # the background refresh runs
        return first
    try:
        assert asyncio.run(run())[0]["name"] == "old"
        assert fetched == ["elevenlabs"]
    finally:
        cloud.LIST_FILE.unlink(missing_ok=True)
        cloud._LIST.clear()
