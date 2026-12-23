"""Messages that start workflows, and the replies to them (2026-12-16: "can Telegram / SMS / Discord / WhatsApp
messages drive the system, e.g. answer a customer automatically?").

A workflow whose trigger is "Message received" listens on one channel:
    telegram  the bot of Settings > Notifications (token from @BotFather), read by long polling - no public address
    discord   a Discord bot (bot token; "Message Content Intent" switched on in the developer portal), read over the
              gateway web socket - no public address
    whatsapp  the WhatsApp Cloud API (Meta): its web hook calls this app through the remote-control tunnel
    sms       an SMS service's incoming-message web hook (Twilio, Vonage, Netgsm...) through the tunnel; replies go
              out through the SMS provider of Settings > Notifications
    webhook   any service: it POSTs JSON or a form; the reply comes back in the HTTP answer
The run gets {{trigger.text}}, {{trigger.from}} (sender id / number), {{trigger.name}}, {{trigger.chat}} and
{{trigger.channel}}; a "reply" step answers the sender on the same channel.

Guards: an optional list of allowed senders and keywords per workflow; at most RATE runs per workflow in ten
minutes (a flood never turns into a bill or a busy computer); a run started by a message uses the workflow's own
permission mode like any other run."""
from __future__ import annotations

import asyncio
import json
import logging
import random
import time
from xml.sax.saxutils import escape

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse, Response

from ..config import get_secret
from . import nodes as N
from . import store

log = logging.getLogger("aiiq.inbox")
router = APIRouter(prefix="/api/hooks")
RATE = 30  # runs per workflow in 10 minutes
WAIT_REPLY = 25.0  # seconds a web hook caller waits for the reply in its answer
_recent: dict[str, list[float]] = {}
_waiters: dict[str, asyncio.Future] = {}  # run id -> the reply a waiting web hook request gets
STATE = {"telegram": "", "discord": ""}  # "" off · "on" listening · error text (shown in the editor)
TG_CHATS: dict[str, dict] = {}  # chats that wrote to the Telegram bot (Settings picks the chat id from these)


def _say(key: str, fallback: str, **values) -> str:
    return N.Say(N.ui_lang())(key, fallback, **values)


def listeners(channel: str) -> list[dict]:
    out = []
    for wf in store.all_workflows():
        t = N.trigger_of(wf) or {}
        p = t.get("params") or {}
        if wf.get("enabled") and p.get("kind") == "message" and p.get("channel") == channel:
            out.append(wf)
    return out


def _wanted(p: dict, msg: dict) -> bool:
    allow = [x.strip().lstrip("@").lower() for x in str(p.get("allow") or "").replace(";", ",").split(",") if x.strip()]
    if allow:
        who = {str(msg.get(k) or "").lstrip("@+").lower() for k in ("from", "name", "chat", "user")}
        who |= {w.lstrip("+") for w in who}
        if not any(a.lstrip("+") in who for a in allow):
            return False
    words = [x.strip().lower() for x in str(p.get("match") or "").split(",") if x.strip()]
    return not words or any(w in str(msg.get("text") or "").lower() for w in words)


def deliver(channel: str, msg: dict, only: str = "") -> list[str]:
    """Starts every listening workflow (or only the one with that id) for a message. Returns the run ids."""
    from . import engine
    rids = []
    now = time.time()
    for wf in listeners(channel):
        if only and wf["id"] != only:
            continue
        p = (N.trigger_of(wf) or {}).get("params") or {}
        if not _wanted(p, msg):
            continue
        hits = [t for t in _recent.get(wf["id"], []) if t > now - 600]
        if len(hits) >= RATE:
            log.warning("workflow %s: more than %d messages in 10 minutes, this one is dropped", wf["id"], RATE)
            continue
        _recent[wf["id"]] = hits + [now]
        try:
            rids.append(engine.start(wf, {"kind": "message", "channel": channel,
                                          **{k: str(v)[:4000] for k, v in msg.items() if v is not None}}))
        except ValueError as e:
            log.warning("workflow %s did not start for a message: %s", wf["id"], e)
            engine.not_started(wf, {"kind": "message", "channel": channel, "name": str(msg.get("name") or "")[:100],
                                    "text": str(msg.get("text") or "")[:400]}, str(e))
    return rids


