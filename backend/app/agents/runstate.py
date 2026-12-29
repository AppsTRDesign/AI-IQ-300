"""A running task's state (Run), the live run table, timings, and how steps and events reach the chat (_emit / _step).

Split out of orchestrator.py (round 2026-11-20); every name here is re-exported there."""
from __future__ import annotations

import asyncio
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from .. import approvals
from .evidence import Evidence
from .progress import FileHistory
from ..events import bus
from ..tools.browser_tools import BROWSER_TOOLS

# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from .prompts import HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, SCREENSHOT_RULE, ENV_SECTION, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import error_playbook, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, CORE_TOOLS, GROUP_TOOLS, GROUPED, FENCE, CMD_START, FILE_NAME, ACTION_ECHO, CLAIMED_FILE, FOREIGN_SCRIPT, LATIN_LANGS, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401



def cut_step(s: dict, status: str = "error") -> dict:
    """A step the end of its task cut off: closed, and with it the members on its board. They stood there as "working" in the chat and in
    the office after the user had stopped the task (2026-12-28)."""
    if s.get("status") == "running":
        s["status"], s["data"] = status, {**(s.get("data") or {}), "cut": True}  # no fault of its own
    for c in (s.get("data") or {}).get("members") or []:
        if isinstance(c, dict) and c.get("state") in ("running", "queued"):
            now = time.time()
            c.update(state="error" if c["state"] == "running" else "skipped", stopped=True, finished=now, doing="", act="")
            if c.get("started") and not c.get("secs"):
                c["secs"] = round(now - c["started"], 1)
            for k in ("waiting", "handed", "meet"):
                c.pop(k, None)
    return s


def _queue(run) -> list[dict]:
    from .steering import view
    return view(run)


