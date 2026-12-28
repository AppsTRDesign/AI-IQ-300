"""Cloud voices with the user's own key: ElevenLabs, OpenAI, Google Cloud Text-to-Speech, Gemini and Azure Speech.

Each one is a card in Settings > Voices (key, test, model, on/off), like the chat providers. A keyed and switched-on
service adds its voices to every voice picker (ids "<service>:<voice>": elevenlabs:21m00Tcm4TlvDq8ikWAM, openai:nova,
google:tr-TR-Chirp3-HD-Achernar, gemini:Kore, azure:tr-TR-EmelNeural). Cloud voices are used only when chosen: the
automatic fallback order never spends the user's credits. Keys stay in secrets.json and travel only in headers.

ElevenLabs goes further: its live model list, the shared Voice Library (search, listen, add to the account), Instant
Voice Cloning of a clone-studio clip, removing an own voice, and the account's real character balance. The other
services publish no balance through their keys, so every successful request is written to a small usage ledger
(data/voice_cloud_usage.json: characters and requests per month and day) that the balance view shows next to the
service's free tier."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import re
import threading
import time
from datetime import datetime, timezone
from html import escape

import numpy as np

from ..config import DATA_DIR, get_secret, load_settings

# langs: the languages a multilingual voice speaks (its voices are listed under each); a per-locale service has none
MULTI = ["tr", "en", "de", "fr", "es", "it", "pt", "ru", "ar", "nl", "pl", "sv", "da", "fi", "no", "cs", "ro", "el",
         "hu", "bg", "hr", "sk", "uk", "hi", "ja", "ko", "zh", "id", "ms", "vi", "az", "he", "fa"]
CLOUD: dict[str, dict] = {
    "elevenlabs": {"name": "ElevenLabs", "secret": "elevenlabs_api_key", "multi": True,
                   "models": ["eleven_multilingual_v2", "eleven_flash_v2_5", "eleven_turbo_v2_5", "eleven_v3"]},
    "openai": {"name": "OpenAI TTS", "secret": "openai_api_key", "multi": True,
               "models": ["gpt-4o-mini-tts", "tts-1-hd", "tts-1"]},
    "google": {"name": "Google Cloud TTS", "secret": "google_tts_api_key", "multi": False, "models": []},
    "gemini": {"name": "Gemini TTS", "secret": "gemini_api_key", "multi": True,
               "models": ["gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"]},
    "azure": {"name": "Azure Speech", "secret": "azure_speech_key", "multi": False, "models": []},
}
OPENAI_VOICES = {"alloy": "female", "ash": "male", "ballad": "male", "coral": "female", "echo": "male",
                 "fable": "male", "nova": "female", "onyx": "male", "sage": "female", "shimmer": "female",
                 "verse": "male", "marin": "female", "cedar": "male"}
OPENAI_NEW = {"ballad", "verse", "marin", "cedar"}  # only gpt-4o-mini-tts speaks with these
GEMINI_VOICES = {"Zephyr": "female", "Puck": "male", "Charon": "male", "Kore": "female", "Fenrir": "male",
                 "Leda": "female", "Orus": "male", "Aoede": "female", "Callirrhoe": "female", "Autonoe": "female",
                 "Enceladus": "male", "Iapetus": "male", "Umbriel": "male", "Algieba": "male", "Despina": "female",
                 "Erinome": "female", "Algenib": "male", "Rasalgethi": "male", "Laomedeia": "female",
                 "Achernar": "female", "Alnilam": "male", "Schedar": "male", "Gacrux": "female",
                 "Pulcherrima": "female", "Achird": "male", "Zubenelgenubi": "male", "Vindemiatrix": "female",
                 "Sadachbia": "male", "Sadaltager": "male", "Sulafat": "female"}
TIMEOUT = 60
_LIST: dict[str, tuple[float, str, list[dict]]] = {}  # service -> (time, key fingerprint, raw voices)
ERRORS: dict[str, str] = {}


class CloudError(Exception):
    pass


def conf() -> dict:
    return {"disabled": [], "models": {}, "azure_region": "", **(load_settings().get("voice_cloud") or {})}


def key_of(sid: str) -> str:
    return get_secret(CLOUD[sid]["secret"]) or ""


_MODELS: dict[str, tuple[float, list[str]]] = {}  # service -> (time, models found on the account)
MODEL_INFO: dict[str, dict[str, dict]] = {}  # service -> model -> {name, langs, max_chars} where the service tells it
# Models that act out emotion: audio tags ([laughs], [whispers] ...) for ElevenLabs v3/v4, spoken style directions
# for Gemini and gpt-4o-mini-tts. The voice studio shows its emotion controls for these.
EXPRESSIVE = re.compile(r"eleven_v[34]|gemini-.*tts|gpt-4o-mini-tts|gpt-.*tts")


def model_of(sid: str) -> str:
    models = CLOUD[sid]["models"]
    chosen = (conf().get("models") or {}).get(sid) or ""
    live = (_MODELS.get(sid) or (0, []))[1]
    return chosen if chosen in models or chosen in live else (models[0] if models else "")


ELEVEN_FORMATS = ("mp3_44100_128", "mp3_44100_192", "mp3_22050_32")
ELEVEN_LANG_MODELS = re.compile(r"_v2_5|_v3|_v4")  # models that take language_code


def eleven_overrides(model: str, vs: dict) -> tuple[dict, dict, str]:
    """The user's ElevenLabs voice settings (Settings > Voices) over the emotion-driven ones. None = automatic."""
    es = conf().get("eleven") or {}
    vs = dict(vs)

    def num(k, lo=0.0, hi=1.0):
        v = es.get(k)
        try:
            return None if v is None or v == "" else max(lo, min(hi, float(v)))
        except (TypeError, ValueError):
            return None
    stab = num("stability")
    if stab is not None:
        vs["stability"] = min((0.0, 0.5, 1.0), key=lambda x: abs(x - stab)) if model.startswith("eleven_v3") else round(stab, 2)
    if not model.startswith("eleven_v3"):
        sim = num("similarity")
        if sim is not None:
            vs["similarity_boost"] = round(sim, 2)
    if not re.match(r"eleven_v[34]", model):
        style = num("style")
        if style is not None:
            vs["style"] = round(style, 2)
        if es.get("boost") is not None:
            vs["use_speaker_boost"] = bool(es.get("boost"))
    extra = {}
    lang = str(es.get("lang") or "").strip().lower()
    if re.fullmatch(r"[a-z]{2,3}", lang) and ELEVEN_LANG_MODELS.search(model):
        extra["language_code"] = lang
    fmt = es.get("format") if es.get("format") in ELEVEN_FORMATS else "mp3_44100_128"
    return vs, extra, fmt


