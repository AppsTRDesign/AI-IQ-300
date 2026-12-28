"""The backup model of Settings > Models may be a subscription program, and it may take over from one (2026-12-28)."""
import asyncio
import json
import sys
import uuid

import pytest

from app import db, external_agents
from app.agents import external_main, orchestrator, quota_resume
from app.config import load_settings, save_settings
from app.llm import router
from app.llm.providers import ProviderError

CLI = "claude-code:haiku"
CLOUD = "nvidia:meta/test-model"


@pytest.fixture
def chat(monkeypatch):
    db.init() if hasattr(db, "init") else None
    s = load_settings()
    save_settings({"external_agents": {**(s.get("external_agents") or {}), "claude": {"enabled": True}}, "cloud_fallback": True,
                   "providers": {"nvidia": {"enabled": True, "api_key": "test"}}, "agent": {"max_retries": 1}, "language": "en"})
    monkeypatch.setattr(external_agents, "find", lambda a: sys.executable)
    monkeypatch.setenv("NVIDIA_API_KEY", "test")
    monkeypatch.setattr(router, "get_secret", lambda n: "test")
    monkeypatch.setattr(router, "availability", lambda m: (True, ""))
    sid = uuid.uuid4().hex[:12]
    db.execute("INSERT INTO sessions(id,project_id,title,created,updated,title_auto) VALUES(?,?,?,0,0,0)", (sid, None, "t"))
    yield dict(db.query("SELECT * FROM sessions WHERE id=?", (sid,))[0])
    quota_resume.cancel(sid)


def _answers(sid):
    return [(r["content"], json.loads(r["meta"] or "{}")) for r in db.query("SELECT * FROM messages WHERE session_id=? AND role='assistant' ORDER BY id", (sid,))]


def test_settings_accept_a_program():
    save_settings({"external_agents": {"claude": {"enabled": False}}})
    assert router.helper_on(CLI) == ""
    assert router.supports_images(CLI)


def test_cloud_model_hands_the_chat_to_the_program(chat, monkeypatch):
    save_settings({"fallback_model": CLI, "active_model": CLOUD})
    assert router.fallback() == CLI and router.helper_on(CLI) == CLI

    async def broke(*a, **k):
        raise ProviderError("quota", "credits are used up")
        yield  # noqa
    monkeypatch.setattr("app.agents.streaming.router.stream_chat", broke)
    seen = []

    async def program(run, text, opts):
        seen.append((text, opts))
        orchestrator.RUNS.pop(run.id, None)
    monkeypatch.setattr(external_main, "execute", program)

    async def go():
        orchestrator.start_run(chat, "make a page", {"model": CLOUD, "ui_lang": "en", "permission_mode": "auto"})
        for _ in range(300):
            await asyncio.sleep(0.1)
            if seen:
                return
    asyncio.run(go())
    assert seen, _answers(chat["id"])
    assert seen[0][1]["model"] == CLI and "you are the backup model" in seen[0][0] and seen[0][1]["_handed"] == [CLOUD]
    text, meta = _answers(chat["id"])[-1]
    assert "credits are used up" in json.dumps(meta) + text and "continues the work" in json.dumps(meta) + text


def test_program_out_of_quota_hands_the_chat_to_the_cloud_model(chat, monkeypatch, tmp_path):
    save_settings({"fallback_model": CLOUD, "active_model": CLI})
    stub = tmp_path / "stub.py"
    stub.write_text("import sys, json\nsys.stdin.read()\nprint(json.dumps({'type': 'result', 'subtype': 'success', 'is_error': False, 'session_id': 's1', "
                    "'result': \"You've hit your 5-hour limit · resets 11:50pm\", 'usage': {'input_tokens': 5, 'output_tokens': 5}}))", encoding="utf-8")
    monkeypatch.setattr(external_agents, "main_argv", lambda *a, **k: [sys.executable, "-X", "utf8", str(stub)])
    asked = []

    async def cloud(model, messages, *a, **k):
        asked.append((model, json.dumps(messages, ensure_ascii=False)))
        yield {"type": "text", "text": "Done: the page is ready."}
        yield {"type": "done"}
    monkeypatch.setattr("app.agents.streaming.router.stream_chat", cloud)

    async def go():
        orchestrator.start_run(chat, "make a page", {"model": CLI, "ui_lang": "en", "permission_mode": "auto"})
        for _ in range(120):
            await asyncio.sleep(0.1)
            if asked and not orchestrator.RUNS:
                return
    asyncio.run(go())
    assert asked and asked[0][0] == CLOUD and "make a page" in asked[0][1] and "you are the backup model" in asked[0][1], (_answers(chat["id"])[0][1].get("error"), quota_resume.pending(chat["id"]), db.query("SELECT role, content FROM messages WHERE session_id=?", (chat["id"],)).__repr__()[:900], len(asked))


def test_no_circle():
    class R:
        cancel = asyncio.Event()
    from app.agents import backup
    save_settings({"fallback_model": CLOUD})
    assert backup.take_over(R(), {"_handed": [CLOUD]}, CLI, "quota", "en") == ""