@dataclass
class Run:
    id: str
    session: dict
    cancel: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task | None = None
    steps: list[dict] = field(default_factory=list)
    end: dict = field(default_factory=dict)  # why the agent loop ended + the last reply's tail (trace head)
    text: str = ""  # live visible answer, for snapshots when a client re-opens the chat
    role: str = DEFAULT_ROLE
    user_msg_id: int = 0
    stats: dict = field(default_factory=dict)  # context breakdown of the last model turn
    todos: list[dict] = field(default_factory=list)  # live task list kept by the model (todo tool)
    seen: set = field(default_factory=set)  # read-only calls already made in this task (see REPEAT_GUARD)
    repeats: int = 0  # repeated read-only calls answered from memory; at 3 the web tools close for the task
    queries: list = field(default_factory=list)  # word sets of this task's web searches (near-duplicate brake)
    fs_epoch: int = 0  # tools that can change the disk so far (a repeated list_dir / read_file before the next one is a loop)
    # Times earlier results were shortened (trim, summary, context relief): a repeated read after that is not a loop,
    # the model lost the text and must get it again.
    ctx_epoch: int = 0
    # Evidence of this task's checks (tests, type checks, linters) per command and scope, see evidence.py: a failed
    # check is cleared only by a later passing run that covers it, never by an unrelated command or a file read.
    evidence: Evidence = field(default_factory=Evidence)
    # Files whose last edit failed and that nothing changed since: path -> first line of the failure (tooling.py).
    failed_edits: dict = field(default_factory=dict)
    edit_fail_count: dict = field(default_factory=dict)  # path -> failed edit_file calls in this task (F8)
    file_hist: FileHistory = field(default_factory=FileHistory)  # content hashes per file (A -> B -> A, same rewrite)
    fail_streak: int = 0  # model turns whose tool calls failed in a row: every 4 the model must change the approach
    turn_idx: int = 0  # tool rounds so far (fail_streak counts one per round)
    counted: dict = field(default_factory=dict)  # call pattern with numbers masked -> calls (counting loops)
    media_calls: dict = field(default_factory=dict)  # media tool -> calls in this task (MEDIA_CAP)
    fixed_est: int = 0  # our estimate of the fixed part (system, tools, task context) of the last request
    ctx_sent: int = 0  # of that, the task context as it was really sent
    workmem_tok: int = 0  # the working-memory map in full
    ctx_whole: int = 0  # the size of the task context when nothing of it is in the conversation yet
    ctx_peak: int = 0  # the largest context a turn of this task sent (the meter shows it after the task)
    ctx_window: int = 0  # the window of the current turn: the live meter is capped at it
    workmem_lines: set | None = None  # working-memory lines already written into the history (local models)
    prefix_broken: bool = False  # this turn's history was already rewritten (salvage, loop cut): trim joins it
    tools_off: bool = False  # stuck in a loop: no tools are offered or run any more, the model must answer
    turn_counts: dict = field(default_factory=dict)  # calls in the current turn
    turn_fail_sigs: dict = field(default_factory=dict)  # (turn, tool, error kind) -> failures in that turn
    err_sigs: dict = field(default_factory=dict)  # error signature -> {"n": times in this task, "tries": [calls before it]}
    prior_errs: dict = field(default_factory=dict)  # error signature -> earlier task number (from the chat ledger)
    outcomes: dict = field(default_factory=dict)  # call -> (result digest, times in a row): same call, same result
    fail_turn: int = -1
    file_loops: int = 0  # files that turned into a generation loop in this task (see _file_loop_check)
    # Y3 (2026-12-09): a repeat penalty for the NEXT turn only, set by a loop in the reasoning (or a degenerate reply).
    # Never for file / code writing: kept on for the whole task it suppressed digits ("Wi-Fi AX MHz Gbps").
    penalty_next: bool = False
    written_names: set = field(default_factory=set)  # file names written in this task (to-do items naming several)
    overthought: int = 0  # turns cut for reasoning far too long without acting (THINK_CAP)
    search_hinted: bool = False  # the "web_search this error" hint was given (once per task)
    file_plan: list[dict] = field(default_factory=list)  # the files of this task as the model settled them (todo files=, fileplan.py)
    todos_auto: bool = False  # the list was opened by the app (from the request / the written plan), not the model
    auto_ticked: int = 0  # items the app ticked itself since the model's last todo call (its advance means those)
    todo_noops: int = 0  # todo calls in a row that changed nothing
    todo_closed: bool = False  # the model looped on todo: the list is the app's for the rest of the task
    bookkeeping_turns: int = 0  # turns in a row with only todo / need_tools / use_skill / remember calls
    todo_claims: dict | None = None  # items the model's last todo call marked done + the work count then
    # A rewrite was requested: the shown answer stays on screen until the new text starts (no blank flicker).
    hold: bool = False
    noted: bool = False  # this turn's narration already moved into the trace (tool call started)
    thinking_blocks: list | None = None  # Anthropic: this turn's signed thinking blocks, returned with its tool calls
    prompt_est: int = 0  # unscaled estimate of the prompt of the running model turn
    unlocked: set = field(default_factory=set)  # tool groups the model opened with need_tools
    model: str = ""  # the model of the running turn (can change mid-task: quota switch); its window is the meter's cap
    summarized_at: int = 0  # message count right after the last in-task summary (summaries need new steps first)
    done_calls: list = field(default_factory=list)  # tool calls folded into in-task summaries so far
    failures: dict = field(default_factory=dict)  # "tool:error" -> count (loop guard, see _exec)
    blocked: dict = field(default_factory=dict)  # tool -> repeated argument and workspace signature
    t0: float = field(default_factory=time.monotonic)
    folder_snap: asyncio.Task | None = None  # the working folder as it was when the task started (see changes.py)
    partial: dict | None = None  # the tool call being written when a turn failed (name, chars): stall hints
    truncated: dict | None = None  # a tool call the provider cut off (output limit / early end)
    split_hint: bool = False  # the model was already told to write large files in parts
    carried_calls: list = field(default_factory=list)  # steps of an interrupted earlier task this task resumes
    carried_results: list = field(default_factory=list)  # and what those steps found (so nothing is fetched twice)
    carried_team: list = field(default_factory=list)  # team parts of that task (finished ones are not run again)
    started: float = field(default_factory=time.time)  # wall clock, for the live "1 min 30 s" in the chat
    steer: list = field(default_factory=list)  # messages the user sent while the task runs, not read yet (steering.py)
    # background jobs of the chat that ended while the task runs: (process, note) - told to the model at its next turn,
    # so it carries on with the result at once (agents.jobs.on_exit)
    job_notes: list = field(default_factory=list)
    kept_answers: list = field(default_factory=list)  # complete answers written before a follow-up message arrived
    partial_args: dict = field(default_factory=dict)  # native tool calls streaming in: index -> {name, args[]}
    partial_tag: str = ""  # a tag-protocol tool call streaming in
    stalls: int = 0  # times the provider stopped mid-answer in this task (2: the task moves to another model)
    probe: dict | None = None  # connection check of the current silent stream: {"state": checking|alive|slow|..., "ms"}
    restricted: bool = False  # a chat-only / read-only task: tools outside its set are never opened on demand
    partial_saved_at: float = 0.0  # last time the streaming call was written to disk (power-cut safety)
    live_ctx: object = None  # the task's ToolContext: a file streaming in is kept in a side copy (never the real path)
    sent_workmem: str | None = None
    task_ctx: str = ""  # KV plan 1.1: the task context sent in front of the request (split prompt)
    cache_checked: bool = False  # KV plan 1.5: the prefix of this task was compared with the previous task's
    cache_diag: dict | None = None  # ... and the result, written into the first turn of the trace
    live_at: float = 0.0  # last live write of the streaming file
    tps: float | None = None  # output speed of the last model turn (tokens per second)
    # The reasoning of the last model turn and how long it took: a turn that breaks off (provider pause, timeout,
    # drop) hands it to the retry, which acts on it instead of thinking the whole plan through again (minutes).
    last_thinking: str = ""
    think_secs: float = 0.0
    carry_thinking: str = ""  # reasoning carried into the next request after a break (see _carry_thinking)
    no_think: bool = False  # the next request goes without reasoning (the carried plan is already there)
    # (model, our estimate, the provider's real prompt count) of the last request that reported its real size: the
    # next request's size is that real count plus the change since, so the meter follows the provider's numbers.
    anchor: tuple | None = None
    # Where the time went: model turns (wait for the first token, total), tool calls, side calls (summaries, fixes).
    perf: dict = field(default_factory=lambda: {"turns": [], "tools": [], "side_ms": 0.0, "first_ms": None, "prep_ms": None})

    finishing: bool = False  # the task is storing its result: a second stop must not interrupt that
    memory_relief: int = 0  # times this task's local window was made smaller because RAM ran low
    factory: str = ""  # "web" / "app": the to-do list is that factory's eight stages (agents/factory.py)

    def snapshot(self) -> dict:
        return {"run_id": self.id, "session_id": self.session["id"], "text": self.text, "steps": self.steps,
                "role": self.role, "todos": self.todos, "started": self.started, "factory": self.factory,
                "approvals": approvals.pending_for(self.id), "seq": bus.last_seq, "budget": getattr(self, "budget", None),
                "queue": _queue(self)}