def region() -> str:
    r = str(conf().get("azure_region") or "").strip().lower()
    return r if re.fullmatch(r"[a-z0-9]{2,30}", r) else ""


def ready(sid: str) -> bool:
    return bool(key_of(sid)) and (sid != "azure" or bool(region()))


def active() -> list[str]:
    off = set(conf().get("disabled") or [])
    return [s for s in CLOUD if s not in off and ready(s)]


def voice_ok(vid: str) -> bool:
    sid, _, name = vid.partition(":")
    return sid in CLOUD and bool(re.fullmatch(r"[\w.@#' -]{1,100}", name)) and name.strip() == name


def _client():
    import httpx
    return httpx.AsyncClient(timeout=httpx.Timeout(TIMEOUT, connect=10))


def _err(sid: str, r) -> CloudError:
    """A short reason from the service's error body (never the key)."""
    msg = ""
    try:
        d = r.json()
        d = d[0] if isinstance(d, list) and d else d
        for k in ("detail", "error", "message"):
            v = d.get(k) if isinstance(d, dict) else None
            msg = (v.get("message") or v.get("status") or "") if isinstance(v, dict) else str(v or "")
            if msg:
                break
    except Exception:  # noqa: BLE001
        pass
    msg = msg or r.text
    return CloudError(f"{CLOUD[sid]['name']}: HTTP {r.status_code} {str(msg)[:240]}")


def _azure_base() -> str:
    return f"https://{region()}.tts.speech.microsoft.com/cognitiveservices"


# ------------------------------------------------------------------ voice lists
async def _raw(sid: str) -> list[dict]:
    """The service's own voices as {name, label, gender, locale, quality}."""
    key = key_of(sid)
    if sid == "openai":
        new = model_of("openai") == "gpt-4o-mini-tts"
        return [{"name": n, "label": n.capitalize(), "gender": g, "quality": "high"}
                for n, g in OPENAI_VOICES.items() if new or n not in OPENAI_NEW]
    if sid == "gemini":
        return [{"name": n, "label": n, "gender": g, "quality": "studio"} for n, g in GEMINI_VOICES.items()]
    async with _client() as c:
        if sid == "elevenlabs":
            out, token = [], ""
            for _ in range(12):  # 100 a page; an account rarely has more than a few hundred
                params = {"page_size": "100", **({"next_page_token": token} if token else {})}
                r = await c.get(f"{ELEVEN}/v2/voices", params=params, headers={"xi-api-key": key})
                if r.status_code != 200:
                    raise _err(sid, r)
                d = r.json()
                for v in d.get("voices") or []:
                    if isinstance(v.get("voice_id"), str):
                        out.append(_eleven_voice(v))
                nxt = d.get("next_page_token") or ""
                if not d.get("has_more") or not nxt or nxt == token:
                    break
                token = nxt
            return out
        if sid == "google":
            r = await c.get("https://texttospeech.googleapis.com/v1/voices", headers={"X-Goog-Api-Key": key})
            if r.status_code != 200:
                raise _err(sid, r)
            out = []
            for v in r.json().get("voices") or []:
                n = v.get("name") or ""
                q = "studio" if re.search(r"Chirp|Studio", n) else "high" if re.search(r"Neural2|Wavenet|Journey", n) \
                    else "standard"
                out.append({"name": n, "label": re.sub(r"^[a-z]{2,3}-[A-Z]{2}-", "", n).replace("-", " "),
                            "gender": str(v.get("ssmlGender") or "").lower(), "locale": (v.get("languageCodes") or [""])[0],
                            "quality": q})
            return out
        if sid == "azure":
            r = await c.get(f"{_azure_base()}/voices/list", headers={"Ocp-Apim-Subscription-Key": key})
            if r.status_code != 200:
                raise _err(sid, r)
            return [{"name": v["ShortName"], "label": v.get("DisplayName") or v["ShortName"],
                     "gender": str(v.get("Gender") or "").lower(), "locale": v.get("Locale") or "",
                     "quality": "studio" if "HD" in v["ShortName"] else "high"} for v in r.json()]
    return []


