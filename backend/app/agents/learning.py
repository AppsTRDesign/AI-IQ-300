"""Per-model numbers learned from real requests: the token ratio of each model's tokenizer, the time to the first token, which models are slow (lean prompts for them).

Split out of orchestrator.py (round 2026-11-20); every name here is re-exported there."""
from __future__ import annotations

import asyncio
import json
import time


# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from .prompts import HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, SCREENSHOT_RULE, ENV_SECTION, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import error_playbook, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, CORE_TOOLS, GROUP_TOOLS, GROUPED, FENCE, CMD_START, FILE_NAME, ANNOUNCE, PROMISE, is_promise, is_announcement, ACTION_ECHO, CLAIMED_FILE, _shown_files, missing_deliverables, FOREIGN_SCRIPT, LATIN_LANGS, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401



# Per model: its tokenizer's count / ours, learned from the provider-reported prompt size, so the meter shows that
# model's real numbers from the first turn on and does not jump when the real count arrives.
CTX_RATIO: dict[str, float] = {}


LAST_REAL: dict[str, tuple[str, int]] = {}  # chat id -> (model, the provider's prompt count of its last request)
FIXED_EST: dict[str, int] = {}  # chat id -> system prompt + tool definitions + working memory of its last request


_RATIO_FILE = None  # data/ctx_ratio.json: the learned ratios survive a restart (first turn uses real data too)


def _ratio_file():
    global _RATIO_FILE
    if _RATIO_FILE is None:
        from ..config import DATA_DIR
        _RATIO_FILE = DATA_DIR / "ctx_ratio.json"
        try:
            CTX_RATIO.update({k: float(v) for k, v in json.loads(_RATIO_FILE.read_text(encoding="utf-8")).items()})
        except (OSError, ValueError):
            pass
    return _RATIO_FILE


def _learn_ratio(model: str, r: float) -> None:
    """Store a ratio from the provider's real prompt count; written only when it changed noticeably."""
    f = _ratio_file()
    old = CTX_RATIO.get(model)
    CTX_RATIO[model] = round(r, 4)
    if old is None or abs(old - r) > 0.02:
        try:
            f.write_text(json.dumps(CTX_RATIO, indent=1), encoding="utf-8")
        except OSError:
            pass


_BACKGROUND: set[asyncio.Task] = set()


# How fast each model reads a prompt: milliseconds until the first token per 1000 prompt tokens (a moving average,
# kept in data/model_speed.json). A model that needs seconds per thousand tokens gets the lean prompt in "auto" mode.
SPEED: dict[str, list] = {}  # model -> [ms per 1K prompt tokens, samples]


SLOW_MS_PER_1K = 2500


_SPEED_FILE = None


def _speed_file():
    global _SPEED_FILE
    if _SPEED_FILE is None:
        from ..config import DATA_DIR
        _SPEED_FILE = DATA_DIR / "model_speed.json"
        try:
            SPEED.update({k: [float(v[0]), int(v[1])] for k, v in json.loads(_SPEED_FILE.read_text(encoding="utf-8")).items()})
        except (OSError, ValueError, TypeError, IndexError):
            pass
    return _SPEED_FILE


def _learn_speed(model: str, wait_ms: float, prompt_tokens: int) -> None:
    # 1000 (was 1500, 2026-12-15): with the prompt cache a cloud model's turns rarely read 1500 new tokens, so Settings >
    # Models kept "Read / 1K" empty for them; below 1000 the connection time still dominates.
    if prompt_tokens < 1000 or wait_ms <= 0 or not model:
        return  # a short prompt says little about reading speed (connection time dominates)
    per_k = wait_ms / prompt_tokens * 1000
    old = SPEED.get(model)
    new = [round(per_k if not old else old[0] * 0.7 + per_k * 0.3, 1), (old[1] if old else 0) + 1]
    SPEED[model] = new
    if not old or abs(old[0] - new[0]) > old[0] * 0.15 or new[1] in (2, 5):
        try:
            from ..config import atomic_write
            atomic_write(_speed_file(), json.dumps(SPEED, indent=1))
        except OSError:
            pass


# B8 (KV live test 2026-12-10): a local model thinks in the first turn of a task and acts without reasoning after a
# tool result (think=false). Some chat templates write a different system text when reasoning is off (Cyber Coder:
# "Answer directly, after thinking" / "Answer directly and concisely" in the first line): the server then re-reads the
# whole prompt at every switch (22 s of a 4K prompt, growing with the chat) and at the next task's start. Measured
# once per model, at the first switch: the switched turn's prompt reading against the next turn's (both without
# reasoning, so only the switch differs). Kept in data/think_switch.json: {model: {"breaks": bool, ...}}.
PROBE = 2  # which measurement a record comes from (2: with a tool, as a real task sends it)
THINK_SWITCH: dict[str, dict] = {}
_THINK_FILE = None


