"""Per-model numbers learned from real requests: the token ratio of each model's tokenizer, the time to the first token, which models are slow (lean prompts for them).

Split out of orchestrator.py (round 2026-11-20); every name here is re-exported there."""
from __future__ import annotations

import asyncio
import json
import time


# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from .prompts import HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, CHAT_NOTE, ABILITY_ASK, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, RULE_TOPICS, SCREENSHOT_RULE, ENV_SECTION, rule_topics, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import plan_steps, request_steps, request_parts, error_playbook, NOT_FOUND, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, SMALL_TALK, ACTION, WORK, QUESTION, CORE_TOOLS, WEB_WORDS, GROUP_TOOLS, GROUPED, GROUP_WORDS, tool_groups, STRONG_BROWSER, BROWSER_WORDS, CODE_NOT_RUN, HOWTO, SHELL_FENCES, FENCE, CMD_START, fenced_commands, is_small_talk, FILE_NAME, CURRENT_INFO, needs_research, is_knowledge_question, ANNOUNCE, PROMISE, is_promise, is_announcement, FILE_CLAIM, ACTION_ECHO, CHANGE_REQUEST, CHANGE_CLAIM, FILE_EDIT_ASK, FILE_REF, DELIVER_VERB, DELIVERABLES, CLAIMED_FILE, _shown_files, tool_hint, missing_deliverables, FOREIGN_SCRIPT, TRANSLATE_HINT, LATIN_LANGS, CONTINUE_WORDS, wrong_language, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401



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
THINK_SWITCH: dict[str, dict] = {}
_THINK_FILE = None
# FINDINGS2 L1 (2026-12-11): decided on the prompt time per token, not on the whole prefill time. A re-read on the
# test CPU costs 4.8-9.4 ms per prompt token, a cache hit 1.0-1.35 ms; the old rule (switch turn >= 4x the next
# turn's whole prefill) measured 3.9x in round 1 because the next turn also read its new tool output, so the switch
# was kept and every task re-read its whole prompt at request 2 (17-24 s).
SWITCH_MIN_MS, SWITCH_FACTOR = 8000, 2.5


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
    return bool((THINK_SWITCH.get(think_key(model, ctx)) or {}).get("breaks"))


def think_switch_known(model: str, ctx: int | None = None) -> bool:
    _think_file()
    return think_key(model, ctx) in THINK_SWITCH


def learn_think_switch(model: str, turns: list[dict], ctx: int | None = None) -> bool | None:
    """Look at a task's turns for the first reasoning on -> off switch followed by a turn that stays off; record once
    per model build and window whether the switch made the server read the whole prompt again (its prompt time per
    token several times the next turn's). Returns the finding, None if none."""
    _think_file()
    key = think_key(model, ctx)
    if key in THINK_SWITCH:
        return None
    for k in range(1, len(turns) - 1):
        a, b, c = turns[k - 1], turns[k], turns[k + 1]
        if a.get("think_off") or not b.get("think_off") or not c.get("think_off"):
            continue
        if a.get("model") != model or b.get("model") != model or c.get("model") != model:
            continue
        sw, nxt = b.get("prefill_ms"), c.get("prefill_ms")
        sw_tok, nxt_tok = int(b.get("in_tokens") or 0), int(c.get("in_tokens") or 0)
        if not isinstance(sw, (int, float)) or not isinstance(nxt, (int, float)) or sw_tok <= 0 or nxt_tok <= 0:
            return None
        sw_pt, nxt_pt = sw / sw_tok, max(nxt, 1.0) / nxt_tok
        breaks = sw >= SWITCH_MIN_MS and sw_pt > SWITCH_FACTOR * nxt_pt
        THINK_SWITCH[key] = {"breaks": breaks, "switch_ms": round(sw), "next_ms": round(nxt),
                             "switch_ms_per_tok": round(sw_pt, 2), "next_ms_per_tok": round(nxt_pt, 2),
                             "prompt": sw_tok, "at": time.strftime("%Y-%m-%d %H:%M")}
        try:
            from ..config import atomic_write
            atomic_write(_think_file(), json.dumps(THINK_SWITCH, indent=1))
        except OSError:
            pass
        return breaks
    return None


def is_slow(model: str) -> bool:
    _speed_file()
    v = SPEED.get(model)
    return bool(v and v[1] >= 2 and v[0] >= SLOW_MS_PER_1K)


def lean_for(model: str, info: dict, mode: str = "auto") -> bool:
    """Whether this model gets the lean prompt: forced by Settings > Agent, else for local models, small windows
    and models measured as slow readers."""
    if mode in ("lean", "full"):
        return mode == "lean"
    return bool(info.get("local")) or (info.get("current") or 0) <= 32768 or is_slow(model)


def _shown_tokens(n: int, model: str) -> int:
    """A raw estimate_tokens() count, scaled like the context panel (run.session['context_used']) so a number
    shown next to a compression step always matches what the panel shows for the same model."""
    return int(n * CTX_RATIO.get(model, 1.0))