LIST_FILE = DATA_DIR / "voice_cloud_lists.json"  # the last lists, so the first picker after a start opens at once
_SEEDED: set[str] = set()
_BG: set = set()


def _fp(sid: str) -> str:
    return f"{hashlib.sha256(key_of(sid).encode()).hexdigest()[:12]}:{region()}:{model_of(sid)}:2"  # 2: the entry's shape


def _disk() -> dict:
    try:
        return json.loads(LIST_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


async def _fetch(sid: str, fp: str) -> list[dict]:
    try:
        raw = await asyncio.wait_for(_raw(sid), 12)
        ERRORS.pop(sid, None)
    except Exception as e:  # noqa: BLE001 - offline, bad key: the other voices still list
        ERRORS[sid] = str(e)[:300] or type(e).__name__
        raw = []
    _LIST[sid] = (time.time(), fp, raw)
    if raw:
        with _ULOCK:
            d = _disk()
            d[sid] = {"fp": fp, "voices": raw}
            try:
                LIST_FILE.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
    return raw


async def _cached(sid: str) -> list[dict]:
    fp = _fp(sid)
    hit = _LIST.get(sid)
    if hit and hit[1] == fp and time.time() - hit[0] < (3600 if hit[2] else 300):
        return hit[2]
    if sid not in _SEEDED:  # first ask since the start: the saved list now, a fresh one in the background
        _SEEDED.add(sid)
        saved = _disk().get(sid) or {}
        if saved.get("fp") == fp and saved.get("voices"):
            _LIST[sid] = (time.time(), fp, saved["voices"])
            task = asyncio.create_task(_fetch(sid, fp))
            _BG.add(task)
            task.add_done_callback(_BG.discard)
            return saved["voices"]
    return await _fetch(sid, fp)


async def voices(lang: str = "") -> list[dict]:
    """Picker entries of every keyed, switched-on cloud service."""
    sids = active()
    lists = await asyncio.gather(*(_cached(s) for s in sids))
    out: list[dict] = []
    for sid, raw in zip(sids, lists):
        multi = CLOUD[sid]["multi"]
        for v in raw:
            loc = v.get("locale") or ""
            code = loc.split("-")[0].lower() if loc else (lang or "tr")
            if lang and (lang not in MULTI if multi else code != lang):
                continue
            out.append({"id": f"{sid}:{v['name']}", "engine": sid, "name": v["label"], "lang": code,
                        "locale": loc or "multilingual", "country": loc.split("-")[-1] if loc else "",
                        "gender": v["gender"] if v["gender"] in ("female", "male") else "unknown",
                        "quality": v["quality"], "offline": False, "installed": True, "cloud": True, "speed": "fast",
                        **({"langs": MULTI} if multi else {}), **({"own": True} if v.get("own") else {}),
                        **{k: v[k] for k in ("source", "original", "preview", "category", "accent", "age", "use_case", "desc") if v.get(k)}})
    return out


# ------------------------------------------------------------------ ElevenLabs: library, cloning, models
ELEVEN = "https://api.elevenlabs.io"


def _txt(v, n: int = 120) -> str:
    return re.sub(r"[\x00-\x1f\x7f]", "", v).strip()[:n] if isinstance(v, str) else ""


def _https(v) -> str:
    return v if isinstance(v, str) and v.startswith("https://") and len(v) < 600 else ""


def _eleven_voice(v: dict) -> dict:
    """An account voice of /v2/voices as a raw entry. source: "made" (the user's own clone or design), "library" (a
    community voice added to the account; it was shown as the user's clone, because its category is "professional"
    too), "builtin" (ElevenLabs' standard voices)."""
    lab = v.get("labels") or {}
    share = v.get("sharing") if isinstance(v.get("sharing"), dict) else {}
    g = _txt(lab.get("gender"), 20).lower()
    cat = _txt(v.get("category"), 20)
    copied = v.get("is_owner") is False or str(share.get("status") or "").startswith("copied")
    source = "library" if copied and cat != "premade" else "made" if cat in ("cloned", "generated", "professional") else "builtin"
    return {"name": v["voice_id"], "label": _txt(v.get("name"), 80) or v["voice_id"],
            "gender": g if g in ("female", "male") else "unknown", "quality": "studio",
            "own": source == "made", "source": source, "category": cat,
            "original": _txt(share.get("original_voice_id"), 80) if source == "library" else "",
            "preview": _https(v.get("preview_url")), "accent": _txt(lab.get("accent"), 40),
            "age": _txt(lab.get("age"), 20).lower().replace(" ", "_"),
            "use_case": _txt(lab.get("use_case") or lab.get("use case"), 40), "desc": _txt(v.get("description"), 200)}


def _eleven_code(r) -> str:
    """A short, stable reason for the UI from an ElevenLabs refusal."""
    detail = (r.text or "")[:2000]
    if r.status_code in (401, 403) and not re.search(r"voice_limit|subscription|plan|tier|instant_voice", detail, re.I):
        return "key_rejected" if "missing_permissions" not in detail else "missing_permissions"
    if r.status_code == 429:
        return "rate_limit"
    if re.search(r"voice_limit|limit_reached|maximum", detail, re.I):
        return "voice_limit"
    if re.search(r"free|subscription|plan|tier|can_not_use_instant_voice_cloning", detail, re.I):
        return "plan_required"
    return "failed"


class ElevenError(CloudError):
    def __init__(self, code: str, msg: str = ""):
        super().__init__(msg or code)
        self.code = code


def _eleven_key() -> str:
    key = key_of("elevenlabs")
    if not key:
        raise ElevenError("not_configured", "ElevenLabs: no API key (Settings > Voices > Cloud voices)")
    return key


def _forget_voices() -> None:
    _LIST.pop("elevenlabs", None)


ELEVEN_USE_CASES = ["conversational", "narrative_story", "characters_animation", "social_media",
                    "informative_educational", "advertisement", "entertainment_tv"]
ELEVEN_SORTS = ["trending", "created_date", "cloned_by_count", "usage_character_count_1y"]


async def eleven_library(search: str = "", language: str = "", gender: str = "", age: str = "", category: str = "",
                         sort: str = "cloned_by_count", page: int = 0, accent: str = "", use_case: str = "",
                         featured: bool = False, free_only: bool = False) -> dict:
    """The ElevenLabs Voice Library (community and professional voices), filtered and paged by ElevenLabs, with its
    total count: the same search as ElevenLabs' own Explore tab (language, accent, use case, gender, age, sort)."""
    key = _eleven_key()
    params: dict = {"page_size": "60", "page": str(max(0, min(int(page), 200)))}
    for k, v in (("search", search[:80]), ("language", language), ("gender", gender), ("age", age),
                 ("category", category), ("accent", accent), ("sort", sort if sort in ELEVEN_SORTS else "")):
        if v and re.fullmatch(r"[\w .'-]{1,80}", v):
            params[k] = v
    if use_case in ELEVEN_USE_CASES:
        params["use_cases"] = use_case
    if featured:
        params["featured"] = "true"
    async with _client() as c:
        r = await c.get(f"{ELEVEN}/v1/shared-voices", params=params, headers={"xi-api-key": key})
    if r.status_code != 200:
        raise ElevenError(_eleven_code(r), str(_err("elevenlabs", r)))
    d = r.json()
    out = []
    for v in d.get("voices") or []:
        if not (isinstance(v.get("voice_id"), str) and isinstance(v.get("public_owner_id"), str)):
            continue
        g = _txt(v.get("gender"), 20).lower()
        free = v.get("free_users_allowed") is not False
        if free_only and not free:
            continue
        langs = sorted({_txt(x.get("language"), 10) for x in v.get("verified_languages") or [] if isinstance(x, dict)} - {""})
        models = sorted({_txt(x.get("model_id"), 40) for x in v.get("verified_languages") or [] if isinstance(x, dict)} - {""})
        out.append({"id": v["voice_id"], "owner": v["public_owner_id"], "name": _txt(v.get("name"), 80) or v["voice_id"],
                    "gender": g if g in ("female", "male", "neutral") else "", "age": _txt(v.get("age"), 20).lower(),
                    "accent": _txt(v.get("accent"), 40), "language": _txt(v.get("language"), 20).lower(),
                    "locale": _txt(v.get("locale"), 12), "use_case": _txt(v.get("use_case"), 40),
                    "descriptive": _txt(v.get("descriptive"), 40), "category": _txt(v.get("category"), 20),
                    "desc": _txt(v.get("description"), 200), "preview": _https(v.get("preview_url")),
                    "free": free, "uses": int(v.get("cloned_by_count") or 0),
                    "chars_1y": int(v.get("usage_character_count_1y") or 0), "featured": bool(v.get("featured")),
                    "rate": v.get("rate") if isinstance(v.get("rate"), (int, float)) else None,
                    "notice_days": v.get("notice_period") if isinstance(v.get("notice_period"), int) else None,
                    "date": int(v.get("date_unix") or 0), "langs": langs, "models": models})
    return {"voices": out, "has_more": bool(d.get("has_more")), "total": int(d.get("total_count") or 0)}


async def eleven_add(owner: str, voice_id: str, name: str) -> dict:
    """A library voice joins the account once; then text-to-speech (and every picker) can use it. One that is there
    already is not added again (each copy takes a voice slot)."""
    key = _eleven_key()
    for v in await _cached("elevenlabs"):
        if voice_id in (v["name"], v.get("original")):
            return {"id": v["name"], "voice": f"elevenlabs:{v['name']}", "there": True}
    async with _client() as c:
        r = await c.post(f"{ELEVEN}/v1/voices/add/{owner}/{voice_id}", headers={"xi-api-key": key},
                         json={"new_name": name[:80] or voice_id})
    if r.status_code != 200:
        raise ElevenError(_eleven_code(r), str(_err("elevenlabs", r)))
    vid = (r.json() or {}).get("voice_id")
    if not isinstance(vid, str):
        raise ElevenError("failed")
    _forget_voices()
    return {"id": vid, "voice": f"elevenlabs:{vid}"}


async def eleven_clone(name: str, wav: bytes, denoise: bool = True, description: str = "") -> dict:
    """Instant Voice Cloning: a clean reference clip becomes a voice in the user's own ElevenLabs account."""
    key = _eleven_key()
    data = {"name": name[:80], "description": (description or "AI IQ 300 clone studio voice")[:200],
            "remove_background_noise": "true" if denoise else "false"}
    async with _client() as c:
        r = await c.post(f"{ELEVEN}/v1/voices/add", headers={"xi-api-key": key}, data=data,
                         files={"files": (f"{name[:40] or 'voice'}.wav", wav, "audio/wav")})
    if r.status_code != 200:
        raise ElevenError(_eleven_code(r), str(_err("elevenlabs", r)))
    vid = (r.json() or {}).get("voice_id")
    if not isinstance(vid, str):
        raise ElevenError("failed")
    _forget_voices()
    return {"id": vid, "voice": f"elevenlabs:{vid}"}


async def eleven_delete(voice_id: str) -> None:
    """Removes a voice the user added or cloned from the ElevenLabs account (frees its slot)."""
    key = _eleven_key()
    async with _client() as c:
        r = await c.delete(f"{ELEVEN}/v1/voices/{voice_id}", headers={"xi-api-key": key})
    if r.status_code != 200:
        raise ElevenError(_eleven_code(r), str(_err("elevenlabs", r)))
    _forget_voices()


async def live_models(sid: str) -> list[str]:
    """The text-to-speech models this key can use right now (new ones appear without an app update), cached 1 h."""
    hit = _MODELS.get(sid)
    if hit and time.time() - hit[0] < 3600 and hit[1]:
        return hit[1]
    if sid not in ("elevenlabs", "openai", "gemini") or not ready(sid):
        return []
    key = key_of(sid)
    found: list[str] = []
    try:
        async with _client() as c:
            if sid == "elevenlabs":
                r = await c.get(f"{ELEVEN}/v1/models", headers={"xi-api-key": key})
                if r.status_code == 200 and isinstance(r.json(), list):
                    ms = [m for m in r.json() if isinstance(m, dict) and isinstance(m.get("model_id"), str)
                          and m.get("can_do_text_to_speech") and not m.get("is_deprecated")]
                    found = [m["model_id"] for m in ms]
                    MODEL_INFO["elevenlabs"] = {m["model_id"]: {"name": _txt(m.get("name"), 60),
                                                                "langs": len(m.get("languages") or []),
                                                                "max_chars": int(m.get("maximum_text_length_per_request") or
                                                                                 m.get("max_characters_request_subscribed_user") or 0)}
                                                for m in ms}
            elif sid == "openai":
                r = await c.get("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {key}"})
                if r.status_code == 200:
                    found = sorted(m["id"] for m in r.json().get("data") or []
                                   if re.fullmatch(r"gpt-[\w.-]*tts[\w.-]*|tts-1(-hd)?", str(m.get("id") or "")))
            else:
                r = await c.get("https://generativelanguage.googleapis.com/v1beta/models", params={"pageSize": "1000"},
                                headers={"x-goog-api-key": key})
                if r.status_code == 200:
                    found = sorted({str(m.get("name") or "").removeprefix("models/") for m in r.json().get("models") or []
                                    if "tts" in str(m.get("name") or "")
                                    and "generateContent" in (m.get("supportedGenerationMethods") or ["generateContent"])})
    except Exception:  # noqa: BLE001 - offline: the built-in list still works
        found = []
    found = [m for m in found if m]
    _MODELS[sid] = (time.time(), found)
    return found


