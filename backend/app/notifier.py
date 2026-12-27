"""Notifications outside the app window: the computer's own notification centre, Web Push to paired phones and
computers (also while no app tab is open), Discord, Telegram and SMS.

Settings (settings.json "notify"; Settings > Notifications):
    channels   which channels send: desktop, push, discord, telegram, sms
    events     what sends: chat_done (any chat; one chat alone has its bell), approval (a card waits),
               workflow_notify (a notify step), workflow_error, workflow_ok
Everything goes out here and only through a channel whose switch is on (2026-12-22: finished chats used the desktop
and the browsers without looking at the switches, and every open page showed notifications of its own on top).
    telegram   {"chat_id"}            the bot token is the secret notify_telegram_token
    discord    {}                     the webhook URL is the secret notify_discord_webhook
    sms        {"provider", "to", "from", "base"}   secrets notify_sms_key / notify_sms_secret
Secrets are never sent back to the screen; the API says only whether one is saved.

Native notifications: Windows 10/11 toast (PowerShell's WinRT toast API, no extra package), Linux notify-send,
macOS osascript "display notification". Web Push: VAPID keys made once (secret push_vapid_private), the browser's
subscription stored in data/push_subscriptions.json; a gone subscription (404 / 410) is removed. Browsers allow
push only on https or localhost: a phone needs the remote control's https tunnel."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
from xml.sax.saxutils import escape

import httpx

from .config import DATA_DIR, ROOT, _changed, atomic_write, get_secret, load_settings, read_to_save, set_secret

log = logging.getLogger("aiiq.notify")
CHANNELS = ("desktop", "push", "discord", "telegram", "sms")
EVENTS = ("chat_done", "approval", "workflow_notify", "workflow_error", "workflow_ok")
DEFAULTS = {"channels": ["desktop", "push"], "events": ["approval", "workflow_notify", "workflow_error"],
            "telegram": {"chat_id": ""}, "discord": {}, "sms": {"provider": "", "to": "", "from": "", "base": ""},
            "whatsapp": {"phone_id": ""}}
LOOKING: set[int] = set()  # the app windows that are in view now (main.py events_ws)
SUBS_FILE = DATA_DIR / "push_subscriptions.json"
_subs_lock = threading.Lock()

# SMS providers: Turkey first, then global. key / secret / from / base name what each field is for that provider,
# as label ids the screen shows in the active language (languages/*.json nt_f_<id>); "" = the provider has no such
# field. "from" is the sender name or number; "base" only where the provider has per-account hosts.
SMS_PROVIDERS = {
    "netgsm": {"name": "Netgsm", "region": "tr", "key": "user_code", "secret": "password", "from": "msgheader"},
    "iletimerkezi": {"name": "İleti Merkezi", "region": "tr", "key": "api_key", "secret": "api_hash", "from": "sender_name"},
    "verimor": {"name": "Verimor", "region": "tr", "key": "user_name", "secret": "api_password", "from": "sender_name"},
    "mutlucell": {"name": "Mutlucell", "region": "tr", "key": "user_name", "secret": "password", "from": "sender_name"},
    "twilio": {"name": "Twilio", "region": "global", "key": "account_sid", "secret": "auth_token", "from": "phone_or_sender"},
    "vonage": {"name": "Vonage (Nexmo)", "region": "global", "key": "api_key", "secret": "api_secret", "from": "phone_or_sender"},
    "plivo": {"name": "Plivo", "region": "global", "key": "auth_id", "secret": "auth_token", "from": "phone"},
    "messagebird": {"name": "MessageBird / Bird", "region": "global", "key": "access_key", "secret": "", "from": "sender_name"},
    "infobip": {"name": "Infobip", "region": "global", "key": "api_key", "secret": "", "from": "sender_name", "base": "infobip_base"},
    "sinch": {"name": "Sinch", "region": "global", "key": "service_plan_id", "secret": "api_token", "from": "phone", "base": "sinch_region"},
    "telnyx": {"name": "Telnyx", "region": "global", "key": "api_key", "secret": "", "from": "phone"},
    "clicksend": {"name": "ClickSend", "region": "global", "key": "user_name", "secret": "api_key", "from": "sender_name"},
}


class NotifyError(Exception):
    pass


def config() -> dict:
    s = load_settings().get("notify") or {}
    out = {**DEFAULTS, **{k: v for k, v in s.items() if k in DEFAULTS}}
    for k in ("telegram", "discord", "sms", "whatsapp"):
        out[k] = {**DEFAULTS[k], **(s.get(k) or {})}
    if "events" in s and s.get("v", 1) < 2 and "approval" not in out["events"]:
        # a list saved before "a card waits for approval" had a switch: that was always announced
        out["events"] = ["approval", *out["events"]]
    return out


def public_config() -> dict:
    """The settings for the screen: values plus which secrets are saved (never the secrets themselves)."""
    c = config()
    return {**c, "providers": SMS_PROVIDERS, "all_channels": list(CHANNELS), "all_events": list(EVENTS),
            "saved": {n: bool(get_secret(n)) for n in ("notify_telegram_token", "notify_discord_webhook",
                                                       "notify_sms_key", "notify_sms_secret",
                                                       "notify_discord_bot_token", "notify_whatsapp_token")},
            "push_devices": len(_subs()), "desktop": desktop_method(), "ready": ready(),
            "push_list": [{"id": device_id(s.get("endpoint", "")), "label": s.get("label") or "", "added": s.get("added")}
                          for s in _subs()]}


def ready() -> dict[str, bool]:
    """Which channels are set up. One that is not (no webhook, no bot, no device) sends nothing and shows as off,
    also when it was once switched on."""
    c, sms = config(), config()["sms"]
    prov = SMS_PROVIDERS.get(str(sms.get("provider") or ""))
    return {"desktop": bool(desktop_method()), "push": bool(_subs()), "discord": bool(get_secret("notify_discord_webhook")),
            "telegram": bool(get_secret("notify_telegram_token") and str(c["telegram"].get("chat_id") or "").strip()),
            "sms": bool(prov and str(sms.get("to") or "").strip() and get_secret("notify_sms_key")
                        and (not prov["secret"] or get_secret("notify_sms_secret")))}


def on_channels() -> list[str]:
    """The channels that are switched on and set up."""
    ok = ready()
    return [c for c in (config().get("channels") or []) if ok.get(c)]


# ---------- native desktop notifications ----------
_PS_TOAST = r"""
$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml($env:AIIQ_TOAST_XML)
$n = [Windows.UI.Notifications.ToastNotification]::new($x)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:AIIQ_TOAST_APP).Show($n)
"""
# PowerShell's own AppUserModelID: present on every Windows 10/11, so the toast shows without registering an app.
_OWN_APP = "AppsTR.AIIQ300"
_PS_APP = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"


def _toast_app() -> str:
    """Our own name and icon on the toast (it said "Windows PowerShell"): an AppUserModelID in the user's own registry
    hive, which is all Windows needs for a program without a package. PowerShell's when that cannot be written."""
    import winreg

    from .config import DATA_DIR
    try:
        icon = DATA_DIR / "icons" / "app.png"
        src = ROOT / "packaging" / "assets" / "icon.png"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\AppUserModelId\{_OWN_APP}") as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "AI IQ 300")
            if src.is_file() and not icon.is_file():
                icon.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, icon)
            if icon.is_file():
                winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, str(icon))
        return _OWN_APP
    except OSError:
        return _PS_APP


