"""Section 10 of docs/DENETIM_2026-12-09 (U1-U5): ready local providers in Settings > Providers > Add, and the model
performance record (read speed per 1K prompt tokens, output speed in tk/s, half-done tasks on their own)."""
import asyncio

from fastapi.testclient import TestClient

from app import config
from app.agents import learning, streaming
from app.agents.runstate import Run
from app.llm import modelstats, router
from app.main import app

client = TestClient(app)


# ---------- U1 / U2: ready local providers ----------
def test_presets_are_the_shipped_local_providers():
    r = client.get("/api/providers/presets")
    assert r.status_code == 200
    by_id = {p["id"]: p for p in r.json()["presets"]}
    assert {"ollama", "lmstudio", "colibri"} <= set(by_id)
    assert all(p["local"] for p in by_id.values())  # cloud providers are not presets
    assert by_id["lmstudio"]["base_url"] == "http://127.0.0.1:1234/v1" and by_id["lmstudio"]["kind"] == "openai"
    assert by_id["ollama"]["kind"] == "ollama"
    assert by_id["colibri"]["colibri"] is True and by_id["colibri"]["concurrency"] == 1
    # the test settings already hold ollama / lmstudio (conftest): the dialog is told so
    assert by_id["ollama"]["exists"] is True


def test_second_instance_keeps_preset_flags():
    body = {"name": "LM Studio (2)", "kind": "openai", "base_url": "http://127.0.0.1:1235/v1", "local": True,
            "enabled": False}
    assert client.put("/api/providers/lmstudio-2", json=body).status_code == 200
    saved = config.load_settings()["providers"]["lmstudio-2"]
    assert saved["local"] is True and saved["base_url"].endswith(":1235/v1")
    client.delete("/api/providers/lmstudio-2")


def test_colibri_only_under_its_own_id():
    body = {"name": "Colibri", "kind": "openai", "base_url": "http://127.0.0.1:8001/v1", "local": True,
            "colibri": True, "experimental": True, "concurrency": 1}
    r = client.put("/api/providers/colibri-2", json=body)
    assert r.status_code == 400 and "colibri_single" in r.text
    assert "colibri-2" not in config.load_settings()["providers"]


# ---------- U3 / U4 / U5: the performance record ----------
def test_partial_and_speed_are_recorded():
    model = "test:stats-model"
    modelstats.reset(model)
    modelstats.record(model, "ok", 1200, 9000, tps=40.0)
    modelstats.record(model, "partial", 1000, 8000, tps=50.0)
    s = modelstats.all_stats()[model]
    assert s["tasks"] == 2 and s["ok"] == 1 and s["failed"] == 0 and s["partial"] == 1
    assert s["fail_pct"] == 0 and s["partial_pct"] == 50
    assert s["tps"] == 43.0  # moving average (0.7 old + 0.3 new)
    modelstats.reset(model)


def test_partial_is_not_a_failure_for_the_pool():
    model = "test:pool-model"
    modelstats.reset(model)
    for _ in range(4):
        modelstats.record(model, "partial", 1000, 5000)
    assert modelstats.fail_rate(model) == 0.0
    modelstats.reset(model)


def test_stats_api_has_read_speed_and_tps():
    model = "test:api-model"
    modelstats.reset(model)
    modelstats.record(model, "ok", 800, 4000, tps=25.5)
    learning._learn_speed(model, 3000.0, 6000)  # 500 ms per 1K prompt tokens
    v = client.get("/api/models/stats").json()["models"][model]
    assert v["tps"] == 25.5 and v["read_ms_per_1k"] == 500.0 and "partial_pct" in v
    modelstats.reset(model)
    learning.SPEED.pop(model, None)


def test_streamed_turn_measures_read_speed(monkeypatch):
    """U3: a normal streamed turn (output speed measured) also measures the reading speed. It sat behind an `elif` of
    the output-speed branch, so Settings > Models showed "Read / 1K" empty for every model."""
    model = "test:stream-model"
    learning.SPEED.pop(model, None)

    async def fake_stream(m, messages, opts, cancel=None, on_fallback=None):
        await asyncio.sleep(0.12)  # the provider reads the prompt
        yield {"type": "usage", "input": 4000, "output": 0, "cached": 1000}
        for _ in range(30):
            yield {"type": "text", "text": "word word word "}
            await asyncio.sleep(0.02)
        yield {"type": "usage", "input": 4000, "output": 90, "cached": 1000}

    monkeypatch.setattr(router, "stream_chat", fake_stream)
    monkeypatch.setattr(router, "is_local", lambda m: False)
    run = Run(id="speed-test", session={"id": "speed-session"})
    run.prompt_est = 4000
    asyncio.run(streaming._stream_turn(run, model, [{"role": "user", "content": "hi"}], [], {}))
    turn = run.perf["turns"][-1]
    assert turn.get("tps")  # the output speed branch ran
    assert turn.get("fresh_tokens") == 3000  # cached prompt tokens are not "read"
    per_k = learning.SPEED[model][0]
    assert per_k == round(turn["wait_ms"] / 3000 * 1000, 1)
    learning.SPEED.pop(model, None)