# The timing of recent tasks, for /api/perf (percentiles of first answer, model waits, tools, overhead).
PERF: deque = deque(maxlen=300)


def _spend(run) -> dict:
    from .task_record import spend
    return spend(run)


def _repeats(tools: list[dict]) -> int:
    """Tool calls made again with exactly the same arguments in this task."""
    sigs = [t["sig"] for t in tools if t.get("sig")]
    return len(sigs) - len(set(sigs))


def _timing(run: "Run") -> dict:
    """One task's time split: first answer, preparation, model (waiting for the first token / streaming), tools by
    name, the team, side calls; what is left is the app's own overhead."""
    p = run.perf
    total = (time.monotonic() - run.t0) * 1000
    model = sum(t["total_ms"] for t in p["turns"])
    tools: dict[str, dict] = {}
    for t in p["tools"]:
        x = tools.setdefault(t["name"], {"n": 0, "ms": 0.0, "max_ms": 0.0, "failed": 0})
        x["n"] += 1
        x["ms"] += t["ms"]
        x["max_ms"] = max(x["max_ms"], t["ms"])
        x["failed"] += 0 if t["ok"] else 1
    tools_sum = sum(t["ms"] for t in p["tools"])
    # F4-8: calls of one turn run in parallel - their wall-clock time, not the sum (two 12 s searches at once were
    # shown as 24 s, and Model + Tools came out longer than the whole task). Approval waits stay out (as in "ms").
    spans = sorted((t["t0"], t["t1"] - (t.get("approval_ms") or 0) / 1000) for t in p["tools"] if "t0" in t)
    wall, end = 0.0, None
    for a, b in spans:
        if end is None or a > end:
            wall += max(0.0, b - a)
            end = b
        elif b > end:
            wall += b - end
            end = b
    tools_ms = wall * 1000 + sum(t["ms"] for t in p["tools"] if "t0" not in t) if spans else tools_sum
    r = lambda v: int(round(v)) if v is not None else None  # noqa: E731
    return {"total_ms": r(total), "first_ms": r(p["first_ms"]), "prep_ms": r(p["prep_ms"]), "model_ms": r(model),
            "model_wait_ms": r(sum(t["wait_ms"] for t in p["turns"])), "turns": len(p["turns"]),
            "slowest_wait_ms": r(max((t["wait_ms"] for t in p["turns"]), default=0)),
            # output speed over the whole task: generated tokens / generation time (after each first token)
            "out_tokens": sum(t.get("out_tokens", 0) for t in p["turns"]) or None,
            "tps": (round(sum(t.get("out_tokens", 0) for t in p["turns"])
                          / max(0.001, sum(t.get("gen_ms", 0) for t in p["turns"]) / 1000), 2)
                    if sum(t.get("gen_ms", 0) for t in p["turns"]) > 300 else None),
            "tools_ms": r(tools_ms), "tools_sum_ms": r(tools_sum), "approval_ms": r(p.get("approval_ms") or 0.0), "tools": {k: {**v, "ms": r(v["ms"]), "max_ms": r(v["max_ms"])} for k, v in tools.items()},
            "team_ms": r(tools.get("team", {}).get("ms", 0.0)), "side_ms": r(p["side_ms"]),
            "retry_ms": r(p.get("retry_ms", 0.0)),  # waiting after provider errors (rate limits, overload)
            # B8 (2026-12-15): the subscription CLI sub-agents this task started - their own tokens, kept apart from
            # the main model's and added up here
            **({"agents": {"n": len(p["agents"]), "failed": sum(1 for a in p["agents"] if not a.get("ok")),
                           **{k: sum(int(a.get(k) or 0) for a in p["agents"]) for k in ("input", "cached", "output")},
                           "secs": round(sum(float(a.get("secs") or 0) for a in p["agents"]), 1),
                           "cost": round(sum(float(a.get("cost") or 0) for a in p["agents"]), 4) or None,
                           "runs": p["agents"][-12:]}} if p.get("agents") else {}),
            # H1: prompt tokens served from the cache vs read again, over the whole task
            "cached_tokens": sum(int(t.get("cached_tokens") or 0) for t in p["turns"]) or None,
            "fresh_tokens": sum(int(t.get("fresh_tokens") or 0) for t in p["turns"]) or None,
            # KV plan 1.5: the task's first request - how much of the previous task's prompt the server reused
            **({"first_turn_cache": {"why": p["turns"][0].get("cache", {}).get("reason"),
                                     "cached": p["turns"][0].get("cached_tokens"),
                                     "fresh": p["turns"][0].get("fresh_tokens"),
                                     "prefill_ms": p["turns"][0].get("prefill_ms")}} if p["turns"] else {}),
            # Sorun 34: each kind of cost on its own (input = new + cached; reasoning is inside the output)
            "in_tokens": sum(int(t.get("in_tokens") or 0) for t in p["turns"]) or None,
            "repeats": _repeats(p["tools"]) or None,
            "budget": budget if (budget := _spend(run))["cap"] else None,
            "overhead_ms": r(max(0.0, total - model - tools_ms - p["side_ms"] - p.get("retry_ms", 0.0)
                                 - (p.get("approval_ms") or 0.0)))}


