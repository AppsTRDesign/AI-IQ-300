"""Paths and persisted settings. Secrets are stored backend-only and never returned unmasked."""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import threading
import time
from contextvars import ContextVar
from pathlib import Path
from typing import Any

# The language of the tab that sent the current request (X-AIIQ-Lang, set in main.py's middleware): side calls answer
# in it; settings["language"] is only the default (it follows whichever tab saved last).
REQUEST_LANG: ContextVar[str] = ContextVar("aiiq_request_lang", default="")


def ui_lang(settings: dict | None = None) -> str:
    """The requesting tab's language, else the saved one, else English."""
    return REQUEST_LANG.get() or (settings if settings is not None else load_settings()).get("language") or "en"

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("AIIQ_DATA") or ROOT / "data")  # AIIQ_DATA: separate data dir (tests)
# Old layout (before v0.10.3): only read once to move its files into chat/ (see workspace.migrate_layout).
WORKSPACE_DIR = DATA_DIR / "workspace" if os.environ.get("AIIQ_DATA") else ROOT / "workspace"
LANG_DIR = ROOT / "languages"
SKILLS_DIR = ROOT / "skills"
FRONTEND_DIST = ROOT / "frontend" / "dist"
for _d in (DATA_DIR, LANG_DIR, SKILLS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

SETTINGS_FILE = DATA_DIR / "settings.json"
try:  # the single source of the app version (set_version.py writes it everywhere else)
    VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
except OSError:
    VERSION = "0.0.0"
SECRETS_FILE = DATA_DIR / "secrets.json"

# Provider catalog: kind selects the adapter; everything else is user-editable.
# Sections whose defaults live beside the code that uses them, not here:
#   voice_cloud, voice.cloud_on / mood / moods: voice/cloud.py, voice/render.py, voice/emotion.py
#   llamacpp: llm/llamacpp.py (DEFAULTS; internal: the app picks the values itself, Settings does not show them)
#   colibri: llm/colibri.py - remote: remote.py - duet: aiiq_connect.py - mcp_server: mcp_server.py
#   notify: notifier.py, notify_api.py - automation: keepawake.py - app: background.py
#   limits.command_disk_gb: process_manager.py - places: places.py - module_updates: updates.py - callback_base: main.py
DEFAULT_SETTINGS: dict[str, Any] = {
    "language": "tr",
    "permission_mode": "auto",  # ask | auto | full
    "active_model": "",  # empty: the UI picks the first available model
    "vision_model": "",
    "cloud_fallback": False,
    # server_ttl_minutes: servers the agent started (start tool) and left running are stopped this long after the
    # task ends (0 = never).
    # stream_timeout: seconds a cloud model may stay silent mid-answer (also while it writes a tool call) before the
    # request counts as stalled and is retried; first_token_timeout: the wait for the first token (a long prompt is
    # read first); local_stream_timeout: the same for local servers (0 = no limit, CPU models are slow);
    # provider_retries: retries of a stalled/busy request before the task stops (the work done so far is kept).
    "agent": {"max_iterations": 60, "max_debug_attempts": 3, "command_timeout": 300, "server_ttl_minutes": 0,
              "stream_timeout": 300, "first_token_timeout": 300, "local_stream_timeout": 0, "provider_retries": 5,
              # Silence watchdogs of a cloud stream (seconds; Settings > Agent and security > model connection):
              # midcall_stall: a tool call (a file) that stopped mid-way is salvaged
              # and continued; probe_after / probe_first: a silent stream's connection is checked (after / before
              # the first token); probe_cut: a stream that stays silent while the provider answers a new request is
              # continued after this; stall_floor: the lowest stall limit of a steady stream that suddenly stops.
              "midcall_stall": 150, "probe_after": 30, "probe_first": 45, "probe_cut": 90,
              "stall_floor": 90,
              # parallel_tools: independent read/lookup calls of one turn run at the same time; unlimited_*: no step /
              # debug-attempt cap (identical repeated failures still stop the loop).
              "parallel_tools": True, "unlimited_iterations": False, "unlimited_debug": False,
              # split_write_chars: files longer than this are written in parts (0 = never: one call, however large)
              "split_write_chars": 0,
              # prompt_mode: how much the first request carries. "auto" = the lean prompt for local models, small
              # windows and models measured as slow, the full one otherwise; "lean" / "full" force one.
              "prompt_mode": "auto",
              # auto_memory: the model saves lasting rules the user states (remember tool); off = only the user adds them
              "auto_memory": True,
              # Total budget of one task (0 = no limit): tokens sent + received over all its turns, tool calls,
              # minutes. When one is used up the tools close and the model answers with what is done and what is left.
              "max_task_tokens": 5000000, "max_tool_calls": 400, "max_task_minutes": 0,
              # approval_minutes: how long a question waits for the user (0 = until it is answered); auto_resume: a task
              # that the app's end cut off goes on by itself at the next start (agents/auto_resume.py)
              "approval_minutes": 120, "auto_resume": False},
    # RAM / VRAM guard for local models (llm/memguard.py). Under pressure the app frees its own caches, unloads
    # unused models and makes the window of the model in use smaller - the model itself stays loaded. Only with
    # emergency_unload does it unload the model in use as the very last step (the task keeps its checkpoint).
    # low: free memory in percent of the total (kept inside absolute bounds, see memguard.limits).
    # reserve_gb: memory left to the system before a model is loaded (0 = automatic, a tenth of the RAM, 1.5-4 GB).
    # load_check: "block" (a model whose weights do not fit is not loaded) or "warn" (it is loaded with a warning and
    # a small window - the user's choice, for tests on a machine just short of memory).
    "local_guard": {"enabled": True, "spare_core": False, "emergency_unload": False, "low": 12, "reserve_gb": 0,
                    "load_check": "block"},
    # lazy: MCP programs and the local search server's Docker / WSL start with their first use, not with the app
    "performance": {"lazy": True},
    # One pool of local model files for Ollama, LM Studio, llama.cpp and Colibri (llm/localpool.py); folders: more places
    # with .gguf files the user names.
    "model_pool": {"enabled": True, "folders": []},
    # H2: the recommended local profile (Settings > Providers > Ollama, one button): a window pinned per model at its first use (a changed num_ctx reloads the model).
    "local_profile": {"applied": False, "fixed_ctx": False},
    # Browser agent (browser_* tools): a real, visible Chromium window with its own lasting profile, so sign-ins
    # the user makes in it stay for later tasks. channel: "" (bundled Chromium), "chrome" or "msedge".
    "browser": {"visible": True, "channel": "", "dismiss_popups": True, "engine": "auto"},
    # command_disk_gb: a command that writes more than this to the disk is stopped (process_manager.disk_limits)
    "limits": {"command_disk_gb": 20},
    "allowed_origins": ["http://127.0.0.1:8300", "http://localhost:8300", "http://localhost:5173", "http://127.0.0.1:5173"],
    # compress_threshold: the only rule for where older messages begin to be summarized, for every model.
    "context": {"compress_threshold": 80, "num_ctx": {}, "keep_recent": 6},
    # Web research: IDs the search APIs need besides their keys (keys live in secrets.json), and engines switched off.
    "search": {"google_cx": "", "yandex_folder": "", "searxng_url": "", "disabled": []},
    "maps": {"disabled": []},  # place search providers switched off (google, yandex, osm)
    # Image services switched off (ids from tools/services.py) and the Cloudflare account id the FLUX service needs.
    "media": {"disabled": [], "cloudflare_account": "", "models": {}, "local_model": "", "local_first": False},
    # Image-to-video services switched off and the model chosen per service (empty: its default, see mediamodels.py)
    "video": {"disabled": [], "models": {}},
    # Voices (backend/app/voice): default voice per language, tone (rate / pitch semitones / emotion / pause between
    # sentences), the studio finish (none | natural | podcast | broadcast | video | warm), the engine order used when
    # a voice fails, engines switched off and the user's own reference clips for Chatterbox (with consent).
    "voice": {"defaults": {}, "rate": 1.0, "pitch": 0.0, "emotion": 0.5, "pause": 0.3, "studio": "natural",
              "room": False, "order": ["piper", "kokoro", "chatterbox", "edge"], "disabled": [], "quality": "fast"},
    "stock": {"disabled": []},  # photo services switched off (pexels, pixabay, unsplash)
    "fallback_model": "",  # cloud_fallback: the model used when the selected provider cannot be reached
    # Multi-model (cloud only): pool [{model, tags}], per-agent models, per-provider 5 h / weekly limits.
    "rules": "",  # global rules: added to every chat (project rules live in <project>/AIIQ.md)
    # Codex CLI / Claude Code installed on this computer, run as agents with the user's own subscription
    "external_agents": {"codex": {"enabled": False, "path": "", "model": "", "effort": ""},
                        "claude": {"enabled": False, "path": "", "model": "", "effort": "", "auth": "login"},
                        "agy": {"enabled": False, "path": "", "model": "", "effort": ""},
                        "timeout_minutes": 20},
    "multi_model": {"enabled": False, "auto_switch": True, "delegate": True, "prefer_fast": True, "pool": [], "agents": {}, "limits": {}},
    # Model profiles: per-model overrides {model_id: {thinking, vision, streaming, tools, temperature, max_tokens}}.
    "model_profiles": {},
    # MCP servers: {id: {name, transport: stdio|http, command, args, env, cwd, url, headers, enabled}}
    "mcp_servers": {},
    "providers": json.loads((Path(__file__).parent / "providers_default.json").read_text(encoding="utf-8")),
}

_lock = threading.RLock()  # re-entrant: set_secret reads (and may seal) the store while holding it


def _merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


_FILES: dict[str, tuple[tuple, str]] = {}  # path -> ((mtime_ns, size), text): a file is read again only when it changed


def _read(path: Path) -> dict:
    """The parsed JSON file. Settings and secrets are asked for many times per second while a task streams (every
    model turn, every step, every tool result): the text is kept until the file changes on disk, so that costs one
    stat() instead of a read. A fresh dict is returned every time (callers may change it)."""
    try:
        st = path.stat()
        sig = (st.st_mtime_ns, st.st_size)
        hit = _FILES.get(str(path))
        if not hit or hit[0] != sig:
            hit = _FILES[str(path)] = (sig, path.read_text(encoding="utf-8-sig"))  # Notepad may put a BOM in front
        data = json.loads(hit[1])
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _patiently(act):
    """Windows refuses to read or replace a file while another program (virus scanner, backup, an editor) or another
    thread has it open, mostly for a few milliseconds: tried again for up to 0.75 s before the save fails."""
    for i in range(6):
        try:
            return act()
        except PermissionError:
            if i == 5:
                raise
            time.sleep(0.05 * (i + 1))


def swap_in(tmp: Path, path: Path) -> None:
    """Puts a finished temporary file in the place of the real one."""
    _patiently(lambda: os.replace(tmp, path))


def read_to_save(path: Path) -> dict:
    """The JSON file for a change that is written back. Only a missing file counts as empty: a file with a mistake in
    it (edited by hand) is copied to <name>.unreadable-<time> first, and one that cannot be read now stops the save.
    Both looked like "nothing saved yet" before, and the next switch wrote the defaults over every setting."""
    try:
        raw = _patiently(path.read_bytes)
    except FileNotFoundError:
        return {}
    try:
        data = json.loads(raw.decode("utf-8-sig"))
        if isinstance(data, dict):
            return data
        why = "not a JSON object"
    except ValueError as e:
        why = str(e)
    kept = path.with_name(f"{path.stem}.unreadable-{time.strftime('%Y%m%d-%H%M%S')}{path.suffix}")
    shutil.copyfile(path, kept)
    logging.getLogger("aiiq.config").warning("%s could not be read (%s); a copy is kept as %s", path.name, why, kept.name)
    return {}


DIRECT_NOW = {"minimax", "moonshot", "zai", "requesty", "vercel", "poe", "baseten", "qwen"}


def _clean(s: dict) -> dict:
    s["providers"] = {k: v for k, v in s["providers"].items() if v}  # None = removed by user
    s["model_profiles"] = {k: v for k, v in (s.get("model_profiles") or {}).items() if v}
    s["mcp_servers"] = {k: v for k, v in (s.get("mcp_servers") or {}).items() if v}
    # 1.3.6: the separate "agent models" (role -> model) became role tags of the pool. An older assignment is shown
    # as the tag on that pool entry (added to the pool when it was not there); the first save of the pool replaces it.
    mm = s.get("multi_model") or {}
    legacy = {r: m for r, m in (mm.get("agents") or {}).items() if m and isinstance(m, str) and ":" in m}
    if legacy:
        pool = [dict(e) if isinstance(e, dict) else {"model": e, "tags": []} for e in mm.get("pool") or []]
        for role, mid in legacy.items():
            if (s["providers"].get(mid.partition(":")[0]) or {}).get("local"):
                continue
            entry = next((e for e in pool if e.get("model") == mid), None)
            if entry is None:
                pool.append(entry := {"model": mid, "tags": []})
            entry["tags"] = list(dict.fromkeys([*(entry.get("tags") or []), role]))
        mm["pool"], mm["agents"] = pool, {}
    defaults = DEFAULT_SETTINGS["providers"]
    # "Anthropic · Gateway" (a LiteLLM proxy placeholder next to the direct Anthropic provider) was removed in 1.3.6:
    # a saved copy goes too unless the user switched it on.
    gw = s["providers"].get("anthropic_gateway")
    if gw is not None and not gw.get("enabled") and gw.get("base_url", "").startswith("http://127.0.0.1:4000"):
        s["providers"].pop("anthropic_gateway")
    for pid, cfg in s["providers"].items():
        if str(cfg.get("name", "")).endswith(" · Gateway") and defaults.get(pid, {}).get("gateway"):
            cfg["name"] = defaults[pid]["name"]  # the old label, saved by an earlier version
        # Migrate settings saved by older versions: the separate 'evren' adapter became OpenAI-compatible,
        # and an empty URL falls back to the documented default address.
        if cfg.get("kind") == "evren":
            cfg["kind"] = "openai"
            cfg.pop("auth_header", None)
        if not cfg.get("base_url") and defaults.get(pid, {}).get("base_url"):  # Cloudflare has no fixed URL
            cfg["base_url"] = defaults[pid]["base_url"]
        # Providers that were offered only through a local LiteLLM gateway now have their own OpenAI-compatible
        # address: a saved gateway default (never changed by the user) moves to it.
        if (pid in DIRECT_NOW and cfg.get("base_url") == "http://127.0.0.1:4000/v1"
                and defaults.get(pid, {}).get("base_url") != cfg["base_url"]):
            cfg["base_url"] = defaults[pid]["base_url"]
            cfg["name"] = defaults[pid].get("name", cfg.get("name"))
    return s


def load_settings() -> dict[str, Any]:
    with _lock:
        return _clean(_merge(DEFAULT_SETTINGS, _read(SETTINGS_FILE)))


def rmtree_long(path: Path, strict: bool = False) -> None:
    """Deletes a folder tree also past Windows' 260-character path limit (node_modules of an Expo app nests deeper:
    rmtree failed there and, with ignore_errors, left the chat's folder half deleted) and read-only files."""
    import stat
    import sys
    p = str(Path(path).resolve())
    if sys.platform == "win32" and not p.startswith("\\\\?\\"):
        p = "\\\\?\\" + p

    def retry(func, target, _exc):
        try:
            os.chmod(target, stat.S_IWRITE)
            func(target)
        except OSError:
            if strict:
                raise
    if os.path.isdir(p):
        shutil.rmtree(p, onerror=retry)


def atomic_write(path: Path, text: str) -> None:
    """Write to a temporary file, flush it to disk, then swap it in: a crash or power cut mid-write (a blue screen
    once left VERSION as 8 zero bytes) keeps the old file instead of an empty or zeroed one."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    swap_in(tmp, path)
    _FILES.pop(str(path), None)


ON_CHANGE: list = []  # called after settings or keys changed, whoever changed them (main.py tells every window)


def _changed() -> None:
    for tell in ON_CHANGE:
        try:
            tell()
        except Exception:  # noqa: BLE001 - telling a window never undoes a save
            pass


def save_settings(patch: dict[str, Any]) -> dict[str, Any]:
    with _lock:
        current = read_to_save(SETTINGS_FILE)
        if "pool" in (patch.get("multi_model") or {}):  # the pool now holds the roles: old assignments are dropped
            old = (current.get("multi_model") or {}).get("agents") or {}
            if old:
                patch = {**patch, "multi_model": {**patch["multi_model"], "agents": {r: None for r in old}}}
        before = _merge(DEFAULT_SETTINGS, current)
        merged = _merge(before, patch)
        # A removed MCP server leaves the file too: no default server exists that a "None" would have to hold back,
        # and the leftover "name": null read as "not fully deleted" in the file (2026-12-27).
        merged["mcp_servers"] = {k: v for k, v in (merged.get("mcp_servers") or {}).items() if v is not None}
        atomic_write(SETTINGS_FILE, json.dumps(merged, indent=2, ensure_ascii=False))
        if merged != before:
            _changed()
        return _clean(merged)


_SECRETS: tuple[tuple, dict] | None = None  # ((mtime_ns, size), secrets): opened again only when the file changed


def _read_secrets(to_save: bool = False) -> dict:
    """The key store, decrypted (secret_box). Asked for many times per second while a task streams, so the opened
    dict is kept until the file changes. An older plain file is sealed the first time it is read. to_save: the keys are
    written back with a change, so a file that cannot be read now stops the save instead of losing every key."""
    global _SECRETS
    from . import secret_box
    try:
        st = SECRETS_FILE.stat()
    except FileNotFoundError:
        return {}
    except OSError:
        if to_save:
            raise
        return {}
    sig = (st.st_mtime_ns, st.st_size)
    if _SECRETS and _SECRETS[0] == sig:
        return dict(_SECRETS[1])
    with _lock:
        try:
            text = _patiently(lambda: SECRETS_FILE.read_text(encoding="utf-8-sig"))
            data = secret_box.open_text(text, DATA_DIR)
        except (secret_box.Unreadable, ValueError) as e:
            secret_box.set_aside(SECRETS_FILE, str(e))
            _SECRETS = None
            return {}
        except OSError:
            if to_save:
                raise
            return {}
        if data and '"_enc"' not in text:
            _write_secrets(data)  # an older plain file: seal it now
            return dict(data)
        _SECRETS = (sig, data)
        return dict(data)


def _write_secrets(data: dict) -> None:
    global _SECRETS
    from . import secret_box
    text, _sealed = secret_box.seal_text(data, DATA_DIR)
    atomic_write(SECRETS_FILE, text)
    secret_box.owner_only(SECRETS_FILE)
    try:
        st = SECRETS_FILE.stat()
        _SECRETS = ((st.st_mtime_ns, st.st_size), dict(data))
    except OSError:
        _SECRETS = None


def get_secret(name: str) -> str | None:
    return _read_secrets().get(name) or None


def set_secret(name: str, value: str | None) -> None:
    with _lock:
        data = _read_secrets(to_save=True)
        if value:
            data[name] = value
        else:
            data.pop(name, None)
        _write_secrets(data)
    _changed()


_HF_SET: str | None = None  # the HF_TOKEN this process set from the saved key (not one the user exported)


def hf_env() -> None:
    """Hugging Face downloads (speech-to-text model, voice packs): no symlink warning (Windows without Developer Mode
    caches without symlinks, which works), no telemetry, and the user's Hugging Face key, when one is saved, as
    HF_TOKEN of this process (signed-in downloads, higher rate limits). Without a key the "unauthenticated requests"
    warning is not printed (2026-12-17: both warnings filled the console on the first voice input). A token or a
    setting the user put in the environment wins. Child processes (voice pack workers) inherit it."""
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    global _HF_SET
    key = get_secret("huggingface_api_key")
    if _HF_SET and os.environ.get("HF_TOKEN") == _HF_SET and key != _HF_SET:  # the key was changed or removed
        os.environ.pop("HF_TOKEN", None)
        _HF_SET = None
    if key and not os.environ.get("HF_TOKEN"):
        os.environ["HF_TOKEN"] = _HF_SET = key
    if not os.environ.get("HF_TOKEN"):
        os.environ.setdefault("HF_HUB_VERBOSITY", "error")
        try:  # already imported: its logger read the verbosity at import time
            import sys
            if "huggingface_hub" in sys.modules:
                from huggingface_hub.utils import logging as hf_logging
                hf_logging.set_verbosity_error()
        except Exception:  # noqa: BLE001 - an old huggingface_hub
            pass


def secret_status() -> dict[str, bool]:
    return {k: True for k in _read_secrets()}


_SECRET_VALUES: tuple[float, list[str]] = (-1.0, [])


# Known key formats (Sorun 50, 2026-12-19): an MCP token the user sent in a message stood in plain text in traces, logs
# and the steps export. Masked in what is kept or leaves the app (frontend/src/lib/secrets.js for the export) - not in
# what the model reads: it may need the value for the task.
_KEY_FORMATS = re.compile(r"\b(aiiq_|sk-ant-|sk-proj-|sk-or-|sk-|ghp_|gho_|ghs_|ghu_|github_pat_|glpat-|xox[abprs]-|nvapi-|"
                          r"hf_|AIza|npm_|AKIA|tvly-)[A-Za-z0-9_\-]{12,}")
_JWT = re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}")
_BEARER = re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]{16,}")


def mask(text: str) -> str:
    """Saved secrets and anything in a known key format, for records: traces, logs, the chat's transcript file."""
    if not isinstance(text, str) or not text:
        return text
    return _BEARER.sub(r"\1****", _JWT.sub("eyJ****", _KEY_FORMATS.sub(r"\1****", redact(text))))


def redact(text: str) -> str:
    """Saved API keys and tokens never leave the app through tool output (a command that prints secrets.json, an
    env dump, a page echoing a header): each stored value is replaced before the text reaches a model or the chat."""
    global _SECRET_VALUES
    if not text:
        return text
    try:
        mtime = SECRETS_FILE.stat().st_mtime
    except OSError:
        return text
    if mtime != _SECRET_VALUES[0]:
        values = [str(v) for v in _read_secrets().values() if isinstance(v, str) and len(v) >= 8]
        _SECRET_VALUES = (mtime, sorted(set(values), key=len, reverse=True))
    for v in _SECRET_VALUES[1]:
        if v in text:
            text = text.replace(v, "[secret hidden]")
    return text