# ---------- replies ----------
async def reply(run: dict, text: str) -> str:
    """Answers the message that started the run, on its channel. Returns what happened (the step's output)."""
    trig = run.get("trigger") or {}
    ch = trig.get("channel") or ""
    text = str(text or "").strip()
    if not text:
        raise ValueError(N.Say(N.ui_lang())("reply_empty", "The reply came out empty."))
    if ch in ("test", "") or trig.get("kind") != "message":  # a manual run: shown, not sent
        return text
    if ch == "webhook" or (ch in ("sms",) and run["id"] in _waiters):
        fut = _waiters.get(run["id"])
        if fut and not fut.done():
            fut.set_result(text)
            return text
        if ch == "webhook":
            raise ValueError(_say("hook_gone", "The caller of the web hook stopped waiting before the reply was ready."))
    async with httpx.AsyncClient(timeout=25) as c:
        if ch == "telegram":
            token = get_secret("notify_telegram_token") or ""
            body = {"chat_id": trig.get("chat"), "text": text[:4000], "disable_web_page_preview": True}
            if str(trig.get("message_id") or "").isdigit():
                body["reply_parameters"] = {"message_id": int(trig["message_id"]), "allow_sending_without_reply": True}
            r = await c.post(f"https://api.telegram.org/bot{token}/sendMessage", json=body)
            if not (r.json() if r.content else {}).get("ok"):
                raise ValueError(f"Telegram: {r.text[:300]}")
        elif ch == "discord":
            token = get_secret("notify_discord_bot_token") or ""
            body = {"content": text[:1990], "allowed_mentions": {"parse": []}}
            if trig.get("message_id"):
                body["message_reference"] = {"message_id": trig["message_id"], "fail_if_not_exists": False}
            r = await c.post(f"https://discord.com/api/v10/channels/{trig.get('chat')}/messages", json=body,
                             headers={"Authorization": f"Bot {token}"})
            if r.status_code >= 300:
                raise ValueError(f"Discord {r.status_code}: {r.text[:300]}")
        elif ch == "whatsapp":
            from .. import notifier
            token = get_secret("notify_whatsapp_token") or ""
            phone_id = str((notifier.config().get("whatsapp") or {}).get("phone_id") or "").strip()
            if not token or not phone_id:
                raise ValueError(_say("wa_setup", "Save the WhatsApp access token and phone number id (Settings > Notifications)."))
            r = await c.post(f"https://graph.facebook.com/v21.0/{phone_id}/messages",
                             json={"messaging_product": "whatsapp", "to": trig.get("from"), "type": "text",
                                   "text": {"body": text[:4000]}},
                             headers={"Authorization": f"Bearer {token}"})
            if r.status_code >= 300:
                raise ValueError(f"WhatsApp {r.status_code}: {r.text[:300]}")
        elif ch == "sms":
            from .. import notifier
            conf = notifier.config()["sms"]
            prov = str(conf.get("provider") or "")
            if prov not in notifier.SMS_PROVIDERS:
                raise ValueError(_say("sms_setup", "Choose an SMS provider (Settings > Notifications > SMS)."))
            await notifier._sms_one(c, prov, str(trig.get("from") or ""), text[:600],
                                    get_secret("notify_sms_key") or "", get_secret("notify_sms_secret") or "",
                                    str(conf.get("from") or "").strip(), str(conf.get("base") or "").strip())
        else:
            raise ValueError(_say("unknown_channel", "Unknown channel '{ch}'.", ch=ch))
    return text


# ---------- web hooks (WhatsApp Cloud API, SMS services, anything) ----------
def hook_path(wf: dict) -> str:
    return f"/api/hooks/{wf['id']}/{wf.get('hook_key') or ''}"


def _hooked(wid: str, key: str) -> dict:
    wf = store.get(wid)
    if not wf or not wf.get("hook_key") or key != wf["hook_key"]:
        raise HTTPException(404, "Unknown hook")
    return wf


FROM_KEYS = ("From", "from", "sender", "msisdn", "phone", "number", "originator", "gsmno", "mobile", "user", "author")
TEXT_KEYS = ("Body", "body", "text", "message", "msg", "content", "Text", "Message")


def parse_generic(data: dict) -> dict:
    """An incoming message from any service: the common field names of SMS providers and web hooks."""
    flat = {k: v for k, v in data.items() if not isinstance(v, (dict, list))}
    if isinstance(data.get("message"), dict):  # {"message": {"text": ..., "from": ...}}
        flat = {**flat, **{k: v for k, v in data["message"].items() if not isinstance(v, (dict, list))}}
    text = next((str(flat[k]) for k in TEXT_KEYS if flat.get(k) not in (None, "")), "")
    sender = next((str(flat[k]) for k in FROM_KEYS if flat.get(k) not in (None, "")), "")
    return {"text": text, "from": sender, "name": str(flat.get("name") or flat.get("ProfileName") or sender),
            "chat": sender, "message_id": str(flat.get("MessageSid") or flat.get("id") or "")}