# ------------------------------------------------------------------ usage ledger + balance
USAGE_FILE = DATA_DIR / "voice_cloud_usage.json"
_ULOCK = threading.Lock()
# Free tiers as the services publish them (characters a month unless noted). Only an estimate: the service itself
# is the judge, and usage from other apps on the same key is not seen here.
FREE = {"google": {"standard": 4_000_000, "wavenet": 4_000_000, "neural2": 1_000_000, "chirp": 1_000_000,
                   "studio": 100_000},
        "azure": {"neural": 500_000}}
BILLING = {"elevenlabs": "https://elevenlabs.io/app/subscription",
           "openai": "https://platform.openai.com/settings/organization/billing/overview",
           "google": "https://console.cloud.google.com/billing",
           "gemini": "https://aistudio.google.com/usage",
           "azure": "https://portal.azure.com/#view/Microsoft_Azure_CostManagement/Menu/~/overview"}


def _tier(sid: str, name: str) -> str:
    if sid == "google":
        n = name.lower()
        return ("chirp" if "chirp" in n else "studio" if "studio" in n else "neural2" if "neural2" in n or "polyglot" in n
                else "wavenet" if "wavenet" in n or "journey" in n else "standard")
    return "neural" if sid == "azure" else "all"


def _load_usage() -> dict:
    try:
        d = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def record(sid: str, name: str, chars: int) -> None:
    """One successful request: characters per month (and per voice tier) and requests per day."""
    now = datetime.now(timezone.utc)
    month, day = now.strftime("%Y-%m"), now.strftime("%Y-%m-%d")
    with _ULOCK:
        d = _load_usage()
        m = d.setdefault("months", {}).setdefault(month, {}).setdefault(sid, {"chars": 0, "requests": 0, "tiers": {}})
        m["chars"] += chars
        m["requests"] += 1
        t = _tier(sid, name)
        m["tiers"][t] = m["tiers"].get(t, 0) + chars
        dd = d.setdefault("days", {}).setdefault(day, {}).setdefault(sid, {"chars": 0, "requests": 0})
        dd["chars"] += chars
        dd["requests"] += 1
        d["months"] = dict(sorted(d["months"].items())[-6:])  # half a year is plenty
        d["days"] = dict(sorted(d["days"].items())[-14:])
        try:
            USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
            tmp = USAGE_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(d), encoding="utf-8")
            tmp.replace(USAGE_FILE)
        except OSError:
            pass