def think_key(model: str, ctx: int | None = None) -> str:
    """The decision belongs to the model build (weights + chat template + parameters, via the Ollama manifest) and
    the window size: a re-pulled model or another num_ctx is measured again."""
    try:
        from ..llm.local_runtime import model_identity
        ident = model_identity(model)
    except Exception:  # noqa: BLE001
        ident = ""
    return f"{model}|{ident}|{int(ctx or 0)}"


def _think_file():
    global _THINK_FILE
    if _THINK_FILE is None:
        from ..config import DATA_DIR
        _THINK_FILE = DATA_DIR / "think_switch.json"
        try:
            THINK_SWITCH.update(json.loads(_THINK_FILE.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            pass
    return _THINK_FILE


def think_switch_breaks_cache(model: str, ctx: int | None = None) -> bool:
    _think_file()
    known = THINK_SWITCH.get(think_key(model, ctx)) or {}
    return bool(known.get("probe") == PROBE and known.get("breaks"))


def think_switch_known(model: str, ctx: int | None = None) -> bool:
    _think_file()
    return (THINK_SWITCH.get(think_key(model, ctx)) or {}).get("probe") == PROBE


def record_think_switch(model: str, ctx: int | None, fresh_ms: float, same_ms: float, off_ms: float) -> bool:
    """llm/warm.py measured one short prompt: read fresh, read again with reasoning still on, then with it off. The
    switch breaks the cache when the last one costs about a fresh read while the repeat did not. (It used to be
    guessed from two turns of a real task, where new tool output looked like a re-read: glm4.7-flash was filed as
    "breaks" and reasoned 30-80 s after every tool result; records of an earlier kind of probe are ignored.)"""
    _think_file()
    breaks = off_ms > 0.6 * fresh_ms and off_ms > 2 * max(same_ms, 1.0)
    THINK_SWITCH[think_key(model, ctx)] = {"probe": PROBE, "breaks": breaks, "fresh_ms": round(fresh_ms),
                                           "same_ms": round(same_ms), "off_ms": round(off_ms),
                                           "at": time.strftime("%Y-%m-%d %H:%M")}
    try:
        from ..config import atomic_write
        atomic_write(_think_file(), json.dumps(THINK_SWITCH, indent=1))
    except OSError:
        pass
    return breaks


def is_slow(model: str) -> bool:
    _speed_file()
    v = SPEED.get(model)
    return bool(v and v[1] >= 2 and v[0] >= SLOW_MS_PER_1K)


def lean_for(model: str, info: dict, mode: str = "auto") -> bool:
    """Whether this model gets the lean prompt: forced by Settings > Agent and security, else for local models, small windows
    and models measured as slow readers."""
    if mode in ("lean", "full"):
        return mode == "lean"
    return bool(info.get("local")) or (info.get("current") or 0) <= 32768 or is_slow(model)


def _shown_tokens(n: int, model: str) -> int:
    """A raw estimate_tokens() count, scaled like the context panel (run.session['context_used']) so a number
    shown next to a compression step always matches what the panel shows for the same model."""
    return int(n * CTX_RATIO.get(model, 1.0))


# The meter's one count (2026-12-22). The page mixed three numbers: an estimate before a request, the provider's count
# after it, and a fresh estimate when the task ended, so the meter fell or rose while nothing had changed (EVREN: 17,571
# shown, 16,065 counted; Nemotron: 19,533 counted, 18,044 shown a second later). Every number now starts from the last
# request the provider counted - the mark (model, our estimate of it, its real count, our estimate of its fixed part),
# kept with the chat - and only the difference is estimated.
def text_ratio(model: str) -> float:
    """The provider's tokens per estimated token for conversation text. Learned from two requests in a row: the ratio of a
    whole request is mostly that of its tool definitions, which each provider rewrites in its own form."""
    return CTX_RATIO.get(model + "#text") or CTX_RATIO.get(model, 1.0)


def learn_text(model: str, d_est: int, d_real: int) -> None:
    if d_est >= 300 and 0.5 <= (r := d_real / d_est) <= 1.8:
        old = CTX_RATIO.get(model + "#text")
        _learn_ratio(model + "#text", r if old is None else 0.7 * old + 0.3 * r)


def real_size(est: float, model: str, mark: tuple | list | None = None) -> int:
    """How many tokens the provider will count for a request we estimate at `est`."""
    if mark and mark[0] == model:
        return max(int(est * CTX_RATIO.get(model, 1.0) * 0.5), int(mark[2] + (est - mark[1]) * text_ratio(model)))
    return _shown_tokens(int(est), model)
