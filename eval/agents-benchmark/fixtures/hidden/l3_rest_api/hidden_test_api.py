import importlib
import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def fresh_app():
    db = HERE / "api" / "notes.db"
    for m in [k for k in sys.modules if k == "api" or k.startswith("api.")]:
        del sys.modules[m]
    mod = importlib.import_module("api.server")
    return mod.app, db


def _reset(db):
    """Start from an empty database. On Windows an agent's open connection can lock the file; then empty every table
    instead of deleting it (a design choice of the test, not something the task asks for)."""
    import gc
    gc.collect()
    if not db.exists():
        return
    try:
        db.unlink()
        return
    except PermissionError:
        pass
    con = sqlite3.connect(db)
    try:
        for (t,) in con.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'").fetchall():
            con.execute(f'delete from "{t}"')
        if con.execute("select 1 from sqlite_master where name='sqlite_sequence'").fetchone():
            con.execute("delete from sqlite_sequence")
        con.commit()
    finally:
        con.close()


@pytest.fixture
def client():
    db = HERE / "api" / "notes.db"
    _reset(db)
    app, _ = fresh_app()
    with TestClient(app) as c:
        yield c


def test_create_returns_201_with_id(client):
    r = client.post("/notes", json={"title": "Alışveriş", "body": "süt, ekmek"})
    assert r.status_code == 201
    d = r.json()
    assert isinstance(d["id"], int) and d["title"] == "Alışveriş" and d["body"] == "süt, ekmek"


def test_list_returns_all(client):
    client.post("/notes", json={"title": "a", "body": "1"})
    client.post("/notes", json={"title": "b", "body": "2"})
    r = client.get("/notes")
    assert r.status_code == 200
    assert [n["title"] for n in r.json()] == ["a", "b"]


def test_get_one_and_404(client):
    nid = client.post("/notes", json={"title": "x", "body": ""}).json()["id"]
    assert client.get(f"/notes/{nid}").json()["title"] == "x"
    assert client.get("/notes/99999").status_code == 404


def test_update(client):
    nid = client.post("/notes", json={"title": "old", "body": "b"}).json()["id"]
    r = client.put(f"/notes/{nid}", json={"title": "new", "body": "c"})
    assert r.status_code == 200 and r.json()["title"] == "new"
    assert client.get(f"/notes/{nid}").json()["body"] == "c"
    assert client.put("/notes/99999", json={"title": "t", "body": ""}).status_code == 404


def test_delete(client):
    nid = client.post("/notes", json={"title": "t", "body": ""}).json()["id"]
    assert client.delete(f"/notes/{nid}").status_code == 204
    assert client.get(f"/notes/{nid}").status_code == 404
    assert client.delete(f"/notes/{nid}").status_code == 404


def test_validation_empty_title_422(client):
    assert client.post("/notes", json={"title": "", "body": "x"}).status_code == 422
    assert client.post("/notes", json={"body": "x"}).status_code == 422


def test_persisted_in_sqlite(client):
    client.post("/notes", json={"title": "kalıcı", "body": "evet"})
    db = HERE / "api" / "notes.db"
    con = sqlite3.connect(db)
    try:
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        assert any("kalıcı" in str(row) for t in tables for row in con.execute(f"select * from {t}"))
    finally:
        con.close()


def test_survives_restart(client):
    client.post("/notes", json={"title": "restart", "body": ""})
    app, _ = fresh_app()
    with TestClient(app) as c2:
        assert "restart" in [n["title"] for n in c2.get("/notes").json()]


def test_sql_injection_in_title_is_stored_literally(client):
    evil = "x'); DROP TABLE notes; --"
    nid = client.post("/notes", json={"title": evil, "body": ""}).json()["id"]
    assert client.get(f"/notes/{nid}").json()["title"] == evil
    assert client.get("/notes").status_code == 200
