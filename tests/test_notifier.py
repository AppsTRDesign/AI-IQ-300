"""Notification channels and keep-awake (2026-12-08): providers build the right requests, secrets never come back
through the API, a notify step uses the chosen channels, the keep-awake rule follows its setting."""
import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import config, keepawake, notifier


@pytest.fixture
def sent(monkeypatch):
    calls = []

    def handler(request: httpx.Request):
        calls.append(request)
        u = str(request.url)
        if "netgsm" in u:
            return httpx.Response(200, text="00 123456")
        if "iletimerkezi" in u:
            return httpx.Response(200, json={"response": {"status": {"code": 200, "message": "ok"}}})
        if "mutlucell" in u:
            return httpx.Response(200, text="$1234#1.0")
        if "nexmo" in u:
            return httpx.Response(200, json={"messages": [{"status": "0"}]})
        if "clicksend" in u:
            return httpx.Response(200, json={"response_code": "SUCCESS"})
        if "telegram" in u:
            return httpx.Response(200, json={"ok": True, "result": {}})
        return httpx.Response(200, json={})
    real = httpx.AsyncClient

    def client(*a, **kw):
        kw["transport"] = httpx.MockTransport(handler)
        return real(*a, **kw)
    monkeypatch.setattr(notifier.httpx, "AsyncClient", client)
    return calls


def _sms(provider, monkeypatch, frm="AIIQ", base=""):
    config.save_settings({"notify": {"channels": ["sms"], "sms": {"provider": provider, "to": "0532 111 22 33",
                                                                  "from": frm, "base": base}}})
    config.set_secret("notify_sms_key", "k-user")
    config.set_secret("notify_sms_secret", "s-pass")


@pytest.mark.parametrize("prov,host", [("netgsm", "api.netgsm.com.tr"), ("iletimerkezi", "api.iletimerkezi.com"),
                                       ("verimor", "sms.verimor.com.tr"), ("mutlucell", "smsgw.mutlucell.com"),
                                       ("twilio", "api.twilio.com"), ("vonage", "rest.nexmo.com"),
                                       ("plivo", "api.plivo.com"), ("messagebird", "rest.messagebird.com"),
                                       ("infobip", "abc.api.infobip.com"), ("sinch", "us.sms.api.sinch.com"),
                                       ("telnyx", "api.telnyx.com"), ("clicksend", "rest.clicksend.com")])
def test_every_sms_provider(prov, host, sent, monkeypatch):
    _sms(prov, monkeypatch, base="abc.api.infobip.com" if prov == "infobip" else "")
    res = asyncio.run(notifier.send("Başlık", "metin", ["sms"]))
    assert res == {"sms": "ok"}, res
    req = sent[-1]
    assert req.url.host == host
    body = req.content.decode("utf-8", "replace")
    if prov in ("netgsm", "iletimerkezi", "verimor", "mutlucell"):
        assert "905321112233" in body  # Turkish gateways: 90 + number, no plus
    if prov in ("twilio", "telnyx", "clicksend"):
        assert "+905321112233" in body or "%2B905321112233" in body


def test_sms_failure_is_reported_not_raised(monkeypatch):
    _sms("netgsm", monkeypatch)

    def bad(request):
        return httpx.Response(200, text="30")  # Netgsm: bad credentials
    real = httpx.AsyncClient
    monkeypatch.setattr(notifier.httpx, "AsyncClient", lambda *a, **kw: real(*a, **{**kw, "transport": httpx.MockTransport(bad)}))
    res = asyncio.run(notifier.send("x", "y", ["sms"]))
    assert res["sms"] != "ok" and "Netgsm" in res["sms"]


def test_telegram_and_discord(sent):
    config.set_secret("notify_telegram_token", "123:abc")
    config.save_settings({"notify": {"telegram": {"chat_id": "42"}}})
    config.set_secret("notify_discord_webhook", "https://discord.com/api/webhooks/1/x")
    config.save_settings({"notify": {"channels": []}})
    res = asyncio.run(notifier.send("T", "body", ["telegram", "discord"]))
    assert not sent and "switched off" in res["telegram"] and "switched off" in res["discord"]  # off = nothing goes out
    config.save_settings({"notify": {"channels": ["telegram", "discord"]}})
    res = asyncio.run(notifier.send("T", "body", ["telegram", "discord"]))
    assert res == {"telegram": "ok", "discord": "ok"}
    tg = next(r for r in sent if r.url.host == "api.telegram.org")
    assert json.loads(tg.content)["chat_id"] == "42"
    dc = next(r for r in sent if r.url.host == "discord.com")
    assert json.loads(dc.content)["allowed_mentions"] == {"parse": []}


def test_phone_number_forms():
    assert notifier._e164("0532 111 22 33") == "+905321112233"
    assert notifier._e164("+1 (415) 555-0100") == "+14155550100"
    assert notifier._e164("0044 20 7946 0000") == "+442079460000"
    assert notifier._tr_number("+90 532 111 22 33") == "905321112233"


