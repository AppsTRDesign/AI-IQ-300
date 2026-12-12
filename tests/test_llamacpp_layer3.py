"""KV plan 1.4 (summary by the side model) and layer 3 (llama.cpp: Ollama's GGUF files, KV files per chat)."""
import asyncio
import json
import os
import time

import pytest

from app.llm import llamacpp


def _manifest(root, name, tag, digest, host=("registry.ollama.ai", "library")):
    d = root / "manifests" / host[0] / host[1] / name
    d.mkdir(parents=True, exist_ok=True)
    (d / tag).write_text(json.dumps({"layers": [
        {"mediaType": "application/vnd.ollama.image.model", "digest": digest},
        {"mediaType": "application/vnd.ollama.image.template", "digest": "sha256:t"}]}), encoding="utf-8")


def test_ollama_models_reads_manifests(tmp_path, monkeypatch):
    (tmp_path / "blobs").mkdir()
    (tmp_path / "blobs" / "sha256-abc").write_bytes(b"x" * 10)
    _manifest(tmp_path, "cyber-coder", "latest", "sha256:abc")
    _manifest(tmp_path, "gone", "latest", "sha256:missing")  # blob not there: skipped
    _manifest(tmp_path, "mymodel", "q4", "sha256:abc", host=("hf.co", "someone"))
    monkeypatch.setattr(llamacpp, "config", lambda: {**llamacpp.DEFAULTS, "ollama_models": str(tmp_path)})
    monkeypatch.setattr(llamacpp, "_from_api", lambda: None)  # Ollama not running: its manifests are read
    found = llamacpp.ollama_models()
    assert set(found) == {"cyber-coder:latest", "someone/mymodel:q4"}
    assert found["cyber-coder:latest"]["gguf"].name == "sha256-abc"
    assert found["cyber-coder:latest"]["size"] == 10


def test_from_api_takes_largest_from_file(tmp_path, monkeypatch):
    big, proj = tmp_path / "sha256-big", tmp_path / "sha256-proj"
    big.write_bytes(b"x" * 100)
    proj.write_bytes(b"x" * 5)

    class R:
        def __init__(self, d): self.d = d
        def json(self): return self.d

    class FakeClient:
        def __init__(self, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def get(self, url): return R({"models": [{"name": "m:latest"}]})
        def post(self, url, json): return R({"modelfile": f"# x\nFROM {big}\nFROM {proj}\nTEMPLATE x\n"})

    monkeypatch.setattr(llamacpp.httpx, "Client", FakeClient)
    out = llamacpp._from_api()
    assert out == {"m:latest": {"gguf": big, "size": 100}}


def test_cache_name_depends_on_model_window_and_kv_type(monkeypatch):
    monkeypatch.setattr(llamacpp, "config", lambda: {**llamacpp.DEFAULTS})
    a = llamacpp.cache_name("abc123", "m:latest", 16384)
    assert a.startswith("abc123-") and a.endswith(".bin")
    assert a != llamacpp.cache_name("abc123", "m:latest", 8192)
    assert a != llamacpp.cache_name("abc123", "other:latest", 16384)
    monkeypatch.setattr(llamacpp, "config", lambda: {**llamacpp.DEFAULTS, "kv_type": "f16"})
    assert a != llamacpp.cache_name("abc123", "m:latest", 16384)


def test_trim_and_forget(tmp_path, monkeypatch):
    monkeypatch.setattr(llamacpp, "config", lambda: {**llamacpp.DEFAULTS, "kv_dir": str(tmp_path),
                                                     "kv_cap_gb": 2.5e-8})  # ~26 bytes
    for i, n in enumerate(["old-1.bin", "mid-1.bin", "new-1.bin"]):
        f = tmp_path / n
        f.write_bytes(b"x" * 10)
        os.utime(f, (time.time() - 100 + i, time.time() - 100 + i))
    llamacpp._trim()
    assert sorted(p.name for p in tmp_path.glob("*.bin")) == ["mid-1.bin", "new-1.bin"]  # oldest went
    llamacpp.forget_chat("mid")
    assert [p.name for p in tmp_path.glob("*.bin")] == ["new-1.bin"]


def test_switch_saves_old_chat_and_restores_new(tmp_path, monkeypatch):
    monkeypatch.setattr(llamacpp, "config", lambda: {**llamacpp.DEFAULTS, "kv_dir": str(tmp_path)})
    calls = []

    async def fake_slot(action, name):
        calls.append((action, name))
        if action == "save":
            (tmp_path / name).write_bytes(b"kv")
        return {"n_restored": 123} if action == "restore" else {"n_saved": 1}

    monkeypatch.setattr(llamacpp, "_slot", fake_slot)
    monkeypatch.setattr(llamacpp, "running", lambda: True)
    llamacpp.S.model, llamacpp.S.ctx, llamacpp.S.chat = "m:latest", 16384, None

    async def go():
        assert (await llamacpp._switch_to("aaa"))["kv"] == "new"
        assert (await llamacpp._switch_to("aaa"))["kv"] == "kept"
        assert (await llamacpp._switch_to("bbb"))["kv"] == "new"  # aaa saved on the way
        return await llamacpp._switch_to("aaa")  # bbb saved, aaa read back

    out = asyncio.run(go())
    assert out["kv"] == "restored" and out["tokens"] == 123
    assert [c[0] for c in calls] == ["save", "save", "restore"]
    assert calls[0][1].startswith("aaa-") and calls[1][1].startswith("bbb-") and calls[2][1].startswith("aaa-")
    llamacpp.S.chat = None


def test_summary_model_local_uses_side_model(monkeypatch):
    from app.agents import history
    monkeypatch.setattr(history.router, "side_model", lambda: "nvidia:big")
    monkeypatch.setattr(history, "load_settings", lambda: {"context": {}})
    assert history.summary_model("ollama:x", True) == "nvidia:big"
    assert history.summary_model("nvidia:y", False) == "nvidia:y"  # cloud chats: their own model, as before
    monkeypatch.setattr(history, "load_settings", lambda: {"context": {"local_summary": "local"}})
    assert history.summary_model("ollama:x", True) == "ollama:x"
    monkeypatch.setattr(history, "load_settings", lambda: {"context": {}})
    monkeypatch.setattr(history.router, "side_model", lambda: None)
    assert history.summary_model("ollama:x", True) == "ollama:x"  # no cloud model set up


def test_announced_read_without_tool_is_caught():
    from app.agents.checks import is_announcement, is_promise
    for t in ("`notes.txt` dosyasını okuyorum.", "Dosyayı inceliyorum.", "I'm reading notes.txt now."):
        assert is_announcement(t) or is_promise(t), t
    for t in ("notes.txt dosyasında 2 satır var.", "Anlıyorum, teşekkürler.", "Dosyayı okudum: ilk satır 'merhaba'.",
              "Testleri çalıştırdım, hepsi geçti.", "Aradığın dosya bulunamadı."):
        assert not (is_announcement(t) or is_promise(t)), t


def test_provider_registered_and_default_off():
    from app.config import load_settings
    from app.llm.providers import ADAPTERS, LlamaCppProvider
    assert ADAPTERS["llamacpp"] is LlamaCppProvider
    cfg = load_settings()["providers"]["llamacpp"]
    assert cfg["local"] is True and cfg["enabled"] is False