def desktop_method() -> str:
    if sys.platform == "win32":
        return "windows-toast"
    if sys.platform == "darwin":
        return "osascript" if shutil.which("osascript") else ""
    return "notify-send" if shutil.which("notify-send") else ""


def _page(url: str) -> str:
    """The page on this computer a click on the notification opens."""
    from .background import port
    return f"http://127.0.0.1:{port()}{url if url.startswith('/') else '/'}"


def _linux(title: str, text: str, url: str) -> None:
    """notify-send answers a click only while it waits for it (libnotify 0.8); an older one shows it without."""
    base = ["notify-send", "--app-name=AI IQ 300", f"--icon={ROOT / 'packaging' / 'assets' / 'icon-256.png'}"]
    if shutil.which("xdg-open"):
        p = subprocess.Popen([*base, "--action=default=AI IQ 300", "--wait", title, text], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True)

        def wait() -> None:
            try:
                out, _ = p.communicate(timeout=1800)
            except subprocess.TimeoutExpired:
                p.kill()
                return
            if "default" in (out or ""):
                subprocess.Popen(["xdg-open", _page(url)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            if p.wait(timeout=1) == 0:
                return
        except subprocess.TimeoutExpired:  # it is on the screen
            threading.Thread(target=wait, daemon=True, name="aiiq-notify-click").start()
            return
    subprocess.run([*base, title, text], check=True, capture_output=True, timeout=30)


def run_link(wid: str, rid: str, open_file: bool = False) -> str:
    """The page address of one automation run (store.js openLink); with open_file its first document opens too."""
    return f"/#workflows={wid}.{rid}" + (".file" if open_file else "")


def run_actions(wid: str, rid: str, files: list[str]) -> list[tuple[str, str]]:
    if not files:
        return []
    from .agents.checks import ui_text
    return [(ui_text(load_settings().get("language") or "en", "wf_open_file", "Open the file"), run_link(wid, rid, True))]


def _desktop(title: str, text: str, url: str = "/", actions: list[tuple[str, str]] | None = None) -> None:
    title, text = title[:120], text[:400]
    if sys.platform == "win32":
        q = {'"': "&quot;"}
        go = escape(_page(url), q)
        xml = (f'<toast activationType="protocol" launch="{go}"><visual>'
               "<binding template=\"ToastGeneric\"><text>" + escape(title) + "</text><text>"
               + escape(text) + "</text></binding></visual>"
               + ("<actions>" + "".join(f'<action activationType="protocol" content="{escape(a, q)}" arguments="{escape(_page(u), q)}"/>'
                                        for a, u in actions[:3]) + "</actions>" if actions else "") + "</toast>")
        env = {**os.environ, "AIIQ_TOAST_XML": xml, "AIIQ_TOAST_APP": _toast_app()}
        r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _PS_TOAST], env=env,
                           capture_output=True, text=True, timeout=30, creationflags=0x08000000)  # no console window
        if r.returncode:
            raise NotifyError((r.stderr or r.stdout or "toast failed").strip()[:300])
        return
    if sys.platform == "darwin":
        if tn := shutil.which("terminal-notifier"):  # macOS gives osascript's notifications no click of their own
            subprocess.run([tn, "-title", "AI IQ 300", "-subtitle", title, "-message", text or title, "-open", _page(url)],
                           check=True, capture_output=True, timeout=30)
            return
        if not shutil.which("osascript"):
            raise NotifyError("osascript is missing")
        subprocess.run(["osascript", "-e", "on run argv", "-e",
                        "display notification (item 2 of argv) with title (item 1 of argv)", "-e", "end run",
                        "AI IQ 300 · " + title, text], check=True, capture_output=True, timeout=30)
        return
    if not shutil.which("notify-send"):
        raise NotifyError("notify-send is missing (install libnotify-bin)")
    _linux(title, text, url)