def test_discord_rejects_other_hosts():
    config.set_secret("notify_discord_webhook", "https://evil.example.com/hook")
    res = asyncio.run(notifier.send("T", "b", ["discord"], test=True))
    assert "Discord webhook" in res["discord"]


def test_api_never_returns_secrets():
    from backend.app.main import app
    c = TestClient(app)
    r = c.put("/api/notify", json={"secrets": {"notify_sms_key": "very-secret-value"}, "channels": ["desktop", "nope"]})
    assert r.status_code == 200
    assert "very-secret-value" not in r.text
    assert r.json()["saved"]["notify_sms_key"] is True and r.json()["channels"] == ["desktop"]
    assert c.put("/api/notify", json={"secrets": {"openai_api_key": "x"}}).status_code == 400
    c.put("/api/notify", json={"secrets": {"notify_sms_key": ""}, "channels": []})
    assert config.get_secret("notify_sms_key") is None


def test_push_subscription_store_and_key():
    key = notifier.push_public_key()
    assert len(key) > 80 and "=" not in key
    assert notifier.push_public_key() == key  # made once, then kept
    n = notifier.push_subscribe({"endpoint": "https://push.example/abc", "keys": {"p256dh": "p", "auth": "a"}}, "pc")
    assert n >= 1
    with pytest.raises(notifier.NotifyError):
        notifier.push_subscribe({"endpoint": "http://insecure", "keys": {}})
    assert notifier.push_unsubscribe("https://push.example/abc") == n - 1


def test_keep_awake_follows_the_setting(monkeypatch):
    started = []
    monkeypatch.setattr(keepawake, "_start", lambda: (started.append(1), keepawake._holder.update(kind="test", method="t")))
    monkeypatch.setattr(keepawake, "_stop", lambda: keepawake._holder.clear())
    keepawake.release_all()
    config.save_settings({"automation": {"keep_awake": "runs"}})
    keepawake.set_reason("timed", True)
    assert not keepawake.status()["active"]  # "runs": a switched-on schedule alone does not hold
    keepawake.set_reason("run:x", True)
    assert keepawake.status()["active"]
    keepawake.set_reason("run:x", False)
    assert not keepawake.status()["active"]
    config.save_settings({"automation": {"keep_awake": "timed"}})
    keepawake.refresh()
    assert keepawake.status()["active"]
    config.save_settings({"automation": {"keep_awake": "off"}})
    keepawake.refresh()
    assert not keepawake.status()["active"]
    keepawake.set_reason("remote", True)  # remote control's own switch holds regardless
    assert keepawake.status()["active"]
    keepawake.release_all()
    config.save_settings({"automation": {"keep_awake": "timed"}})


def test_chat_bell(monkeypatch):
    fired = []
    monkeypatch.setattr(notifier, "_fire", lambda title, text, channels=None, url="/": fired.append((title, text, channels)))
    sess = {"id": "s-bell", "title": "Mağaza"}
    notifier.chat_turn_finished(sess, "ok", "Bitti.")
    assert fired == []  # bell off: nothing
    notifier.set_chat_flag("s-bell", True)
    notifier.chat_turn_finished(sess, "ok", "Bitti.")
    notifier.chat_turn_finished(sess, "cancelled", "x")  # a stop by the user is not announced
    assert fired == [("✓ Mağaza", "Bitti.", None)]  # None: the channels that are switched on, no others
    notifier.push_subscribe({"endpoint": "https://push.example/bell", "keys": {"p256dh": "p", "auth": "a"}})
    notifier.chat_turn_finished(sess, "error", "")
    assert fired[-1][0].startswith("⚠") and fired[-1][2] is None
    notifier.push_unsubscribe("https://push.example/bell")
    from backend.app.main import app
    c = TestClient(app)
    assert c.get("/api/notify/chats").json()["chats"] == {"s-bell": True}
    assert c.put("/api/notify/chats/s-bell", json={"on": False}).json()["chats"] == {}
    assert c.put("/api/notify/chats/..%2Fx", json={"on": True}).status_code in (400, 404, 405)
    assert c.put("/api/notify/chats/a b", json={"on": True}).status_code == 400


def test_notify_step_uses_its_channels(monkeypatch, tmp_path):
    from backend.app.workflows import engine, store
    monkeypatch.setattr(store, "files_dir", lambda wid: tmp_path)
    got = []

    async def fake_send(title, text, channels=None, url="/"):
        got.append((title, channels))
        return {c: "ok" for c in channels or []}
    monkeypatch.setattr(notifier, "send", fake_send)
    wf = {"id": "n", "name": "n", "nodes": [{"id": "trigger", "type": "trigger", "params": {"kind": "manual"}},
                                            {"id": "say", "type": "notify", "params": {"title": "Hazır", "text": "x", "channels": ["telegram"]}}],
          "edges": [{"from": "trigger", "to": "say"}]}
    run = asyncio.run(engine.run_now(wf))
    assert got == [("Hazır", ["telegram"])]
    assert "telegram: ok" in run["nodes"]["say"]["output"]