def usage(sid: str) -> dict:
    now = datetime.now(timezone.utc)
    d = _load_usage()
    m = ((d.get("months") or {}).get(now.strftime("%Y-%m")) or {}).get(sid) or {}
    day = ((d.get("days") or {}).get(now.strftime("%Y-%m-%d")) or {}).get(sid) or {}
    return {"month_chars": int(m.get("chars") or 0), "month_requests": int(m.get("requests") or 0),
            "today_chars": int(day.get("chars") or 0), "today_requests": int(day.get("requests") or 0),
            "tiers": m.get("tiers") or {}}


async def _eleven_balance() -> dict:
    async with _client() as c:
        r = await c.get(f"{ELEVEN}/v1/user/subscription", headers={"xi-api-key": key_of("elevenlabs")})
    if r.status_code != 200:
        raise ElevenError(_eleven_code(r), str(_err("elevenlabs", r)))
    s = r.json() or {}
    used, limit = int(s.get("character_count") or 0), int(s.get("character_limit") or 0)
    reset = s.get("next_character_count_reset_unix")
    return {"exact": True, "tier": _txt(s.get("tier"), 40), "status": _txt(s.get("status"), 40),
            "used": used, "limit": limit, "remaining": max(0, limit - used),
            "reset": datetime.fromtimestamp(int(reset), timezone.utc).isoformat() if reset else "",
            "voices_used": s.get("voice_slots_used") if isinstance(s.get("voice_slots_used"), int) else None,
            "voice_limit": s.get("voice_limit") if isinstance(s.get("voice_limit"), int) else None,
            "can_clone": bool(s.get("can_use_instant_voice_cloning")), "unit": "characters"}