RUNS: dict[str, Run] = {}


def clear_tries(run: "Run") -> None:
    """The .tmp/ folder of the project is for trying things out (external_main._machine): what this task made of it goes with the task. A copy of the
    site, a test script and its report stayed in a delivered page (2026-12-26). One that was there before is the user's."""
    import shutil
    from .. import workspace
    try:
        at = Path(workspace.session_root(run.session)) / ".tmp"
        if not at.is_dir() or at.is_symlink() or any(r is not run and Path(workspace.session_root(r.session)) == at.parent for r in RUNS.values()):
            return
        st = at.stat()
        if getattr(st, "st_birthtime", st.st_ctime) >= run.started - 1:
            shutil.rmtree(at, ignore_errors=True)
            return
        for f in at.iterdir():  # it was there: only what this task made in it
            st = f.stat()
            if getattr(st, "st_birthtime", st.st_ctime) >= run.started - 1:
                shutil.rmtree(f, ignore_errors=True) if f.is_dir() and not f.is_symlink() else f.unlink(missing_ok=True)
    except Exception:  # noqa: BLE001 - tidying up is never a reason to fail
        pass


def tell_tasks(text: str) -> None:
    """A change outside the conversation that a task at work should know at once (a social account signed in or out): its model
    reads it with its next step, the members of its team too."""
    from .team import LIVE
    for run in list(RUNS.values()):
        if (ctx := getattr(run, "live_ctx", None)) is not None:
            ctx.team_news = (getattr(ctx, "team_news", "") + "\n" + text).strip()
        for entry in LIVE.get(run.id, []):
            entry["shared"].messages.append({"from": "app", "to": "all", "text": text, "ts": time.time(), "hidden": True})