# ---------- Web Push ----------
def _subs() -> list[dict]:
    try:
        return json.loads(SUBS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save_subs(subs: list[dict]) -> None:
    SUBS_FILE.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(SUBS_FILE, json.dumps(subs, indent=1))


def _vapid():
    from py_vapid import Vapid
    pem = get_secret("push_vapid_private")
    if pem:
        return Vapid.from_pem(pem.encode())
    v = Vapid()
    v.generate_keys()
    set_secret("push_vapid_private", v.private_pem().decode())
    return v


def push_public_key() -> str:
    """The applicationServerKey a browser subscribes with (uncompressed P-256 point, base64url)."""
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    raw = _vapid().public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def device_id(endpoint: str) -> str:
    return hashlib.sha256(endpoint.encode()).hexdigest()[:16]


_EXPIRED: set[str] = set()  # dropped because the push service ended them, not by the user: the browser may renew them


def push_expired(endpoint: str) -> bool:
    return device_id(endpoint) in _EXPIRED


def push_known(endpoint: str) -> str:
    """The id of a browser's subscription while the server still sends to it, else "" (removed on another device, or
    dropped as expired)."""
    return device_id(endpoint) if any(s.get("endpoint") == endpoint for s in _subs()) else ""


def push_remove(device: str) -> int:
    with _subs_lock:
        subs = [s for s in _subs() if device_id(s.get("endpoint", "")) != device]
        _save_subs(subs)
        return len(subs)


def push_subscribe(sub: dict, label: str = "") -> int:
    if not isinstance(sub, dict) or not str(sub.get("endpoint") or "").startswith("https://") \
            or not (sub.get("keys") or {}).get("p256dh") or not (sub.get("keys") or {}).get("auth"):
        raise NotifyError("not a push subscription")
    with _subs_lock:
        subs = [s for s in _subs() if s.get("endpoint") != sub["endpoint"]]
        subs.append({"endpoint": sub["endpoint"], "keys": {"p256dh": sub["keys"]["p256dh"], "auth": sub["keys"]["auth"]},
                     "label": str(label or "")[:80], "added": time.time()})
        _save_subs(subs[-50:])
        return len(subs)


def push_unsubscribe(endpoint: str) -> int:
    with _subs_lock:
        subs = [s for s in _subs() if s.get("endpoint") != endpoint]
        _save_subs(subs)
        return len(subs)


def _push(title: str, text: str, url: str = "/", actions: list[tuple[str, str]] | None = None) -> int:
    subs = _subs()
    if not subs:
        raise NotifyError("no device has turned on push notifications")
    from pywebpush import WebPushException, webpush
    vapid = _vapid()
    contact = str((load_settings().get("notify") or {}).get("push_contact") or "mailto:admin@example.com")
    sent, gone, errors = 0, [], []
    data = json.dumps({"title": title[:120], "body": text[:400], "url": url, "actions": (actions or [])[:2],
                       "tag": "aiiq-" + (url.split("chat=")[1] if "chat=" in url else str(int(time.time())))})
    for s in subs:
        try:
            webpush({"endpoint": s["endpoint"], "keys": s["keys"]}, data, vapid_private_key=vapid,
                    vapid_claims={"sub": contact}, ttl=3600, timeout=20)
            sent += 1
        except WebPushException as e:
            code = getattr(getattr(e, "response", None), "status_code", 0)
            if code in (404, 410):
                gone.append(s["endpoint"])
            else:
                errors.append(f"{code or ''} {str(e)[:120]}".strip())
        except Exception as e:  # noqa: BLE001
            errors.append(str(e)[:120])
    if gone:
        _EXPIRED.update(device_id(e) for e in gone)
        with _subs_lock:
            _save_subs([s for s in _subs() if s.get("endpoint") not in gone])
        _changed()  # the device lists on screen follow
    if not sent:
        raise NotifyError("; ".join(errors) or "the devices' subscriptions have expired: turn notifications on again")
    return sent


# ---------- Discord / Telegram ----------
SEND_MAX = {"discord": 9 * 1024 * 1024, "telegram": 49 * 1024 * 1024}  # the largest file a web hook / a bot may send


def _sendable(channel: str, files: list, text: str) -> tuple[list, str]:
    """The files this channel takes, and the text with a line for each one it does not: one large file kept the whole
    message from going out."""
    from .agents.checks import ui_text
    big = [f for f in files if f.stat().st_size > SEND_MAX[channel]]
    notes = [ui_text(load_settings().get("language") or "en", "nt_err_file_big", "{name} is too large to send here.", name=f.name) for f in big]
    return [f for f in files if f not in big][:10], "\n".join([text[:3400 if channel == "telegram" else 1500], *notes]) if notes else text


async def _discord(title: str, text: str, files: list | None = None) -> None:
    url = get_secret("notify_discord_webhook") or ""
    if not url.startswith(("https://discord.com/api/webhooks/", "https://discordapp.com/api/webhooks/",
                           "https://ptb.discord.com/api/webhooks/", "https://canary.discord.com/api/webhooks/")):
        raise NotifyError("save a Discord webhook URL (Server settings > Integrations > Webhooks)")
    files, text = _sendable("discord", files or [], text)
    body = {"username": "AI IQ 300", "content": f"**{title[:200]}**\n{text[:1800]}", "allowed_mentions": {"parse": []}}
    async with httpx.AsyncClient(timeout=120 if files else 20) as c:
        r = await (c.post(url, data={"payload_json": json.dumps(body)}, files={f"files[{i}]": (f.name, f.read_bytes()) for i, f in enumerate(files)})
                   if files else c.post(url, json=body))
    if r.status_code >= 300:
        raise NotifyError(f"Discord {r.status_code}: {r.text[:200]}")


async def _telegram(title: str, text: str, files: list | None = None) -> None:
    token = get_secret("notify_telegram_token") or ""
    chat = str(config()["telegram"].get("chat_id") or "").strip()
    if not token or not chat:
        raise NotifyError("save the Telegram bot token (from @BotFather) and your chat id")
    files, text = _sendable("telegram", files or [], text)
    async with httpx.AsyncClient(timeout=120 if files else 20) as c:
        r = await c.post(f"https://api.telegram.org/bot{token}/sendMessage",
                         json={"chat_id": chat, "text": f"{title[:200]}\n{text[:3800]}", "disable_web_page_preview": True})
        for f in [None, *files]:
            if f is not None:
                r = await c.post(f"https://api.telegram.org/bot{token}/sendDocument", data={"chat_id": chat}, files={"document": (f.name, f.read_bytes())})
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            if not data.get("ok"):
                raise NotifyError(f"Telegram: {data.get('description') or r.status_code}")


async def telegram_chat_ids() -> list[dict]:
    """Chats that wrote to the bot lately (getUpdates), so the user can pick the chat id after sending /start."""
    token = get_secret("notify_telegram_token") or ""
    if not token:
        raise NotifyError("save the bot token first")
    from .workflows import inbox
    if inbox.STATE.get("telegram") == "on":  # a workflow reads the bot's messages: getUpdates would compete
        return list(inbox.TG_CHATS.values())
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.get(f"https://api.telegram.org/bot{token}/getUpdates")
    data = r.json()
    if not data.get("ok"):
        raise NotifyError(f"Telegram: {data.get('description') or r.status_code}")
    seen: dict[str, dict] = {}
    for u in data.get("result") or []:
        chat = ((u.get("message") or u.get("channel_post") or {}).get("chat")) or {}
        if chat.get("id") is not None:
            seen[str(chat["id"])] = {"id": str(chat["id"]), "name": chat.get("title") or " ".join(
                x for x in (chat.get("first_name"), chat.get("last_name")) if x) or chat.get("username") or ""}
    return list(seen.values())


# ---------- SMS ----------
def _digits(num: str) -> str:
    return "".join(ch for ch in num if ch.isdigit())


def _tr_number(num: str) -> str:
    """Turkish gateways take 90XXXXXXXXXX (no +); a 05xx / 5xx number gets the country code."""
    d = _digits(num)
    if d.startswith("0") and len(d) == 11:
        d = "9" + d
    elif len(d) == 10 and d.startswith("5"):
        d = "90" + d
    return d


def _e164(num: str) -> str:
    """+<country><number>. A number written without a country code in the Turkish way (0532..., 532...) gets +90;
    00<country>... becomes +<country>...; anything else is taken as already starting with its country code."""
    n, d = num.strip(), _digits(num)
    if n.startswith("+"):
        return "+" + d
    if d.startswith("00"):
        return "+" + d[2:]
    if (d.startswith("0") and len(d) == 11) or (len(d) == 10 and d.startswith("5")):
        return "+" + _tr_number(d)
    return "+" + d


async def _sms(title: str, text: str) -> None:
    c = config()["sms"]
    prov = str(c.get("provider") or "")
    if prov not in SMS_PROVIDERS:
        raise NotifyError("choose an SMS provider")
    numbers = [x.strip() for x in str(c.get("to") or "").replace(";", ",").split(",") if x.strip()]
    if not numbers:
        raise NotifyError("give the phone number to send to")
    key, secret = get_secret("notify_sms_key") or "", get_secret("notify_sms_secret") or ""
    sender, base = str(c.get("from") or "").strip(), str(c.get("base") or "").strip()
    if not key or (SMS_PROVIDERS[prov]["secret"] and not secret):
        raise NotifyError(f"save the {SMS_PROVIDERS[prov]['name']} credentials (Settings > Notifications > SMS)")
    msg = f"{title}: {text}"[:600] if text else title[:600]
    async with httpx.AsyncClient(timeout=25) as cl:
        for num in numbers:
            await _sms_one(cl, prov, num, msg, key, secret, sender, base)


async def _sms_one(cl: httpx.AsyncClient, prov: str, num: str, msg: str, key: str, secret: str, sender: str,
                   base: str) -> None:
    def fail(r: httpx.Response, ok: bool) -> None:
        if not ok:
            raise NotifyError(f"{SMS_PROVIDERS[prov]['name']} {r.status_code}: {r.text[:240]}")

    if prov == "netgsm":
        xml = ('<?xml version="1.0" encoding="UTF-8"?><mainbody><header><company dil="TR">Netgsm</company>'
               f"<usercode>{escape(key)}</usercode><password>{escape(secret)}</password><type>1:n</type>"
               f"<msgheader>{escape(sender)}</msgheader></header><body><msg><![CDATA[{msg}]]></msg>"
               f"<no>{_tr_number(num)}</no></body></mainbody>")
        r = await cl.post("https://api.netgsm.com.tr/sms/send/xml", content=xml.encode("utf-8"),
                          headers={"Content-Type": "application/xml"})
        fail(r, r.status_code < 300 and r.text.strip()[:2] in ("00", "01", "02"))
    elif prov == "iletimerkezi":
        body = {"request": {"authentication": {"key": key, "hash": secret}, "order": {
            "sender": sender, "iys": "0", "message": {"text": msg, "receipents": {"number": [_tr_number(num)]}}}}}
        r = await cl.post("https://api.iletimerkezi.com/v1/send-sms/json", json=body)
        try:
            code = int(((r.json().get("response") or {}).get("status") or {}).get("code") or 0)
        except ValueError:
            code = 0
        fail(r, code == 200)
    elif prov == "verimor":
        r = await cl.post("https://sms.verimor.com.tr/v2/send.json", json={
            "username": key, "password": secret, "source_addr": sender,
            "messages": [{"msg": msg, "dest": _tr_number(num)}]})
        fail(r, r.status_code == 200)
    elif prov == "mutlucell":
        xml = (f'<?xml version="1.0" encoding="UTF-8"?><smspack ka="{escape(key)}" pwd="{escape(secret)}" '
               f'org="{escape(sender)}" charset="turkish"><mesaj><metin>{escape(msg)}</metin>'
               f"<nums>{_tr_number(num)}</nums></mesaj></smspack>")
        r = await cl.post("https://smsgw.mutlucell.com/smsgw-ws/sndblkex", content=xml.encode("utf-8"),
                          headers={"Content-Type": "text/xml; charset=UTF-8"})
        fail(r, r.status_code == 200 and r.text.strip().startswith("$"))
    elif prov == "twilio":
        r = await cl.post(f"https://api.twilio.com/2010-04-01/Accounts/{key}/Messages.json", auth=(key, secret),
                          data={"To": _e164(num), "From": sender, "Body": msg})
        fail(r, r.status_code in (200, 201))
    elif prov == "vonage":
        r = await cl.post("https://rest.nexmo.com/sms/json", data={
            "api_key": key, "api_secret": secret, "from": sender or "AIIQ300", "to": _digits(num), "text": msg, "type": "unicode"})
        msgs = (r.json().get("messages") or [{}]) if r.status_code == 200 else [{}]
        fail(r, str(msgs[0].get("status")) == "0")
    elif prov == "plivo":
        r = await cl.post(f"https://api.plivo.com/v1/Account/{key}/Message/", auth=(key, secret),
                          json={"src": sender, "dst": _digits(num), "text": msg})
        fail(r, r.status_code in (200, 202))
    elif prov == "messagebird":
        r = await cl.post("https://rest.messagebird.com/messages", headers={"Authorization": f"AccessKey {key}"},
                          json={"originator": sender or "AIIQ300", "recipients": [_digits(num)], "body": msg})
        fail(r, r.status_code in (200, 201))
    elif prov == "infobip":
        host = base.removeprefix("https://").strip("/")
        if not host.endswith(".api.infobip.com"):
            raise NotifyError("give the Infobip base URL (xxxx.api.infobip.com)")
        r = await cl.post(f"https://{host}/sms/2/text/advanced", headers={"Authorization": f"App {key}"},
                          json={"messages": [{"destinations": [{"to": _digits(num)}], "from": sender, "text": msg}]})
        fail(r, r.status_code == 200)
    elif prov == "sinch":
        region = (base or "us").lower() if (base or "us").lower() in ("us", "eu", "au", "br", "ca") else "us"
        r = await cl.post(f"https://{region}.sms.api.sinch.com/xms/v1/{key}/batches",
                          headers={"Authorization": f"Bearer {secret}"},
                          json={"from": sender, "to": [_digits(num)], "body": msg})
        fail(r, r.status_code in (200, 201))
    elif prov == "telnyx":
        r = await cl.post("https://api.telnyx.com/v2/messages", headers={"Authorization": f"Bearer {key}"},
                          json={"from": sender, "to": _e164(num), "text": msg})
        fail(r, r.status_code in (200, 202))
    elif prov == "clicksend":
        r = await cl.post("https://rest.clicksend.com/v3/sms/send", auth=(key, secret), json={
            "messages": [{"source": "aiiq300", "from": sender or None, "body": msg, "to": _e164(num)}]})
        fail(r, r.status_code == 200 and (r.json().get("response_code") == "SUCCESS"))


# ---------- sending ----------
async def send(title: str, text: str = "", channels: list[str] | None = None, url: str = "/", test: bool = False,
               files: list | None = None, actions: list[tuple[str, str]] | None = None) -> dict:
    """Send to the given channels (default: all that are switched on). A switched-off channel sends nothing, also
    when it is asked for by name; only the test button tries one as it is. Returns {channel: "ok" | "off" | error text};
    one failing channel never stops the others. files go along on Discord and Telegram; actions are buttons
    [(text, page address)] on the desktop and on phones."""
    on = on_channels()
    wanted = [c for c in (channels if channels is not None else on) if c in CHANNELS]
    chosen = wanted if test else [c for c in wanted if c in on]
    out: dict[str, str] = {c: "off" for c in wanted if c not in chosen}

    async def one(ch: str) -> None:
        try:
            if ch == "desktop":
                await asyncio.to_thread(_desktop, title, text, url, actions)
            elif ch == "push":
                await asyncio.to_thread(_push, title, text, url, actions)
            elif ch == "discord":
                await _discord(title, text, files)
            elif ch == "telegram":
                await _telegram(title, text, files)
            elif ch == "sms":
                await _sms(title, text)
            out[ch] = "ok"
        except NotifyError as e:
            out[ch] = str(e)
        except Exception as e:  # noqa: BLE001
            log.warning("notify %s: %s", ch, e)
            out[ch] = f"{type(e).__name__}: {str(e)[:200]}"
    await asyncio.gather(*(one(c) for c in chosen))
    from .config import redact
    return {k: (v if v == "ok" else redact(v)) for k, v in out.items()}


def _fire(title: str, text: str, channels: list[str] | None = None, url: str = "/", actions: list[tuple[str, str]] | None = None) -> None:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    task = loop.create_task(send(title, text, channels, url, actions=actions))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)