async def balance() -> list[dict]:
    """Per keyed service: the real remaining credit where the service tells it (ElevenLabs), otherwise this app's own
    spend this month with the free tier it counts against (an estimate, marked as such)."""
    out = []
    for sid, c in CLOUD.items():
        if sid not in active():  # a service that is switched off is not asked and not listed
            continue
        row = {"id": sid, "name": c["name"], "billing": BILLING[sid], "usage": usage(sid), "exact": False}
        if sid == "elevenlabs":
            try:
                row.update(await asyncio.wait_for(_eleven_balance(), 12))
            except ElevenError as e:
                row["error"] = e.code
            except Exception as e:  # noqa: BLE001 - offline
                row["error"] = str(e)[:200] or type(e).__name__
        elif sid in FREE:
            tiers = row["usage"]["tiers"]
            row["free"] = [{"tier": t, "used": int(tiers.get(t, 0)), "limit": lim,
                            "remaining": max(0, lim - int(tiers.get(t, 0)))} for t, lim in FREE[sid].items()]
        out.append(row)
    return out


# ------------------------------------------------------------------ emotional delivery
# One mood for the whole reading (Settings > Voices or the call) plus the intensity (the emotion slider 0..1), and
# inline cues the user or the AI writes in the text ([laughs], [whispers], [sad] ...). Each service acts them out its
# own way: ElevenLabs v3/v4 read audio tags, Gemini and gpt-4o-mini-tts follow spoken directions, Azure takes SSML
# styles, Google only a pitch/rate nudge. Older models never read a bracket aloud: the cues are removed.
MOODS = ["neutral", "happy", "excited", "calm", "sad", "angry", "surprised", "whisper", "curious", "mysterious",
         "sarcastic", "fearful", "tender", "serious"]
TAG = re.compile(r"\[([a-zA-Z][a-zA-Z ]{1,28})\]\s*")
_ELEVEN_TAGS = {"happy": ("[happily]", "[cheerfully]"), "excited": ("[excited]", "[excitedly]"),
                "calm": ("[calmly]", "[softly]"), "sad": ("[sad]", "[sorrowful]"), "angry": ("[annoyed]", "[angry]"),
                "surprised": ("[surprised]", "[gasps]"), "whisper": ("[whispers]", "[whispers]"),
                "curious": ("[curious]", "[intrigued]"), "mysterious": ("[mysteriously]", "[whispers]"),
                "sarcastic": ("[sarcastic]", "[sarcastically]"), "fearful": ("[nervously]", "[scared]"),
                "tender": ("[warmly]", "[tenderly]"), "serious": ("[seriously]", "[firmly]")}
_DIRECTION = {"happy": "happily, with a smile in the voice", "excited": "with real excitement and energy",
              "calm": "calmly, at an even, relaxed pace", "sad": "sadly, softly and a little slower",
              "angry": "with restrained anger and tension", "surprised": "with genuine surprise",
              "whisper": "in a soft whisper", "curious": "with genuine curiosity",
              "mysterious": "softly, slowly, in a mysterious tone", "sarcastic": "with light irony",
              "fearful": "nervously, a little scared", "tender": "warmly and tenderly",
              "serious": "seriously and firmly"}
_CUE = {"laughs": "with a short natural laugh", "chuckles": "with a soft chuckle", "sighs": "with an audible sigh",
        "gasps": "with a quick surprised gasp", "whispers": "in a whisper", "exhales": "with a slow exhale",
        "pause": "after a short pause", "short pause": "after a short pause", "long pause": "after a long pause",
        "crying": "as if close to tears", "shouting": "loudly, almost shouting"}
