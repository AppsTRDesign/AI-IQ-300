"""Stabilization round 2026-12-06, section 6 (ledger, working memory, the brain panel): the chat ledger is written as
the task goes (a crash keeps the running task's record), atomically, with a schema version and a backup copy; the
user's notes are kept apart from the engine's evidence, which no API edits; every endpoint checks the chat; writers
never lose each other's changes."""
import json
import threading

import pytest
from fastapi.testclient import TestClient

from app import db, sessions
from app.agents import ledger
from app.main import app


@pytest.fixture
def sid(tmp_path):
    c = TestClient(app)
    s = c.post("/api/sessions", json={"title": "ledger test"}).json()
    yield s["id"]
    c.delete(f"/api/sessions/{s['id']}")


def _file(sid):
    return sessions.path(sid) / ledger.LEDGER


def test_record_writes_a_schema_version_and_keeps_a_backup(sid, tmp_path):
    (tmp_path / "a.py").write_text("x", encoding="utf-8")
    ledger.record(sid, tmp_path, request="one", answer="ok", status="done", steps=[], files=["a.py"], commands=[],
                  todos=[])
    ledger.record(sid, tmp_path, request="two", answer="ok", status="done", steps=[], files=[], commands=[], todos=[])
    led = json.loads(_file(sid).read_text(encoding="utf-8"))
    assert led["schema"] == ledger.SCHEMA and led["tasks"] == 2
    assert json.loads(_file(sid).with_name("ledger.json.bak").read_text(encoding="utf-8"))["tasks"] == 1


def test_a_damaged_ledger_falls_back_to_the_backup(sid, tmp_path):
    for n in ("one", "two"):
        ledger.record(sid, tmp_path, request=n, answer="ok", status="done", steps=[], files=[], commands=[], todos=[])
    _file(sid).write_text('{"tasks": 2, "files": {', encoding="utf-8")  # a write cut mid-way
    assert ledger.load(sid)["tasks"] == 1


def test_an_old_ledger_without_schema_is_migrated(sid):
    _file(sid).write_text(json.dumps({"tasks": 3, "files": {}}), encoding="utf-8")
    led = ledger.load(sid)
    assert led["schema"] == ledger.SCHEMA and led["notes"] == [] and led["tasks"] == 3


def test_a_task_that_never_finished_leaves_its_record(sid, tmp_path):
    ledger.checkpoint(sid, request="build the shop", files=["shop.php"], commands=["php -l shop.php"],
                      checks=[{"command": "pytest", "state": "FAILED"}], todos=[{"content": "tests", "status": "pending"}])
    view = ledger.view(sid)  # the next task, after the app was killed mid-task
    assert "Interrupted task" in view and "shop.php" in view and "FAILED" in view
    ledger.record(sid, tmp_path, request="build the shop", answer="done", status="done", steps=[], files=[],
                  commands=[], todos=[])
    led = ledger.load(sid)
    assert "current" not in led and "Interrupted task" not in ledger.view(sid)
    assert led["checks"] == [{"command": "pytest", "state": "FAILED"}]  # the engine's last check states are kept


def test_concurrent_writers_lose_nothing(sid, tmp_path):
    def notes(i):
        for k in range(10):
            ledger.add_note(sid, f"note {i}-{k}")

    def tasks():
        for k in range(10):
            ledger.checkpoint(sid, request=f"t{k}", files=[], commands=[f"c{k}"], checks=[], todos=[])
    threads = [threading.Thread(target=notes, args=(i,)) for i in range(3)] + [threading.Thread(target=tasks)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    led = ledger.load(sid)
    assert len(led["notes"]) == 30 and led["current"]["commands"] == ["c9"]


def test_api_notes_are_editable_evidence_is_not(sid, tmp_path):
    c = TestClient(app)
    ledger.record(sid, tmp_path, request="r", answer="a", status="done",
                  steps=[{"status": "error", "data": {"tool": "run", "output": "Error: boom"}}], files=[], commands=["x"],
                  todos=[])
    note = c.post(f"/api/sessions/{sid}/ledger/notes", json={"text": "use PHP 8"}).json()
    assert c.put(f"/api/sessions/{sid}/ledger/notes/{note['id']}", json={"text": "use PHP 8.3"}).status_code == 200
    got = c.get(f"/api/sessions/{sid}/ledger").json()
    assert got["ledger"]["notes"][0]["text"] == "use PHP 8.3" and "use PHP 8.3" in got["view"]
    assert got["ledger"]["failures"][0]["tool"] == "run"
    assert c.post(f"/api/sessions/{sid}/ledger/notes", json={"text": "  "}).status_code == 400
    assert c.put(f"/api/sessions/{sid}/ledger/notes/nope", json={"text": "x"}).status_code == 404
    assert c.put(f"/api/sessions/{sid}/ledger", json={"failures": []}).status_code == 405  # no evidence edit route
    assert c.delete(f"/api/sessions/{sid}/ledger/notes/{note['id']}").status_code == 200
    assert c.delete(f"/api/sessions/{sid}/ledger").status_code == 200 and ledger.load(sid) == {}


def test_api_checks_the_chat(sid):
    c = TestClient(app)
    for path in ("/api/sessions/abcdef999/ledger", "/api/sessions/abcdef999/workmem"):
        assert c.get(path).status_code == 404
    assert c.post("/api/sessions/abcdef999/ledger/notes", json={"text": "x"}).status_code == 404
    # A chat row with a bad id (never made by the app) still never reaches the file system.
    from fastapi import HTTPException
    from app.main import _ledger_sid
    db.execute("INSERT INTO sessions (id, title) VALUES (?, ?)", ("../evil", "x"))
    try:
        with pytest.raises(HTTPException) as e:
            _ledger_sid("../evil")
        assert e.value.status_code == 400
    finally:
        db.execute("DELETE FROM sessions WHERE id=?", ("../evil",))


def test_api_workmem_is_the_block_the_model_gets(sid, tmp_path):
    from app import workspace
    root = workspace.session_root(db.query("SELECT * FROM sessions WHERE id=?", (sid,))[0])
    root.mkdir(parents=True, exist_ok=True)
    (root / "index.php").write_text("<?php\nfunction home() {\n  return 1;\n}\n", encoding="utf-8")
    ledger.record(sid, root, request="r", answer="a", status="done", steps=[], files=["index.php"], commands=[],
                  todos=[])
    got = TestClient(app).get(f"/api/sessions/{sid}/workmem").json()
    assert got["running"] is False and "index.php" in got["text"] and "home" in got["text"]