def settings_changed() -> None:
    """What the user changes in Settings counts for the tasks that are running, at once: "unlimited" was chosen for the token
    budget and the task went on with the old one (2026-12-26). The task's own copies are renewed in place, so every place
    that holds them sees the new values; the model it was started with stays."""
    from ..config import load_settings
    fresh = load_settings()

    def follow(ctx, was: str, now: str) -> None:
        if ctx.mode == was:
            ctx.mode = now
        for sub in list(ctx.__dict__.get("subs") or ()):  # the members of a team work on copies of it
            follow(sub, was, now)
    for run in list(RUNS.values()):
        was_mode, now_mode, ctx = run.__dict__.get("mode_was"), fresh.get("permission_mode"), getattr(run, "live_ctx", None)
        if ctx is not None and was_mode and now_mode and was_mode != now_mode:
            follow(ctx, was_mode, now_mode)
            run.__dict__["mode_was"] = now_mode
        if not (mine := run.__dict__.get("settings")):  # a coding program as the main model: its limits are its own
            continue
        limits, now = mine["agent"], fresh["agent"]
        was, base = int(limits.get("max_task_tokens") or 0), int(now.get("max_task_tokens") or 0)
        more = max(0, int(getattr(run, "token_cap", 0) or 0) - was) if was else 0  # what "continue" had added to it
        limits.clear()
        limits.update(now)
        mine.update({**fresh, "agent": limits})
        if base != was:
            run.token_cap = base + more if base else 0
            run.__dict__.pop("budget_warned", None)
            from .task_record import spend
            run.budget = spend(run)
            from .. import background
            if background.LOOP and background.LOOP.is_running():
                background.LOOP.call_soon_threadsafe(lambda r=run: _emit(r, "budget", **r.budget))