def parse_whatsapp(data: dict) -> list[dict]:
    out = []
    for entry in data.get("entry") or []:
        for change in entry.get("changes") or []:
            v = change.get("value") or {}
            names = {c.get("wa_id"): (c.get("profile") or {}).get("name") for c in v.get("contacts") or []}
            for m in v.get("messages") or []:
                text = (m.get("text") or {}).get("body") or (m.get("button") or {}).get("text") or \
                    ((m.get("interactive") or {}).get("button_reply") or {}).get("title") or ""
                if text:
                    out.append({"text": text, "from": m.get("from"), "name": names.get(m.get("from")) or m.get("from"),
                                "chat": m.get("from"), "message_id": m.get("id")})
    return out


@router.get("/{wid}/{key}")
def hook_verify(wid: str, key: str, request: Request):
    """WhatsApp (Meta) checks a web hook with hub.challenge; the verify token is this hook's key."""
    wf = _hooked(wid, key)
    q = request.query_params
    if q.get("hub.mode") == "subscribe":
        if q.get("hub.verify_token") != wf["hook_key"]:
            raise HTTPException(403, "Wrong verify token")
        return PlainTextResponse(q.get("hub.challenge") or "")
    return {"ok": True, "channel": ((N.trigger_of(wf) or {}).get("params") or {}).get("channel")}


@router.post("/{wid}/{key}")
async def hook_receive(wid: str, key: str, request: Request):
    wf = _hooked(wid, key)
    channel = ((N.trigger_of(wf) or {}).get("params") or {}).get("channel") or "webhook"
    if channel not in ("whatsapp", "sms", "webhook"):
        raise HTTPException(400, "This workflow listens on " + channel)
    if not wf.get("enabled"):
        raise HTTPException(409, "The workflow is switched off")
    ctype = request.headers.get("content-type", "")
    try:
        data = await request.json() if "json" in ctype else dict(await request.form())
    except Exception:  # noqa: BLE001
        raw = (await request.body()).decode("utf-8", "replace")
        data = {"text": raw[:4000]}
    twilio = "From" in data and "Body" in data
    if channel == "whatsapp":
        msgs = parse_whatsapp(data) if "entry" in data else [parse_generic(data)]
        for m in msgs:
            deliver("whatsapp", m, only=wid)
        return {"ok": True}  # Meta wants a quick 200; replies go out through the Cloud API
    msg = parse_generic(data)
    if not msg["text"]:
        return {"ok": True, "ignored": "no text"}
    rids = deliver(channel, msg, only=wid)
    if not rids:
        return {"ok": True, "started": 0}
    loop = asyncio.get_running_loop()
    fut = _waiters[rids[0]] = loop.create_future()
    try:
        text = await asyncio.wait_for(asyncio.shield(fut), 12 if twilio else WAIT_REPLY)
    except asyncio.TimeoutError:
        text = ""
    finally:
        _waiters.pop(rids[0], None)
    if twilio:  # Twilio sends the reply itself when it comes in the answer (TwiML); a late one goes out by the API
        body = f"<Response><Message>{escape(text[:1500])}</Message></Response>" if text else "<Response/>"
        return Response(content='<?xml version="1.0" encoding="UTF-8"?>' + body, media_type="text/xml")
    return {"ok": True, "run_id": rids[0], "reply": text}


