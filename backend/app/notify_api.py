"""/api/notify: notification channels (Settings > Notifications) and the keep-awake rule of automations."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import keepawake, notifier
from .config import load_settings, save_settings, set_secret
from .config import ui_lang

router = APIRouter(prefix="/api/notify")
SECRET_NAMES = ("notify_telegram_token", "notify_discord_webhook", "notify_sms_key", "notify_sms_secret",
                "notify_discord_bot_token", "notify_whatsapp_token")  # the last two: incoming messages (workflows)


@router.get("")
def get_config():
    return {**notifier.public_config(), "keep_awake": keepawake.status(), "keep_awake_modes": list(keepawake.MODES)}


class ConfigIn(BaseModel):
    channels: list[str] | None = None
    events: list[str] | None = None
    telegram: dict | None = None
    sms: dict | None = None
    whatsapp: dict | None = None
    push_contact: str | None = None
    keep_awake: str | None = None
    secrets: dict[str, str | None] | None = None  # name -> value; "" or null removes it


@router.put("")
def put_config(body: ConfigIn):
    patch: dict = {}
    if body.channels is not None:
        patch["channels"] = [c for c in body.channels if c in notifier.CHANNELS]
    if body.events is not None:
        patch["events"] = [e for e in body.events if e in notifier.EVENTS]
    if body.telegram is not None:
        patch["telegram"] = {"chat_id": str(body.telegram.get("chat_id") or "").strip()[:64]}
    if body.sms is not None:
        prov = str(body.sms.get("provider") or "")
        if prov and prov not in notifier.SMS_PROVIDERS:
            raise HTTPException(400, "Unknown SMS provider")
        patch["sms"] = {"provider": prov, **{k: str(body.sms.get(k) or "").strip()[:200] for k in ("to", "from", "base")}}
    if body.whatsapp is not None:
        patch["whatsapp"] = {"phone_id": str(body.whatsapp.get("phone_id") or "").strip()[:40]}
    if body.push_contact is not None:
        c = body.push_contact.strip()
        if c and not c.startswith(("mailto:", "https://")):
            raise HTTPException(400, "The push contact is a mailto: or https:// address")
        patch["push_contact"] = c
    out: dict = {}
    if patch:
        out["notify"] = {**(load_settings().get("notify") or {}), **patch}
    if body.keep_awake is not None:
        if body.keep_awake not in keepawake.MODES:
            raise HTTPException(400, "keep_awake is off, runs or timed")
        out["automation"] = {**(load_settings().get("automation") or {}), "keep_awake": body.keep_awake}
    if out:
        save_settings(out)
    for name, value in (body.secrets or {}).items():
        if name not in SECRET_NAMES:
            raise HTTPException(400, f"Unknown secret {name}")
        set_secret(name, (value or "").strip() or None)
    keepawake.refresh()
    return get_config()


class TestIn(BaseModel):
    channel: str
    title: str = ""
    text: str = ""


@router.post("/test")
async def test(body: TestIn):
    if body.channel not in notifier.CHANNELS:
        raise HTTPException(400, "Unknown channel")
    tr = (ui_lang() or "en") == "tr"
    res = await notifier.send(body.title or ("AI IQ 300 deneme bildirimi" if tr else "AI IQ 300 test notification"),
                              body.text or ("Bu kanal çalışıyor." if tr else "This channel works."), [body.channel])
    return {"channel": body.channel, "result": res.get(body.channel, "")}


@router.get("/push/key")
def push_key():
    return {"key": notifier.push_public_key()}


class SubIn(BaseModel):
    subscription: dict
    label: str = ""


@router.post("/push/subscribe")
def push_subscribe(body: SubIn):
    try:
        return {"devices": notifier.push_subscribe(body.subscription, body.label)}
    except notifier.NotifyError as e:
        raise HTTPException(400, str(e)) from None


class UnsubIn(BaseModel):
    endpoint: str


@router.post("/push/unsubscribe")
def push_unsubscribe(body: UnsubIn):
    return {"devices": notifier.push_unsubscribe(body.endpoint)}


@router.get("/chats")
def chat_bells():
    """Chats whose bell is on (the right panel's "notify me when a turn ends")."""
    return {"chats": notifier.chat_flags()}


class BellIn(BaseModel):
    on: bool


@router.put("/chats/{sid}")
def chat_bell(sid: str, body: BellIn):
    if not sid or len(sid) > 80 or not all(c.isalnum() or c in "-_" for c in sid):
        raise HTTPException(400, "Bad chat id")
    return {"chats": notifier.set_chat_flag(sid, body.on)}


@router.get("/telegram/chats")
async def telegram_chats():
    try:
        return {"chats": await notifier.telegram_chat_ids()}
    except notifier.NotifyError as e:
        raise HTTPException(400, str(e)) from None