def release(run: Run, show: bool = True) -> None:
    """The text of a coding program that was kept back (its pages are opened before its last words are shown): it goes to the
    screen because work goes on after it, or, show=False, only to the run's text: the answer comes with the end."""
    kept, run.__dict__["later"] = "".join(run.__dict__.get("later") or []), None
    if sid := run.__dict__.pop("later_step", ""):
        run.steps = [s for s in run.steps if s["id"] != sid]
        _emit(run, "step_remove", step_id=sid)
    if kept and show:
        _emit(run, "delta", text=kept, kept=True)
        run.__dict__["later"] = []
    elif not show:
        run.text += kept


# steps that are no work of the model: what it says before them is not followed by work yet
QUIET = {"thinking", "prepare", "note", "handover", "retry", "fallback", "compress", "budget"}


def _reply(run: Run, type_: str, payload: dict) -> None:
    """What the model says to a message that came while it works stands under that message as soon as the work goes on. It was only in the
    live box, where the next thought took its place: the user never saw the answer (2026-12-29, finding 1492). Words that no
    step follows are the final answer and stay where that belongs."""
    r = run.__dict__["reply"]
    if type_ == "delta" and not payload.get("kept"):
        if r.get("again") or not r["text"]:
            r["old"] = {x["id"] for x in run.steps}
        r["text"], r["again"] = ("" if r.get("again") else r["text"]) + payload["text"], False
    elif type_ == "reset_text":
        r["again"] = True  # the words so far were narration (a step follows) or are written anew
    elif type_ == "step" and (s := payload["step"])["kind"] == "note" and s.get("title") == "agent":  # Codex: its words beside the work
        if not r["text"] or r.get("note") == s["id"]:
            r["old"] = r.get("old") or {x["id"] for x in run.steps}
            r["text"], r["note"], r["writing"] = s["detail"], s["id"], s["status"] == "running"
    # the end of a step that was under way before these words closes nothing: the answer stood there cut in the middle
    elif type_ == "step" and s["kind"] not in QUIET and r["text"].strip() and s["id"] not in r.get("old", ()) and not r.get("writing"):
        run.__dict__["reply"] = None
        step = next((x for x in run.steps if x["id"] == r["step"]), None)
        if step and not step["data"].get("said"):
            step["data"] = {**step["data"], "said": ACTION_ECHO.sub("\n", r["text"]).strip()[:6000]}
            bus.publish("run", "step", {"run_id": run.id, "session_id": run.session["id"], "step": step})


def _emit(run: Run, type_: str, **payload) -> None:
    if run.__dict__.get("reply"):
        _reply(run, type_, payload)
    if type_ == "delta" and run.__dict__.get("later") is not None:
        run.__dict__["later"].append(payload["text"])
        if not run.__dict__.get("later_step"):
            run.__dict__["later_step"] = "writing"  # before the call: _step comes back through here
            run.__dict__["later_step"] = _step(run, "prepare", "answer", "running", "", {"phase": "writing"})
        # kept out of the answer, not off the screen: the live box shows these words as they are written (finding 1488)
        if run.__dict__["later_step"] != "writing" and time.monotonic() - run.__dict__.get("later_at", 0.0) >= 0.25:
            run.__dict__["later_at"] = time.monotonic()
            _step(run, "prepare", "answer", "running", "", {"phase": "writing", "words": "".join(run.__dict__["later"])[-8000:]}, run.__dict__["later_step"])
        return
    if type_ == "step" and run.__dict__.get("later") and payload["step"]["kind"] not in ("thinking", "prepare", "note", "handover"):
        release(run)
    if type_ == "delta":
        run.text += payload["text"]
    elif type_ == "reset_text":
        run.text = ""
    elif type_ == "context" and run.model:
        payload.setdefault("model", run.model)  # the meter compares against this model's window
        # The provider's own count replaces the estimate a few percent lower: the meter fell from 11K to 10K although
        # nothing had been removed. It only goes down when the context really was shortened (a new epoch).
        was, now = run.__dict__.get("ctx_shown"), (run.ctx_epoch, payload["model"], int(payload.get("used") or 0))
        if was and was[:2] == now[:2] and was[2] * 0.8 < now[2] < was[2]:
            payload["used"] = was[2]
        else:
            run.__dict__["ctx_shown"] = now
    bus.publish("run", type_, {"run_id": run.id, "session_id": run.session["id"], **payload})
    if type_ in ("todos", "done"):  # the list also stands in the project: the next task there goes on from it
        from . import standing
        standing.keep(run, payload.get("status") or "" if type_ == "done" else "")