_TASKS: set = set()


# ---------- per-chat "notify me when a turn ends" (the chat's right panel) ----------
CHAT_FILE = DATA_DIR / "chat_notify.json"
_chat_lock = threading.Lock()


def chat_flags() -> dict[str, bool]:
    try:
        d = json.loads(CHAT_FILE.read_text(encoding="utf-8"))
        return {k: True for k, v in d.items() if v} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def set_chat_flag(sid: str, on: bool) -> dict[str, bool]:
    with _chat_lock:
        d = {k: True for k, v in read_to_save(CHAT_FILE).items() if v}
        if on:
            d[sid] = True
        else:
            d.pop(sid, None)
        CHAT_FILE.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(CHAT_FILE, json.dumps(d))
        return d


def chat_turn_finished(session: dict, status: str, text: str) -> None:
    """A chat finished a turn: told when its bell is on, or when every chat is asked for (Settings > Notifications) and
    nobody is looking at the app."""
    sid = str(session.get("id") or "")
    if not sid or status == "cancelled" or not (chat_flags().get(sid) or (wants("chat_done") and not LOOKING)):
        return
    from .agents.checks import ui_text
    lang = load_settings().get("language") or "en"
    title = str(session.get("title") or "").strip() or ui_text(lang, "nt_chat", "Chat")
    head = ("✓ " if status == "ok" else "⚠ ") + title[:100]
    body = " ".join(str(text or "").split())[:240] or (
        ui_text(lang, "nt_turn_ok", "The answer is ready.") if status == "ok"
        else ui_text(lang, "nt_turn_bad", "The task did not finish."))
    _fire(head, body, url=chat_link(sid))  # the page opens this chat and marks the finished answer