_AZURE_STYLE = {"happy": "cheerful", "excited": "excited", "calm": "calm", "sad": "sad", "angry": "angry",
                "surprised": "excited", "whisper": "whispering", "curious": "friendly", "mysterious": "whispering",
                "fearful": "terrified", "tender": "affectionate", "serious": "serious", "sarcastic": "unfriendly"}
_NUDGE = {"happy": (1.5, 1.04), "excited": (2.5, 1.08), "calm": (-0.8, 0.95), "sad": (-2.0, 0.9),
          "angry": (-0.5, 1.05), "surprised": (2.0, 1.03), "whisper": (-1.0, 0.93), "curious": (0.8, 1.0),
          "mysterious": (-1.8, 0.9), "fearful": (1.0, 1.06), "tender": (-0.5, 0.95), "serious": (-1.2, 0.97)}


def tags_supported(sid: str, model: str) -> bool:
    return sid == "elevenlabs" and bool(re.match(r"eleven_v[34]", model))


def strip_tags(text: str) -> str:
    return re.sub(r"\s{2,}", " ", TAG.sub("", text)).strip()


def direction(mood: str, emo: float, text: str) -> str:
    """An English speaking direction for Gemini / gpt-4o-mini-tts from the mood, intensity and inline cues."""
    parts = []
    if mood in _DIRECTION:
        parts.append("Speak " + _DIRECTION[mood] + ".")
    for cue in TAG.findall(text):
        c = cue.strip().lower()
        if c in _CUE:
            parts.append("Say it " + _CUE[c] + ".")
        elif c in _DIRECTION:
            parts.append("Speak " + _DIRECTION[c] + ".")
    if mood and mood != "neutral":
        parts.append("Make the emotion vivid and unmistakable." if emo >= 0.7 else
                     "Let the emotion be clearly heard." if emo >= 0.4 else "Keep the emotion subtle.")
    elif emo >= 0.7:
        parts.append("Read expressively, with lively emotion.")
    elif emo <= 0.25:
        parts.append("Read calmly and evenly.")
    return " ".join(parts)


def eleven_text(text: str, mood: str, emo: float) -> str:
    """v3/v4: the mood's audio tag leads (the stronger one at high intensity) unless the text brings its own."""
    tag = _ELEVEN_TAGS.get(mood, ("", ""))[1 if emo >= 0.65 else 0]
    return f"{tag} {text}" if tag and not TAG.match(text.strip()) else text