# ---------- Telegram (long polling) ----------
async def _telegram_loop() -> None:
    offset = None
    since = time.time() - 60  # messages that waited while the app was closed are not answered hours later
    async with httpx.AsyncClient(timeout=40) as c:
        while listeners("telegram"):
            token = get_secret("notify_telegram_token") or ""
            if not token:
                STATE["telegram"] = _say("no_bot_token", "No bot token: save it in Settings > Notifications.")
                await asyncio.sleep(15)
                continue
            try:
                params = {"timeout": 25, "allowed_updates": json.dumps(["message"])}
                if offset is not None:
                    params["offset"] = offset
                r = await c.get(f"https://api.telegram.org/bot{token}/getUpdates", params=params)
                data = r.json()
                if not data.get("ok"):
                    STATE["telegram"] = f"Telegram: {data.get('description') or r.status_code}"
                    await asyncio.sleep(20)
                    continue
                STATE["telegram"] = "on"
                for u in data.get("result") or []:
                    offset = u["update_id"] + 1
                    m = u.get("message") or {}
                    who = m.get("from") or {}
                    chat = m.get("chat") or {}
                    if chat.get("id") is not None:
                        TG_CHATS[str(chat["id"])] = {"id": str(chat["id"]), "name": chat.get("title") or " ".join(
                            x for x in (chat.get("first_name"), chat.get("last_name")) if x) or chat.get("username") or ""}
                    text = m.get("text") or m.get("caption") or ""
                    if not text or who.get("is_bot") or int(m.get("date") or 0) < since:
                        continue
                    deliver("telegram", {"text": text, "from": str(who.get("id") or ""),
                                         "user": who.get("username") or "",
                                         "name": " ".join(x for x in (who.get("first_name"), who.get("last_name")) if x)
                                         or who.get("username") or "", "chat": str(chat.get("id") or ""),
                                         "message_id": str(m.get("message_id") or "")})
            except (httpx.HTTPError, ValueError) as e:
                STATE["telegram"] = f"Telegram: {type(e).__name__}"
                await asyncio.sleep(10)
    STATE["telegram"] = ""


# ---------- Discord (gateway) ----------
INTENTS = (1 << 9) | (1 << 12) | (1 << 15)  # guild messages, direct messages, message content


async def _discord_loop() -> None:
    import websockets
    while listeners("discord"):
        token = get_secret("notify_discord_bot_token") or ""
        if not token:
            STATE["discord"] = _say("no_bot_token", "No bot token: save it in Settings > Notifications.")
            await asyncio.sleep(15)
            continue
        try:
            async with websockets.connect("wss://gateway.discord.gg/?v=10&encoding=json", max_size=2 ** 23) as ws:
                hello = json.loads(await ws.recv())
                every = hello["d"]["heartbeat_interval"] / 1000
                seq: list = [None]

                async def beat():
                    await asyncio.sleep(every * random.random())
                    while True:
                        await ws.send(json.dumps({"op": 1, "d": seq[0]}))
                        await asyncio.sleep(every)

                hb = asyncio.create_task(beat())
                try:
                    await ws.send(json.dumps({"op": 2, "d": {"token": token, "intents": INTENTS, "properties": {
                        "os": "windows", "browser": "aiiq300", "device": "aiiq300"}}}))
                    async for raw in ws:
                        ev = json.loads(raw)
                        seq[0] = ev.get("s") if ev.get("s") is not None else seq[0]
                        if ev.get("op") in (7, 9):  # reconnect / invalid session
                            break
                        if ev.get("op") == 1:
                            await ws.send(json.dumps({"op": 1, "d": seq[0]}))
                        if ev.get("t") == "READY":
                            STATE["discord"] = "on"
                        if ev.get("t") == "MESSAGE_CREATE":
                            d = ev["d"]
                            a = d.get("author") or {}
                            if a.get("bot") or not d.get("content"):
                                continue
                            deliver("discord", {"text": d["content"], "from": a.get("id"), "user": a.get("username"),
                                                "name": a.get("global_name") or a.get("username"),
                                                "chat": d.get("channel_id"), "message_id": d.get("id"),
                                                "guild": d.get("guild_id") or ""})
                        if not listeners("discord"):
                            break
                finally:
                    hb.cancel()
        except Exception as e:  # noqa: BLE001 - a closed socket, a bad token (4004), the network: wait and retry
            code = getattr(e, "code", None) or getattr(getattr(e, "rcvd", None), "code", None)
            STATE["discord"] = (_say("discord_token", "Discord refused the bot token.") if code == 4004 else
                                _say("discord_intent", "Turn on Message Content Intent for the Discord bot.")
                                if code == 4014 else f"Discord: {type(e).__name__}")
            await asyncio.sleep(30 if code in (4004, 4014) else 8)
    STATE["discord"] = ""


async def watch() -> None:
    """Runs the Telegram and Discord listeners while some enabled workflow waits for their messages."""
    tasks: dict[str, asyncio.Task] = {}
    loops = {"telegram": _telegram_loop, "discord": _discord_loop}
    while True:
        try:
            for ch, fn in loops.items():
                t = tasks.get(ch)
                if listeners(ch) and (t is None or t.done()):
                    tasks[ch] = asyncio.create_task(fn())
        except Exception:  # noqa: BLE001
            log.exception("inbox watch")
        await asyncio.sleep(10)