def chat_link(sid: str) -> str:
    """A task of the office opens there, any other in its chat."""
    from . import office_team
    task = office_team.of_session(sid)
    return f"/#office=task:{task['id']}" if task else f"/#chat={sid}"


def approval_waiting(card: dict) -> None:
    """A task or a workflow waits for the user's yes, and no app window is in view."""
    if LOOKING or not wants("approval"):
        return
    from .agents.checks import ui_text
    from .agents.orchestrator import RUNS
    rid, op = str(card.get("run_id") or ""), card.get("op") or {}
    run = RUNS.get(rid)
    sid = run.session.get("id") if run else ""
    from .workflows.engine import workflow_of
    wid = workflow_of(rid)
    _fire("⏳ " + ui_text(load_settings().get("language") or "en", "rc_n_approval", "Waiting for your approval"),
          str(card.get("summary") or op.get("command") or op.get("path") or op.get("tool") or "")[:240],
          url=chat_link(sid) if sid else run_link(wid, rid.removeprefix("wf-")) if wid else "/#workflows")


def wants(event: str) -> bool:
    return event in (config().get("events") or [])


def run_finished(wf: dict, run: dict) -> None:
    """A workflow run ended: an error (or, when asked, a success) goes to the switched-on channels."""
    st = run.get("status")
    url = run_link(wf.get("id") or "", run.get("id") or "")
    made = [f for v in (run.get("nodes") or {}).values() for f in v.get("files") or []]
    if st == "error" and wants("workflow_error"):
        _fire(f"✗ {wf.get('name') or 'Workflow'}", str(run.get("error") or "")[:400], url=url)
    elif st == "ok" and wants("workflow_ok"):
        _fire(f"✓ {wf.get('name') or 'Workflow'}", ", ".join(f.split("/")[-1] for f in made[:4]), url=url,
              actions=run_actions(wf.get("id") or "", run.get("id") or "", made))
