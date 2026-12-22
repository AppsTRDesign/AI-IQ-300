"""Web Factory and App Factory (eight stages, quick links) and the install.bat setup profiles."""
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.agents import factory
from app.main import app

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_factory_stages_in_the_active_language():
    items = factory.todos(lambda k, fb: {"ai_factory_qa": "QA ajanı: testler"}.get(k, fb))
    assert [i["stage"] for i in items] == factory.STAGES["web"]
    assert items[0]["status"] == "in_progress" and all(i["status"] == "pending" for i in items[1:])
    assert items[5]["content"] == "QA ajanı: testler" and items[7]["content"].startswith("Release agent")
    for word in ("wsl_env action=site", "docs/SECURITY.md", "dist/", "advance=true"):
        assert word in factory.note("web", False)
    phone = factory.todos(lambda k, fb: fb, "app")
    assert [i["stage"] for i in phone] == factory.STAGES["app"] and "wsl_env" not in factory.note("app", False)


def test_factory_info_finds_package_and_sql(tmp_path):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "emlak-1.0.0.zip").write_bytes(b"PK")
    (tmp_path / "database").mkdir()
    (tmp_path / "database" / "schema.sql").write_text("CREATE TABLE x(id int);", encoding="utf-8")
    info = factory.info("nosession", tmp_path)
    assert info["package"].endswith("emlak-1.0.0.zip") and info["sql"].endswith("schema.sql")


def test_chat_passes_factory_mode(monkeypatch):
    from app.agents import orchestrator
    seen = {}

    class R:
        id = "r1"

    monkeypatch.setattr(orchestrator, "start_run", lambda session, text, opts: (seen.update(opts), R())[1])
    c = TestClient(app)
    sid = c.post("/api/sessions", json={}).json()["id"]
    assert c.post(f"/api/sessions/{sid}/chat", json={"text": "emlak sitesi", "model": "mock:m", "factory_mode": True}).status_code == 200
    assert seen["factory_mode"] is True
    assert c.get(f"/api/sessions/{sid}/factory").json()["package"] == ""


def test_install_profiles(monkeypatch):
    import installer as inst
    monkeypatch.setenv("AIIQ_PROFILE", "chat")
    assert inst.ask_profile() == "chat"
    monkeypatch.setenv("AIIQ_PROFILE", "3")
    assert inst.ask_profile() == "creator"
    p = inst.PROFILES
    assert "wsl" not in p["chat"]["steps"] and "voices" not in p["chat"]["steps"]
    assert {"mobile", "wsl"} <= p["developer"]["steps"] and "tts" not in p["developer"]["steps"]
    assert {"voices", "tts"} <= p["creator"]["steps"] and "ffmpeg" in p["creator"]["tools"]
    assert p["ultimate"]["steps"] >= p["developer"]["steps"] | p["creator"]["steps"]
    for name in inst.PROFILE_ORDER:  # every profile has its TR and EN line
        assert all(inst.T[f"prof_{name}"])
    monkeypatch.delenv("AIIQ_PROFILE")
    monkeypatch.setattr(inst, "PROFILE_FILE", Path(os.environ["AIIQ_DATA"]) / "install_profile.json")
    inst.save_profile("developer")
    assert inst.last_profile() == "developer"