def _step(run: Run, kind: str, title: str, status: str = "done", detail: str = "", data: dict | None = None,
          step_id: str | None = None) -> str:
    if kind == "note" and title == "steer":
        data = {"role": "user", "source": "steer", "received_at": time.time(), **(data or {})}
    elif kind == "note" and detail:
        # A model that copied the app's own "[Tool actions in this turn ...]" history line into its narration:
        # that line is bookkeeping for the model, never text for the user.
        detail = ACTION_ECHO.sub("\n", detail).strip()
        if not detail:
            return ""
    if kind == "note" and title != "steer" and not step_id and detail:
        for x in run.steps:
            if x["kind"] == "note" and x.get("title") != "steer" and x["detail"] == detail[:8000]:
                return x["id"]
    sid = step_id or uuid.uuid4().hex[:8]
    now = time.time()
    existing = next((s for s in run.steps if s["id"] == sid), None)
    step = {"id": sid, "kind": kind, "title": title, "status": status, "detail": (detail[-30000:] if kind == "thinking" else detail[:8000]),
            "data": data or {}, "ts": now}
    # how long the step took (its first update to the one that ends it): shown in the steps export with the speed
    t0 = (existing.get("t0") or existing.get("ts") or now) if existing else now
    step["t0"] = t0
    if status != "running" and existing:
        step["ms"] = round((now - t0) * 1000)
    if existing:
        existing.update(step)
    else:
        run.steps.append(step)
    _emit(run, "step", step=step)
    return sid


TOOL_TITLES = {"render_diagram": "diagram", "write_file": "file", "read_file": "read", "read_document": "read", "my_location": "places", "system_info": "system", "hardware_info": "system", "software_info": "system", "mobile_info": "system","list_dir": "list", "run": "command", "start": "process", "process": "job",
               "stop": "stop", "web_search": "search", "research": "search", "fetch_url": "fetch", "browser_check": "visual",
               "make_doc": "document", "doc_template": "document", "delete_file": "delete", "use_skill": "skill", "edit_file": "edit",
               "search_code": "grep", "symbols": "grep", "ask_model": "delegate", "remember": "memory", "recall": "memory",
               "impact": "grep", "mcp": "mcp", "mcp_add": "mcp", "google": "google", "social": "social", "team": "team", "web_screenshot": "screenshot", "stock_photo": "photo", "generate_image": "image_gen", "edit_video": "video_edit", "animate_image": "video_gen", "generate_video": "video_gen", "mobile_env": "command", "wsl_env": "command", "mcp_search": "mcp", "inspect_media": "inspect", "speech_to_text": "transcribe", "text_to_speech": "speech", "sound_effect": "sound","save_catalog": "catalog",
               "places": "places", "external_agent": "external", "office": "office", "need_tools": "tools_open", "todo": "todo",
               **{n: "browser" for n in BROWSER_TOOLS}}


# Step kinds that are actions worth remembering in later turns (see _history).
ACTION_KINDS = {"photo", "image_gen", "video_gen", "video_edit", "inspect", "speech", "sound", "transcribe", "file", "edit", "delegate", "memory", "mcp", "google", "social", "team", "command", "process", "document", "delete", "skill", "search", "fetch", "visual", "screenshot", "catalog", "browser", "external", "office"}