# ------------------------------------------------------------------ speech
def _pcm16(data: bytes, sr: int = 24000) -> tuple[np.ndarray, int]:
    return np.frombuffer(data[: len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768.0, sr


async def synth(sid: str, name: str, text: str, opts: dict) -> tuple[np.ndarray, int]:
    """One piece of text -> mono float32 samples; a successful request is written to the usage ledger."""
    out = await _synth(sid, name, text, opts)
    await asyncio.to_thread(record, sid, name, len(text))
    return out


async def _synth(sid: str, name: str, text: str, opts: dict) -> tuple[np.ndarray, int]:
    if sid not in CLOUD:
        raise CloudError(f"unknown cloud voice service {sid}")
    key = key_of(sid)
    if not ready(sid):
        raise CloudError(f"{CLOUD[sid]['name']}: no API key (Settings > Voices > Cloud voices)")
    if sid not in active():  # switched off: no text leaves and no credit is spent, whoever still names its voice
        raise CloudError(f"{CLOUD[sid]['name']} is switched off (Settings > Voices > Cloud voices)")
    rate = max(0.5, min(2.0, float(opts.get("rate") or 1.0)))
    emo = max(0.0, min(1.0, float(opts.get("emotion", 0.5))))
    model = model_of(sid)
    mood = str(opts.get("feel") or "").lower()
    mood = mood if mood in MOODS else ""
    if sid in ("azure", "google"):  # they read no cues: a sentence's own [sad] is its mood
        from .emotion import first_cue
        mood = first_cue(text) or mood
    raw_text, text = text, (text if tags_supported(sid, model) else strip_tags(text))
    if not re.search(r"\w", text):
        raise CloudError("nothing to read")
    pitch_nudge, rate_nudge = _NUDGE.get(mood, (0.0, 1.0))
    from .engines import decode
    async with _client() as c:
        if sid == "elevenlabs":
            if tags_supported(sid, model):
                text = eleven_text(text, mood, emo)
            if model.startswith("eleven_v3"):  # v3 takes only Creative (0) / Natural (0.5) / Robust (1) stability
                vs = {"stability": 0.0 if emo >= 0.7 else 0.5 if emo >= 0.3 else 1.0}
            elif model.startswith("eleven_v4"):  # v4: stability and similarity only
                vs = {"stability": round(0.75 - emo * 0.5, 2), "similarity_boost": 0.75}
            else:
                vs = {"stability": round(0.75 - emo * 0.5, 2), "similarity_boost": 0.8,
                      "style": round(max(0.0, emo - 0.4), 2), "speed": round(max(0.7, min(1.2, rate)), 2)}
            vs, extra, fmt = eleven_overrides(model, vs)
            body = {"text": text, "model_id": model, "voice_settings": vs, **extra}
            url, head = f"{ELEVEN}/v1/text-to-speech/{name}", {"xi-api-key": key}
            r = await c.post(url, params={"output_format": fmt}, headers=head, json=body)
            if r.status_code in (400, 403, 422) and (extra or fmt != "mp3_44100_128"):
                # a plan without the high bitrate, or a model that refuses language_code: retry plainly once
                body = {"text": text, "model_id": model, "voice_settings": vs}
                r = await c.post(url, params={"output_format": "mp3_44100_128"}, headers=head, json=body)
        elif sid == "openai":
            body = {"model": model, "input": text, "voice": name, "response_format": "mp3", "speed": rate}
            how = direction(mood, emo, raw_text)
            if EXPRESSIVE.search(model) and how:  # tts-1 / tts-1-hd take no directions
                body["instructions"] = how
            r = await c.post("https://api.openai.com/v1/audio/speech", headers={"Authorization": f"Bearer {key}"},
                             json=body)
        elif sid == "google":
            loc = "-".join(name.split("-")[:2])
            grate = rate * (1 + (rate_nudge - 1) * emo * 2) if mood else rate
            cfg = {"audioEncoding": "MP3", **({"speakingRate": round(grate, 3)} if abs(grate - 1) > 0.01 else {})}
            if mood and not re.search(r"Chirp|Journey", name):  # these two ignore pitch (and refuse it)
                cfg["pitch"] = round(max(-20.0, min(20.0, pitch_nudge * (0.5 + emo))), 2)
            r = await c.post("https://texttospeech.googleapis.com/v1/text:synthesize", headers={"X-Goog-Api-Key": key},
                             json={"input": {"text": text}, "voice": {"languageCode": loc, "name": name},
                                   "audioConfig": cfg})
            if r.status_code == 200:
                return await asyncio.to_thread(decode, base64.b64decode(r.json()["audioContent"]))
        elif sid == "gemini":
            how = direction(mood, emo, raw_text)
            # Gemini's speech models take the style as words in front of the text ("Say cheerfully: ...")
            prompt = f"{how}\nSay it exactly as written: {text}" if how else text
            body = {"contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": name}}}}}
            r = await c.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                             headers={"x-goog-api-key": key}, json=body)
            if r.status_code == 200:
                parts = ((r.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
                blob = next((p["inlineData"] for p in parts if p.get("inlineData")), None)
                if not blob:
                    raise CloudError("Gemini TTS: no audio in the answer")
                m = re.search(r"rate=(\d+)", blob.get("mimeType") or "")
                return _pcm16(base64.b64decode(blob["data"]), int(m.group(1)) if m else 24000)
        else:  # azure
            loc = "-".join(name.split("-")[:2])
            arate = rate * (1 + (rate_nudge - 1) * emo) if mood else rate
            pct = f"{round((arate - 1) * 100):+d}%"
            pitch = f"{round(pitch_nudge * 4 * emo):+d}%" if mood else "+0%"
            inner = f"<prosody rate='{pct}' pitch='{pitch}'>{escape(text)}</prosody>"
            style = _AZURE_STYLE.get(mood)
            if style:  # voices without this style read it plainly; the prosody nudge still carries the mood
                inner = (f"<mstts:express-as style='{style}' styledegree='{round(0.6 + emo * 1.4, 2)}'>"
                         f"{inner}</mstts:express-as>")
            ssml = (f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
                    f"xmlns:mstts='https://www.w3.org/2001/mstts' xml:lang='{escape(loc)}'>"
                    f"<voice name='{escape(name)}'>{inner}</voice></speak>")
            r = await c.post(f"{_azure_base()}/v1", content=ssml.encode("utf-8"),
                             headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                                      "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3",
                                      "User-Agent": "ai-iq-300"})
        if r.status_code != 200:
            raise _err(sid, r)
        return await asyncio.to_thread(decode, r.content)


async def test(sid: str) -> dict:
    """The key works: the voice list (free) or the model (OpenAI, Gemini) is fetched. Nothing is spoken (no credits)."""
    if sid not in CLOUD:
        raise CloudError("unknown service")
    if not ready(sid):
        return {"ok": False, "error": "azure region missing" if sid == "azure" and key_of(sid) else "API key missing"}
    t0 = time.time()
    key = key_of(sid)
    try:
        async with _client() as c:
            if sid == "openai":
                r = await c.get(f"https://api.openai.com/v1/models/{model_of(sid)}",
                                headers={"Authorization": f"Bearer {key}"})
                if r.status_code != 200:
                    raise _err(sid, r)
            elif sid == "gemini":
                r = await c.get(f"https://generativelanguage.googleapis.com/v1beta/models/{model_of(sid)}",
                                headers={"x-goog-api-key": key})
                if r.status_code != 200:
                    raise _err(sid, r)
        _LIST.pop(sid, None)
        raw = await asyncio.wait_for(_raw(sid), 20)
        ERRORS.pop(sid, None)
    except Exception as e:  # noqa: BLE001
        ERRORS[sid] = str(e)[:300] or type(e).__name__
        return {"ok": False, "error": ERRORS[sid], "ms": int((time.time() - t0) * 1000)}
    tr = sum(1 for v in raw if (v.get("locale") or "tr-").lower().startswith("tr"))
    return {"ok": True, "count": len(raw), "tr": tr, "ms": int((time.time() - t0) * 1000)}


def status() -> list[dict]:
    off = set(conf().get("disabled") or [])
    return [{"id": s, "name": c["name"], "keyed": bool(key_of(s)), "ready": ready(s), "on": s not in off,
             "model": model_of(s), "models": list(dict.fromkeys(c["models"] + (_MODELS.get(s) or (0, []))[1])),
             "error": ERRORS.get(s, "")} for s, c in CLOUD.items()]
