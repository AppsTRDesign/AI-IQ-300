"""Remote control: only paired devices reach /api and /ws through the remote server; pairing codes are one-time;
settings stay local; tasks from a phone run in ask mode."""
import time

import pytest
from fastapi.testclient import TestClient

from app import config, remote
from app.main import app


@pytest.fixture()
def phone():
    remote._CODE.clear()
    config.save_settings({"remote": {"ask_mode": True}})
    c = TestClient(remote.RemoteApp(app), base_url="http://192.168.1.20:8301")
    yield c
    for d in remote.devices():
        remote.forget(d["id"])


def test_unpaired_device_is_refused(phone):
    r = phone.get("/api/projects")
    assert r.status_code == 401 and r.json()["detail"]["code"] == "remote_unpaired"
    assert phone.get("/api/remote/whoami").json() == {"remote": True, "paired": False, "device": None, "ask_mode": True}
    with pytest.raises(Exception):
        with phone.websocket_connect("/ws/events"):
            pass


def test_pairing_is_one_time_and_gives_access(phone):
    assert phone.post("/api/remote/pair", json={"code": "WRONG"}).status_code == 403  # no code yet
    code = remote.new_code()["code"]
    assert phone.post("/api/remote/pair", json={"code": "NOPE1234"}).status_code == 403
    r = phone.post("/api/remote/pair", json={"code": code.lower()}, headers={"user-agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8 Build/AP1A) Chrome/126"})
    assert r.status_code == 200 and remote.COOKIE in r.cookies
    assert "httponly" in r.headers["set-cookie"].lower() and "samesite=strict" in r.headers["set-cookie"].lower()
    assert phone.get("/api/projects").status_code == 200
    assert phone.get("/api/remote/whoami").json()["paired"] is True
    devs = remote.devices()
    assert len(devs) == 1 and devs[0]["name"].startswith("Pixel 8") and "hash" not in devs[0]
    # the code was used up
    other = TestClient(remote.RemoteApp(app), base_url="http://192.168.1.21:8301")
    assert other.post("/api/remote/pair", json={"code": code}).status_code == 403
    # the remote feature's own settings stay on the computer
    assert phone.get("/api/remote").status_code == 403
    assert phone.post("/api/remote/code").status_code == 403
    # removing the device closes it out
    remote.forget(devs[0]["id"])
    assert phone.get("/api/projects").status_code == 401


def test_code_expires_and_locks_after_ten_wrong(phone):
    remote.new_code()
    remote._CODE["expires"] = time.time() - 1
    with pytest.raises(PermissionError):
        remote.pair(remote._CODE.get("code", "x"), "d")
    code = remote.new_code()["code"]
    for _ in range(10):
        with pytest.raises(PermissionError):
            remote.pair("AAAAAAAA", "d")
    with pytest.raises(PermissionError):
        remote.pair(code, "d")  # void after 10 wrong tries


def test_origin_rules(phone):
    code = remote.new_code()["code"]
    phone.post("/api/remote/pair", json={"code": code})
    assert phone.get("/api/projects", headers={"origin": "http://192.168.1.20:8301"}).status_code == 200
    assert phone.get("/api/projects", headers={"origin": "http://evil.example"}).status_code == 403
    local = TestClient(app)  # the main server: a LAN origin is still refused there
    assert local.get("/api/projects", headers={"origin": "http://192.168.1.20:8301"}).status_code == 403
    assert local.post("/api/remote/pair", json={"code": "x"}).status_code == 400


def test_remote_task_runs_in_ask_mode(phone, monkeypatch):
    from app.agents import orchestrator
    seen = {}

    class R:
        id = "r1"

    def fake_start(session, text, opts):
        seen.update(opts)
        return R()

    monkeypatch.setattr(orchestrator, "start_run", fake_start)
    code = remote.new_code()["code"]
    phone.post("/api/remote/pair", json={"code": code})
    sid = phone.post("/api/sessions", json={}).json()["id"]
    r = phone.post(f"/api/sessions/{sid}/chat", json={"text": "hi", "model": "mock:m", "permission_mode": "auto"})
    assert r.status_code == 200, r.text
    assert seen["permission_mode"] == "ask"
    # Full access chosen: nothing is asked, on the phone either (user decision 2026-12-09)
    r = phone.post(f"/api/sessions/{sid}/chat", json={"text": "hi", "model": "mock:m", "permission_mode": "full"})
    assert r.status_code == 200, r.text
    assert seen["permission_mode"] == "full"


def test_helpers():
    assert remote.qr_svg("http://192.168.1.2:8301/?pair=ABC").lstrip().startswith("<?xml") or "<svg" in remote.qr_svg("x")
    assert isinstance(remote.lan_ips(), list)
    assert remote.device_name("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Safari/604.1") == "iPhone · Safari"
    c = remote.save_conf({"port": 80, "bogus": 1})
    assert c["port"] == 1024 and "bogus" not in c
    config.save_settings({"remote": {"port": 8301}})
