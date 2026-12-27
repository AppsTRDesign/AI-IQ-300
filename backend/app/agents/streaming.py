"""One model turn as it streams: reasoning, text, tool calls (native or tag protocol), live steps, stalls, loops and very long reasoning.

Split out of orchestrator.py (round 2026-11-20); every name here is re-exported there."""
from __future__ import annotations

import asyncio
import json
import re
import sys
import time

from .. import netwatch, tokens
from ..config import load_settings
from ..llm import memguard, router
from ..llm.providers import ProviderError
from ..tools.registry import TOOLS
from .stream_parser import THINK_OPENERS, StreamSplitter, parse_tool

# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from .prompts import HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, SCREENSHOT_RULE, ENV_SECTION, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import error_playbook, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, CORE_TOOLS, GROUP_TOOLS, GROUPED, FENCE, CMD_START, FILE_NAME, ACTION_ECHO, CLAIMED_FILE, FOREIGN_SCRIPT, LATIN_LANGS, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401
from .learning import CTX_RATIO, LAST_REAL, _learn_ratio, _learn_speed, _shown_tokens, learn_text, text_ratio  # noqa: F401
from .runstate import Run, _emit, _step  # noqa: F401
from . import steering
from .guards import _loop_cut  # noqa: F401
from .continuity import WRITERS, _drop_partial_file, _file_loop_check, _persist_partial, finished_calls  # noqa: F401


TOOL_NAMES = TOOLS.keys()  # also recognized when a model writes a tool as its own tag


# Cross-turn reasoning repetition (see handle): probe length, how much of each earlier turn is kept, how many turns.
XTURN_PROBE = 600
XTURN_KEEP = 20000
XTURN_TURNS = 8


class Flow:
    """The speed the user sees: the last seconds' own flow. Providers send in very different pieces: word by word, or (EVREN, a file's text) a
    second's burst after 5-12 s of silence while it wrote. A burst counts over the silence it was written in: it was thrown away, so the meter
    stood still and grey for the whole file (user, 2026-12-26). A pause after which only a little comes was a wait, and says nothing about the speed."""
    PART, SPAN, PAUSE, BURST = 0.5, 8.0, 2.5, 400

    def __init__(self) -> None:
        self.parts: list[list[float]] = []  # [when it began, characters]

    def add(self, n: int, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        if self.parts and now - self.parts[-1][0] < self.PART:
            self.parts[-1][1] += n
            return
        self.parts.append([now, n])
        del self.parts[:-60]

    def rate(self) -> float | None:
        """Tokens a second (about 3.5 characters each)."""
        chars = secs = 0.0
        for before, part in zip(self.parts[-2::-1], self.parts[:0:-1]):
            gap = part[0] - before[0]
            if gap > self.PAUSE and part[1] < self.BURST:
                break
            chars, secs = chars + part[1], secs + gap
            if secs >= self.SPAN:
                break
        return round(chars / 3.5 / secs, 2) if secs >= 1 and chars else None

    def hold(self) -> float:
        """Seconds the figure stands until the next piece can be expected."""
        gaps = [b[0] - a[0] for a, b in zip(self.parts[-6:], self.parts[-5:])]
        return min(25.0, max([3.0, *(g * 2 for g in gaps)]))


def _ws(text: str) -> str:
    return " ".join(text.split())


PREP_NAME = re.compile(r'<function\s*=\s*["\']?([\w.-]+)|<tool\s+name="([\w.-]+)"|"name"\s*:\s*"([\w.-]+)"|<tool_call>\s*([\w.-]+)\s*<arg_key>')


async def _stream_turn(run: Run, model: str, messages: list[dict], visible: list[str],
                       opts: dict, *, work_tools: bool = False) -> tuple[str, list[str], list[dict]]:
    """Stream one model turn. Returns (raw_text, tag_tool_blocks, native_tool_calls)."""
    from .task_record import limit_request
    opts = limit_request(run, messages, opts)
    # Some providers ignore max_tokens. Count only the streamed delta, including tool arguments.
    room = getattr(run, "output_room", 0)
    metered = 0
    fragments = []
    buffered = 0
    splitter, raw, tags, calls = StreamSplitter(TOOL_NAMES), [], [], []
    run.model = model
    think_id = None
    thinking: list[str] = []
    think_at = [0.0]  # last time the live reasoning step was sent
    prep_id, prep_at = None, 0.0

    got_output = False  # anything received yet (else silence = prompt processing / model loading)
    thinking_live = False
    think_span = [0.0, 0.0]  # first / last reasoning chunk of this turn
    t_req = time.monotonic()
    if run.perf["prep_ms"] is None:
        run.perf["prep_ms"] = (t_req - run.t0) * 1000
    turn = {"tool_offer": {**getattr(run, "tool_offer", {}), "calls": []}, "model": model, "wait_ms": None, "total_ms": 0.0, "in_tokens": int(run.prompt_est or 0),
            # short signature of the system prompt and the offered tool set: a change between turns explains a
            # local prompt-cache miss in the trace (night run 2026-12-08)
            "sig": getattr(run, "prompt_sig", ""),
            # B8: reasoning switched off for this turn (some chat templates then change the prompt's first lines)
            "think_off": opts.get("think") is False or bool(opts.get("no_think"))}
    if run.cache_diag:  # KV plan 1.5: the first request of the task says what of the previous prompt was reusable
        turn["cache"], run.cache_diag = run.cache_diag, None
    # Output speed (tokens per second): characters written since the first token, ~3.5 per token, replaced by the
    # provider's own output count at the end. Cheap: a counter per event, no tokenizer on the stream.
    gen = {"prose_chars": 0, "chars": 0, "t1": None, "out": None}
    local_work = work_tools and router.is_local(model)
    local_cap = min(THINK_CAP, max(LOCAL_THINK_CAP, int((opts.get("max_tokens") or 0) * 2.4)))
    blank = {"n": 0, "since": 0.0}  # whitespace streamed since the last visible character

    flow = Flow()
    came, tps_now = flow.add, flow.rate

    def meter(quiet: bool = False) -> None:
        """The live speed, one tiny event a second; in a silence once more when the burst before it was not counted to its end."""
        now = time.monotonic()
        if quiet and out["tool"]:  # a call's text is being written; this provider sends it in one piece at the end (EVREN: 42 s of silence):
            v = tps_now() or run.__dict__.get("tps_last")  # the model works, so its last measured speed stays lit
            if v:
                gen["sent"] = now
                _emit(run, "speed", tps=v, hold=5.0)
            return
        if (quiet or now - gen.get("sent", 0.0) >= 1.0) and (v := tps_now()) and not (quiet and v == gen.get("shown")):
            gen["sent"], gen["shown"], run.__dict__["tps_last"] = now, v, v
            _emit(run, "speed", tps=v, hold=round(flow.hold(), 1))

    def tps_turn() -> float | None:
        if not gen["t1"] or gen["chars"] < 40:
            return None
        secs = time.monotonic() - gen["t1"]
        return round(gen["chars"] / 3.5 / secs, 2) if secs > 0.5 else None

    def think_tps() -> float | None:
        """Sorun 52: the reasoning's own characters over its own time. The whole turn's clock also held the time the
        provider wrote a file silently: "0.76 tokens/s" for a model at its normal speed. Nothing for a tiny thought."""
        chars, secs = out.get("think_len", 0), think_span[1] - think_span[0]
        return round(chars / 3.5 / secs, 2) if chars >= 200 and secs > 1 else None
    # Live context: the prompt plus what the model has written so far that the next request will carry (text, tool
    # arguments), so the meter moves during a long file instead of jumping at the end. Reasoning is left out: it is
    # not sent again, so counting it made the meter fall back (6K -> 5K) when the next request's real size arrived.
    base = run.session.get("context_used") or 0
    out = {"native_think": [], "tool": 0, "at": 0.0, "real": False, "n": 0, "done": [0, 0]}

    def grow() -> None:
        meter()
        now = time.monotonic()
        if out["real"] or now - out["at"] < 0.5:
            return
        out["at"] = now
        # Counted incrementally (only the pieces that arrived since the last update): re-tokenizing the whole
        # output twice a second made long answers and file writes slower the longer they got.
        for i, parts in enumerate((raw, out.get("inline_thinking", []))):  # all text, minus the <think> part of it
            if len(parts) > out["done"][i]:
                out["n"] += (1 if i == 0 else -1) * tokens.count("".join(parts[out["done"][i]:]))
                out["done"][i] = len(parts)
        written = out["n"] + out["tool"] * 2 // 7  # streamed tool arguments (JSON/code): ~3.5 characters per token
        # The same conversion as every other count of the meter, and never past the window: the next request carries
        # at most what fits (the meter stood at 100%+ after a long file, 2026-12-09).
        used = base + int(written * text_ratio(model))
        if (win := getattr(run, "ctx_window", 0)) > 0:
            used = min(used, win)
        if used != run.session.get("context_used"):
            run.session["context_used"] = used; run.ctx_peak = max(run.ctx_peak, used)
            # plan 7 (2026-12-09): the request (base) and what was written since (out) come with the count, so the
            # panel's parts add up to the header while the model writes
            _emit(run, "context", used=used, base=base, out=max(0, used - base))

    def prepare(name: str | None, chars: int = 0, seconds: int = 0, force: bool = False) -> None:
        """Live 'preparing <tool>' step while the model is still writing a tool call (throttled)."""
        nonlocal prep_id, prep_at
        now = time.monotonic()
        if prep_id and not force and now - prep_at < 0.35:
            return
        prep_at = now
        run.partial = {"name": name, "chars": chars, "seconds": seconds}
        # What the model is doing right now, for the live step: waiting for the first token (the provider reads the
        # prompt), thinking, writing a tool call whose text streams in, or writing one the provider sends at the end.
        phase = ("first" if not got_output else "tool_stream" if chars else
                 ("tool_silent" if opts.get("tools") and not router.streams_tool_args(model) else "stalled")
                 if name == "tool" else "writing")
        if phase == "stalled" and thinking and not "".join(visible).strip() and not _mid_sentence("".join(thinking)):
            # Silence right after the reasoning is the model composing its answer / call (EVREN sends a call only when
            # complete), not a busy provider: "it may be busy" while it was thinking confused the user.
            phase = "after_think"
        elif phase == "stalled" and thinking and not "".join(visible).strip():
            phase = "think_stalled"  # the reasoning stopped mid-sentence: shown as such, not as "finished thinking"
        # The user must always see what is going on: the file being written and its size so far, or for a provider
        # that sends the call only at the end, how long nothing has come and when the app switches to streaming.
        target = _partial_target(run)
        preview = _doc_preview(run) if phase == "tool_stream" else ""
        # An overloaded provider can pause for minutes and still finish: it is not cut early (that only made it think
        # again from the start); the step says how long nothing came and when the stream timeout would retry.
        stall_in = (max(0, int(router.silence_limits(False)[1]) - seconds)
                    if phase in ("stalled", "after_think", "think_stalled") and not router.is_local(model) else None)
        prep_id = _step(run, "prepare", name or "tool", "running",
                        data={"tool": name, "chars": chars, "seconds": int(now - t_req), "idle": seconds, "phase": phase,
                              "prompt_tokens": _shown_tokens(run.prompt_est, model), "model": model,
                              "thought": sum(len(x) for x in thinking), "target": target, "stall_in": stall_in,
                              "probe": getattr(run, "probe", None), "tps": tps_now(),
                              "local": router.is_local(model), **({"preview": preview} if preview else {})}, step_id=prep_id)

    def end_thinking() -> None:
        nonlocal thinking_live
        if think_id and thinking_live:
            thinking_live = False
            _step(run, "thinking", "thinking", "done", "".join(thinking)[-30000:], step_id=think_id,
                  data={"tps": think_tps(), "model": model})  # the whole thought when it ends (its speed stays for the steps export)

    def handle(kind: str, text: str) -> None:
        nonlocal think_id, thinking_live
        if kind in ("visible", "thinking"):
            gen["prose_chars"] += len(text)
        if kind == "visible":
            end_thinking()
            if run.hold:
                run.hold = False
                _emit(run, "reset_text")
            visible.append(text)
            out["visible_len"] = out.get("visible_len", 0) + len(text)
            if first_look := run.__dict__.get("handover"):  # the pages are opened first, the answer is shown after that
                first_look.wrote(out["visible_len"])
                prepare(None, out["visible_len"])
            else:
                _emit(run, "delta", text=text)
            if out["visible_len"] > VISIBLE_CAP and not tags and not calls and run.overthought < 2:
                # One reply of plain text far beyond any answer, with no tool call: nemotron-3.5-super streamed 8.6 MB
                # for 20 minutes in the first turn of a task (benchmark 2026-12-09, l4_bug_report). Cloud requests
                # carry no max_tokens (NVIDIA cuts streams that do), so nothing else ends such a turn.
                run.overthought += 1
                visible[:] = ["".join(visible)[:VISIBLE_KEEP]]  # the start is the sound part; 64K back would cost a turn
                _emit(run, "reset_text")
                _emit(run, "delta", text=visible[0])
                _step(run, "note", "loop", "done", ui_text(
                    opts.get("lang") or load_settings().get("language") or "en", "ai_note_runaway_text"))
                raise ProviderError("looping", "very long reply without an action; continuing from its text")
        elif kind == "thinking":
            thinking.append(text)
            thinking_live = True
            out["think_len"] = out.get("think_len", 0) + len(text)
            cap = local_cap if local_work else THINK_CAP
            since = out.setdefault("think_t0", time.monotonic())
            if not local_work and time.monotonic() - since > THINK_S and router.profile(run.model).get("effort") not in ("high", "xhigh", "max"):
                cap = 0  # a slow cloud model: minutes of thought before one action, whatever its length (finding 521)
            if ((local_work or opts.get("tools")) and out["think_len"] > cap and not tags and not calls
                    # local: a long task has many turns to keep moving. Whoever worked since the last cut may be cut again: twice for a whole
                    # task was used up in the first quarter of an app, and its third thought went on for ten minutes (2026-12-26)
                    and (run.overthought < (4 if local_work else 2) or "cut_at" in run.__dict__
                         and any((s.get("data") or {}).get("tool") for s in run.steps[run.__dict__["cut_at"]:]))
                    and len("".join(visible).strip()) < 200):  # a line of text before the reasoning is no action either
                # Reasoning for many minutes without acting (40-60K characters: the same version question weighed
                # again and again, "you think too much" from the user). What it has so far goes along and the next
                # request goes without reasoning. Only the length is known here, so nothing more is claimed.
                run.overthought += 1
                run.__dict__["think_cut"], run.__dict__["cut_at"] = "long", len(run.steps)
                raise ProviderError("think_time", "the reasoning reached its length limit; continuing from it")
            past = run.__dict__.get("past_thinking")
            if (past and not tags and not calls and out["think_len"] >= 2 * XTURN_PROBE
                    and out["think_len"] - out.get("xturn_at", 0) >= XTURN_PROBE
                    and run.__dict__.get("xturn_cuts", 0) < 4):
                # The same reasoning as an earlier turn of this task, word for word (live factory run 2026-12-17:
                # turn 140 repeated turn 132's 9,000 characters about a "bug" that was its own seed data). Each turn
                # alone was no loop, so nothing cut it until the length limit. 600 identical characters are never a
                # new thought: the turn is cut now, as a reasoning loop.
                out["xturn_at"] = out["think_len"]
                probe = _ws("".join(thinking)[-XTURN_PROBE:])
                if len(probe) >= XTURN_PROBE // 2 and any(probe in p for p in past):
                    run.__dict__["xturn_cuts"] = run.__dict__.get("xturn_cuts", 0) + 1
                    run.overthought += 1
                    run.__dict__["think_cut"] = True
                    _step(run, "note", "loop", "done", ui_text(
                        opts.get("lang") or load_settings().get("language") or "en", "ai_note_overthink"))
                    raise ProviderError("looping", "the same reasoning as an earlier turn; continuing from the files")
            think_span[1] = time.monotonic()
            think_span[0] = think_span[0] or think_span[1]
            # At most 4 updates a second: joining the whole reasoning and sending 6 KB on every token made long
            # thinking (deepseek: thousands of tokens) slower and slower, on the server and in the browser.
            now = time.monotonic()
            if think_id is None or now - think_at[0] >= 0.1:  # 10 updates a second: fast models read live
                think_at[0] = now
                think_id = _step(run, "thinking", "thinking", "running", "".join(thinking)[-6000:], step_id=think_id,
                                 data={"tps": think_tps()})
        elif kind == "tool_incomplete" and run.truncated and run.truncated.get("name"):
            # The provider cut this call off (output limit): closing it and running it wrote a cut file as if it
            # were whole. Its streamed part stays in run.partial_tag for _salvage (saved part + "continue with
            # append"); a call the model simply never closed at a normal end still runs below.
            pass
        elif kind in ("tool", "tool_incomplete"):
            tags.append(text)
        elif kind == "retract":  # what was shown was reasoning (a lone </think> arrived): take it back
            visible.clear()
            _emit(run, "reset_text")

    # Connection check while the stream is silent (the user's "is it still working or did it drop?"): see router.ping.
    probe = {"task": None, "res": None, "idle": 0, "gap": 0.0, "last": time.monotonic()}

    async def _liveness(secs: int, keepalive: int | None = None) -> None:
        if router.is_local(model):
            return  # a local server is silent while it reads a long prompt on the CPU; nothing to probe
        if secs < probe["idle"]:  # data came in between: a new silence, a new probe
            if probe["task"] and not probe["task"].done():
                probe["task"].cancel()
            probe.update(task=None, res=None)
        probe["idle"] = secs
        if probe["task"] is None:
            if secs >= (wd("probe_after") if got_output else wd("probe_first")):
                probe["task"] = asyncio.create_task(router.ping(model))
                run.probe = {"state": "checking", "ms": 0}
            return
        if probe["res"] is None:
            if not probe["task"].done():
                return
            probe["res"] = probe["task"].result()
            probe["res_at"] = time.monotonic()
            run.probe = {"state": probe["res"]["state"], "ms": probe["res"]["ms"]}
        res = probe["res"]
        if res["state"] == "down":
            if not await netwatch.check_now():
                raise ProviderError("network", "this computer lost its internet connection (connection lost)")
            raise ProviderError("unavailable", f"{model}: unreachable - a new request does not get through either "
                                               f"({res['error'][:160]})")
        if res["state"] == "sick":
            raise ProviderError("server", f"{model}: the provider answers a new request with a server error "
                                          f"({res['error'][:160]}); this stream will not come back")
        # The model is still working only if the provider is slow too, or it sends this request's tool call whole at
        # the end (then silence is normal while it writes). A provider that answers at once while every part of this
        # stream would arrive live has lost the stream: continue where it stopped instead of waiting 300 s.
        streams_all = not opts.get("tools") or router.streams_tool_args(model)
        if keepalive is not None and keepalive < 30:
            # The server keeps sending keep-alives on THIS connection: the request is open and queued / generating
            # on its side, so it is not lost (cutting it only made the model start over).
            return
        # A live stream's own pace decides: EVREN sends a file's arguments in batches 5-12 s apart and pauses longer
        # under load; 4 x the longest gap (48 s) cut healthy streams, and every retry re-read the whole prompt.
        pcut = wd("probe_cut")
        cut = max(pcut, min(240.0, probe["gap"] * 8)) if got_output else max(pcut, PROBE_CUT_FIRST)
        if got_output and probe.get("kind") == "thinking":
            # Reasoning arrives token by token: a thought frozen mid-sentence for a minute while a new request is
            # answered has lost its stream (90 s of a frozen half sentence looked like a crashed app).
            cut = max(min(60.0, pcut), min(120.0, probe.get("tgap", 0.0) * 6))
        elif got_output and probe.get("kind") == "text":
            # The final answer: EVREN pauses 45 s+ in the middle of an answer and then goes on (a 45 s cut showed
            # "the stream stopped, continuing" twice on one answer). Its own pace x 6, at least PROBE_CUT (90 s).
            cut = max(pcut, min(150.0, probe.get("tgap", 0.0) * 6))
        # A provider that sends a tool call whole may be silent while it writes one: it gets 3 x longer (at most
        # 90 s, not the 300 s stream timeout) before the lost stream is continued.
        if res["state"] == "alive" and secs >= (cut if streams_all else min(cut * 3, 240)):
            if time.monotonic() - probe.get("res_at", 0) > 15:
                # The "alive" answer is older than this silence's end: ask again right before cutting, so a provider
                # that just became slow (busy, still generating for us) is not taken for a lost stream.
                probe.update(task=asyncio.create_task(router.ping(model)), res=None)
                run.probe = {"state": "checking", "ms": 0}
                return
            run.stalls += 1
            raise ProviderError("stalled", f"{model}: this stream sent nothing for {secs} s while the provider "
                                           f"answered a new request in {res['ms'] / 1000:.1f} s - the stream was lost "
                                           "(connection check); continuing where it stopped")

    loop_check = [0]
    local_name = model.partition(":")[2] if router.is_local(model) else ""
    stream = router.stream_chat(model, messages, opts, cancel=run.cancel,
                                on_fallback=lambda m: _step(run, "fallback", m, detail="cloud fallback"))
    try:
        async for evt in stream:
            t = evt["type"]
            if run.steer:  # a message of the user waits: read now while the model only thinks (see steering.py)
                wondering = (t == "thinking" or t == "idle" and not got_output
                             or t == "text" and bool(splitter.open) and splitter.open[0] in THINK_OPENERS)
                acting = not wondering or bool(tags or calls or run.partial_tag or run.partial_args
                                               or "".join(visible).strip())
                # Between two files of one reply: the finished ones run now and the message is read, instead of after
                # the last file of the reply (EVREN, 2026-12-23: three files in one reply, 90 s of waiting).
                opened = evt.get("name") if t == "tool_call_start" else None
                if t == "text" and tags and splitter.open and len(splitter.buf) < 300:
                    m = PREP_NAME.search(splitter.buf)
                    opened = next((g for g in m.groups() if g), None) if m else None
                between = opened in WRITERS and bool(tags or calls or run.partial_args)
                if between:
                    calls += finished_calls(run, calls)
                    if not (tags or calls):
                        between = False
                if (between or steering.cut_due(run, acting)) and not re.search(r"</html>\s*$", splitter.buf[-40:], re.I):  # (whole: it closes now)
                    calls += finished_calls(run, calls)
                    if tags or calls:
                        # calls of this turn are complete: they run, then the message is read; one still being written
                        # is not run as if it were whole - its part is kept (see where the message is taken)
                        run.truncated = {"name": "write_file", "by": "user"}
                        if between:  # the next file has only its name so far: nothing of it to keep
                            run.partial_args, run.partial_tag = {}, ""
                        break
                    raise ProviderError("steered", "the user sent a message; the task goes on with it")
            if local_name and memguard.pressure(local_name):
                # RAM (or VRAM) is critically low: this request stops here, what was written is kept, and the task
                # goes on in a smaller window (see the 'memory' branch in execute). The model stays loaded.
                raise ProviderError("memory", "free memory is critically low; the task continues in a smaller window")
            if t == "idle":
                meter(quiet=True)
                if run.__dict__.get("switch_to"):
                    raise ProviderError("user_switch", f"{model}: the user moved the task to a faster model")
                if (got_output and evt["seconds"] >= CAP_QUIET and (cap := router.request_cap(model))
                        and probe["last"] - t_req >= cap * 0.9):
                    # This provider ends every request after ~cap s (measured on earlier requests) and this one has
                    # reached it: the stream will not come back. Continued at once instead of after 90 s of silence.
                    run.stalls += 1
                    raise ProviderError("stalled", f"{model}: the provider ends a request after about {int(cap)} s "
                                                   f"(measured) and this one reached it; continuing where it stopped")
                if evt["seconds"] >= 6 and not router.is_local(model) and not netwatch.is_online():
                    # The background watcher saw this computer go offline: a stream that went silent will not come
                    # back (it used to hang until the stall limit or the general timeout). What was written is kept;
                    # the task waits for the connection and continues on the same model (see execute).
                    raise ProviderError("network", "this computer lost its internet connection (connection lost)")
                await _liveness(evt["seconds"], evt.get("keepalive"))
                # Silence: either the prompt is still being processed, or the model is writing a tool call
                # (local servers stream nothing for those). Show it live instead of a frozen "thinking".
                # Once the answer started, a pause shorter than this stream's own rhythm is not news: closing the
                # live reasoning after 4 s cut it mid-sentence on screen, and "no data, it may be busy" showed on
                # every normal 5-12 s batch gap.
                quiet = 4 if not got_output else max(15, min(45, int(probe["gap"] * 2)))
                if evt["seconds"] >= quiet:
                    end_thinking()
                    streaming_args = bool(run.partial_args) and _call_open(run)
                    if streaming_args:
                        last = run.partial_args[max(run.partial_args)]
                        prepare(last.get("name"), out["tool"], seconds=evt["seconds"], force=True)
                    else:
                        prepare("tool" if got_output else "model", seconds=evt["seconds"], force=True)
                ka = evt.get("keepalive")
                if (got_output and evt["seconds"] >= wd("midcall_stall") and (_call_open(run) or run.partial_tag)
                        and not router.is_local(model) and not (ka is not None and ka < 30)):
                    # The file was streaming and the provider stopped in the middle of it (evren/deepseek waited
                    # 300 s for the general timeout). What was written is kept and the model continues from there.
                    run.stalls += 1
                    # (The protocol is not switched here: the arguments were streaming, so this provider streams
                    # tool calls; a pause mid-way is on its side and the text protocol pauses the same way. Switching
                    # rebuilt the whole prompt and made the model re-read and re-plan everything.)
                    raise ProviderError("stalled", f"the provider stopped for {int(evt['seconds'])} s in the middle "
                                                   "of a file; the written part is kept and continued")
                continue
            if got_output:  # the stream's own pace: its longest pause between real events so far
                _now = time.monotonic()
                if t in ("thinking", "text") and probe.get("kind") in ("thinking", "text"):
                    probe["tgap"] = max(probe.get("tgap", 0.0), _now - probe["last"])  # pace of plain tokens
                probe["gap"] = max(probe["gap"], _now - probe["last"])
                probe["last"] = _now
            else:
                probe["last"] = time.monotonic()
            if t in ("thinking", "text"):
                probe["kind"] = t
            elif t in ("tool_call_start", "tool_call_progress", "tool_call"):
                probe["kind"] = "tool"
            if probe["task"] is not None:  # data came: the silence is over
                if not probe["task"].done():
                    probe["task"].cancel()
                probe.update(task=None, res=None, idle=0)
                run.probe = None
            if not got_output and t in ("thinking", "text", "tool_call", "tool_call_start"):
                now = time.monotonic()
                turn["wait_ms"] = (now - t_req) * 1000
                if run.perf["first_ms"] is None:
                    run.perf["first_ms"] = (now - run.t0) * 1000
            got_output = got_output or t in ("thinking", "text", "tool_call", "tool_call_start")
            if t in ("thinking", "text"):
                gen["chars"] += len(evt.get("text") or "")
                came(len(evt.get("text") or ""))
                gen["t1"] = gen["t1"] or time.monotonic()
                _blank_check(blank, evt.get("text") or "", model, run)
            elif t in ("tool_call_start", "tool_call_progress"):
                gen["chars"] += len(evt.get("delta") or "")
                came(len(evt.get("delta") or ""))
                gen["streamed"] = gen.get("streamed") or bool(evt.get("delta"))
                gen["t1"] = gen["t1"] or time.monotonic()
                # Blank output inside a native call's arguments (JSON-escaped "\n\n\n..." or spaces between keys):
                # nemotron-3.5-super wrote 131,072 tokens of it in one turn (995 s) and the next request carried them.
                _blank_check(blank, re.sub(r"\\[nrt]", " ", evt.get("delta") or ""), model, run)
            elif t == "tool_call" and not gen.get("streamed"):
                # A provider that sends the call whole at the end (EVREN): its arguments are output too, or the speed
                # of a turn that only wrote a file showed nothing (or only the speed of its few words of text).
                gen["chars"] += len(json.dumps(evt.get("arguments") or {}, ensure_ascii=False))
                gen["t1"] = gen["t1"] or turn.get("t_first") or time.monotonic()
            if room and room < 128000:
                fragment = evt.get("text") if t in ("text", "thinking") else evt.get("delta")
                if t == "tool_call" and not gen.get("streamed"):
                    fragment = json.dumps(evt.get("arguments") or {}, ensure_ascii=False)
                if isinstance(fragment, str) and fragment:
                    fragments.append(fragment)
                    buffered += len(fragment)
                    if buffered >= min(1024, room - metered):
                        metered += tokens.count("".join(fragments))
                        fragments.clear()
                        buffered = 0
                        if metered >= room:
                            from .task_record import TaskBudgetStop
                            gen["out"] = metered
                            raise TaskBudgetStop(f"~{metered} / {room}")
            if t == "routed":  # F26: the model an auto router answered with (trace + family of the next request)
                turn["routed"] = evt["model"]
            elif t == "notice" and evt.get("code") == "images_dropped":  # F30: said, never silently lost
                _step(run, "note", run.role, "done", ui_text(
                    opts.get("lang") or load_settings().get("language") or "en", "ai_note_images_dropped", text=evt["text"]))
            elif t == "thinking_blocks":
                run.thinking_blocks = evt["blocks"]
            elif t == "truncated":
                # A text-protocol file cut by the output limit counts as a cut tool call (its written part is kept)
                run.truncated = evt if evt.get("name") or not run.partial_tag else {**evt, "name": "write_file"}
            elif t == "thinking":
                out["native_think"].append(evt["text"])
                handle("thinking", evt["text"])
                if gen["prose_chars"] - loop_check[0] > 800:
                    loop_check[0] = gen["prose_chars"]
                    thought = "".join(thinking)
                    cut = _loop_cut(thought)
                    tail = thought[-800:]
                    if cut is None and len(tail) >= 600 and sum(len(m[0]) for m in re.finditer(r"([^\W\d_])\1{2,}", tail)) > len(tail) * 0.6:
                        cut = thought[:-len(tail)]
                    if cut is not None:
                        thinking[:] = [cut]
                        out["native_think"] = [cut]
                        run.file_loops += 1
                        run.penalty_next = True  # one turn with a repeat penalty (Y3): only for a reasoning loop
                        raise ProviderError("looping", "repetition in reasoning; continuing from the last sound text")
                grow()
            elif t == "tool_call":
                calls.append(evt)
            elif t in ("tool_call_start", "tool_call_progress"):
                if evt.get("delta"):  # the call's arguments as they stream in: kept, so a dropped connection loses nothing
                    if t == "tool_call_progress":  # a second piece of the same call: this provider streams calls
                        router.mark_streams_tool_args(model)
                    slot = run.partial_args.setdefault(evt.get("index", 0), {"name": evt.get("name"), "args": []})
                    slot["name"] = evt.get("name") or slot["name"]
                    slot["id"], slot["extra"] = evt.get("id"), evt.get("extra")
                    slot["args"].append(evt["delta"])
                    slot["n"] = slot.get("n", 0) + len(evt["delta"])  # kept as it grows: summing every piece again on
                    # each delta made a 15K-token file write quadratic and slowed the stream (benchmark 2026-12-09)
                    _persist_partial(run)
                    _file_loop_check(run, loop_check)
                out["tool"] = max(out["tool"], evt.get("chars") or 0)
                grow()
                end_thinking()
                narration = "" if run.noted else "".join(visible).strip()  # joined again with every piece of a long file
                if first_look := run.__dict__.pop("handover", None):  # a call follows the text: it was no answer
                    first_look.drop()
                if narration and not run.noted:  # the text is a step note, not the answer: move it now
                    run.noted = True
                    run.hold = False
                    _emit(run, "reset_text")
                    _step(run, "note", run.role, "done", narration)
                prepare(evt.get("name"), evt.get("chars", 0))
            elif t == "usage" and (evt.get("input") or evt.get("output")):
                for source, field in (("eval_duration", "provider_gen_ms"), ("prompt_eval_duration", "prefill_ms"),
                                      ("load_duration", "load_ms")):
                    if evt.get(source):
                        turn[field] = evt[source]
                if evt.get("input"):  # the provider's own prompt count replaces the estimate
                    # Tokenizers differ by about +-40%; a much smaller count is a cached prompt (only new tokens
                    # evaluated, e.g. Ollama), which says nothing about the size: keep the scaled estimate then.
                    # Ollama ("partial") counts only the part it did not reuse from its cache: such a count is a
                    # lower bound. The real ratio is then the largest one seen (a cached count can only be smaller),
                    # and a count below it is a cache hit, sized with that ratio.
                    r = evt["input"] / run.prompt_est if run.prompt_est else 1.0
                    known = CTX_RATIO.get(model)
                    # A partial count (Ollama) below 85% of the estimate is a cache hit even when no ratio is known
                    # yet: taken as the size, it pulled the meter down step by step during a task (42% -> 20% ...)
                    # and taught the model's ratio a too-small value, so every later number was too low.
                    cached = evt.get("partial") and run.prompt_est > 500 and r < (known or 1.0) * (0.95 if known else 0.85)
                    if cached:
                        # the size shown before the request: the last full count plus what was added since
                        run.session["usage_input"] = base = run.prompt_real or int(run.prompt_est * (known or 1.0))
                    else:
                        run.session["usage_input"] = base = evt["input"]
                    turn["in_tokens"] = base  # prompt size of this request: wait time is read against it (trace)
                    # H1: how much of the prompt came from the provider's cache and how much was read again. Ollama
                    # reports only the part it evaluated (partial): the rest of the prompt was reused.
                    if evt.get("partial"):
                        fresh = int(evt["input"])
                        turn["fresh_tokens"], turn["cached_tokens"] = fresh, max(0, int(base) - fresh)
                    else:
                        hit = int(evt.get("cached") or 0)
                        turn["cached_tokens"], turn["fresh_tokens"] = hit, max(0, int(evt["input"]) - hit)
                    if not cached:
                        LAST_REAL[run.session["id"]] = (model, evt["input"])
                        if (was := run.anchor) and was[0] == model:
                            learn_text(model, run.prompt_est - was[1], evt["input"] - was[2])
                        run.anchor = (model, run.prompt_est, evt["input"], run.fixed_est - run.ctx_sent,
                                      run.ctx_whole + run.workmem_tok)
                        if run.prompt_est > 500 and r <= 1.6 and not (evt.get("partial") and known and r < known):
                            _learn_ratio(model, r)
                if evt.get("output"):  # final count: no more estimates for this turn
                    out["real"] = True
                    gen["out"] = evt["output"]
                output = evt.get("output") or 0
                # Reasoning is not sent again, so it is not part of the next request: left out (reported by the
                # provider, else the streamed thinking in this model's units).
                think_tok = evt.get("reasoning") or _shown_tokens(tokens.count("".join(thinking)), model)
                if output:
                    output -= think_tok
                sent = run.session.get("usage_input") or base
                used = sent + max(0, output)
                if (win := getattr(run, "ctx_window", 0)) > 0:
                    used = min(used, win)
                run.session["context_used"] = used; run.ctx_peak = max(run.ctx_peak, used)
                _emit(run, "context", used=used, base=sent, out=max(0, used - sent))  # plan 7
            elif t == "text":
                raw.append(evt["text"])
                grow()
                for kind, text in splitter.feed(evt["text"]):
                    handle(kind, text)
                    if kind == "thinking":
                        out.setdefault("inline_thinking", []).append(text)
                    if kind == "tool":
                        gen["call_at"] = gen["chars"]
                        gen["raw_at_call"] = len(raw)  # chunks up to the end of the latest complete call
                # Calls are written and the model keeps going without another one (nemotron-3.5-super: 15 calls, then
                # minutes of output up to the 131,072-token limit): the stream ends here and the calls run now; their
                # results are what the rest of its writing needed anyway.
                if (gen.get("call_at") is not None and not splitter.open
                        and gen["chars"] - gen["call_at"] > AFTER_CALL_CHARS):
                    # What was cut is kept in the step's data (the trace): the local 15-minute turn of p1r2
                    # (2026-12-11) could not be explained afterwards, the text it wrote was nowhere.
                    after = "".join(raw[gen.get("raw_at_call") or 0:])
                    _step(run, "note", "loop", "done", ui_text(
                        opts.get("lang") or load_settings().get("language") or "en", "ai_note_after_calls"), data={"cut_chars": len(after), "cut_head": after[:3000],
                                                 "cut_tail": after[-1500:] if len(after) > 3000 else ""})
                    break
                # A model stuck in a loop writes the same paragraph again and again (dozens of times, minutes of
                # tokens): checked every ~800 new characters; the stream is ended and the repeats are removed.
                size = gen["prose_chars"]
                if size - loop_check[0] > 800:
                    loop_check[0] = size
                    looped = False
                    for part in (visible, thinking):
                        cut = _loop_cut("".join(part))
                        if cut is not None:
                            looped = True
                            part[:] = [cut]
                            if part is visible:
                                _emit(run, "reset_text")
                                _emit(run, "delta", text=cut)
                    if looped:
                        run.file_loops += 1  # counted only: no repeat penalty for files and code (Y3)
                        lang_ = opts.get("lang") or load_settings().get("language") or "en"
                        # Also when the visible answer had barely started: ending there left a one-word answer ("Ak").
                        if ((opts.get("tools") or len("".join(visible).strip()) < 60)
                                and not tags and not calls and run.file_loops <= 4):
                            # In a task the loop is not the end of the work: ending the answer there made the app ask
                            # for the open to-dos, and the model, confused, closed them or looped again. The repeats
                            # are gone; the request is redone like a pause - the sound reasoning is carried over,
                            # the written part of the answer is kept, and the next request has a repeat penalty.
                            _step(run, "note", "loop", "done", ui_text(
                                lang_, "ai_note_loop_retry"))
                            raise ProviderError("looping", "the model's output turned into a repetition / word salad; "
                                                           "the repeats were removed and it continues from before them")
                        _step(run, "note", "loop", "done", ui_text(
                            lang_, "ai_note_loop"))
                        break  # ends the stream (the request is closed)
                if splitter.open and splitter.open[0] not in THINK_OPENERS:
                    # The model has stopped reasoning and writes a call (a file streaming in the text protocol): the
                    # live thought closes now. It stayed "thinking" for the whole 5-minute file before, and its time
                    # then counted the file writing as thinking.
                    end_thinking()
                    m = PREP_NAME.search(splitter.buf[:600])  # the tool name is at the start: not the whole file every chunk
                    prepare(next((g for g in m.groups() if g), None) if m else None, len(splitter.buf))
                    run.partial_tag = splitter.buf  # a tag call being written (text protocol): kept for a drop
                    _persist_partial(run)
                    _file_loop_check(run, loop_check)
        if not (run.truncated and run.truncated.get("name")) or run.truncated.get("by") and not (run.partial_args or run.partial_tag):
            if calls or run.partial_args or run.partial_tag:  # the call arrived complete: nothing to recover
                _drop_partial_file(run.session["id"])
            run.partial_tag = ""
            run.partial_args = {}
        # (an output limit cut the call: its streamed part stays for _salvage, which keeps the written file)
        for kind, text in splitter.flush():
            handle(kind, text)
        if not tags and not calls and (out["native_think"] or thinking) and not "".join(visible).strip():
            # Some models (GLM on Cloudflare) write the tool call into the reasoning channel and send nothing
            # else: take the call from there instead of ending the turn with an empty reply. Also inside a <think>
            # block of the text (EVREN / NVIDIA in the text protocol: "my last replies were empty", eight times).
            inner = StreamSplitter(TOOL_NAMES)
            found = [x for k, x in inner.feed("".join(out["native_think"]) or "".join(thinking)) + inner.flush()
                     if k == "tool"]
            tags.extend(b for b in found if parse_tool(b, TOOL_NAMES))
            if found and think_id:  # the shown reasoning keeps its words, not the raw call syntax
                shown = "".join(thinking)
                for b in found:
                    shown = shown.replace(b, "")
                _step(run, "thinking", "thinking", "done", shown.strip()[-30000:], step_id=think_id,
                      data={"tps": turn.get("tps") or tps_turn()})
    except ProviderError as e:
        # A long stream that broke off (silence cut, connection closed): how long it had streamed is noted, so a
        # provider that ends every request after a fixed time is recognised (see router.request_cap).
        if e.code in ("stalled", "unavailable", "server", "timeout") and got_output and gen["chars"] > 8000:
            router.note_request_break(model, probe["last"] - t_req)
        if e.code not in TRANSIENT:
            raise
        calls += finished_calls(run, calls)
        if not (tags or calls):
            raise
        # The calls written to their end run now; a file that was cut is continued from its saved part (next turn).
        run.truncated = {"name": "write_file", "by": "connection"}
    finally:  # never leave a spinning step behind, also when the turn fails or is cancelled
        if probe["task"] is not None and not probe["task"].done():
            probe["task"].cancel()
        run.probe = None
        try:
            await stream.aclose()  # a stream left early (loop guard) closes its request and frees its slot now
        except Exception:
            pass
        turn["total_ms"] = (time.monotonic() - t_req) * 1000
        if turn["wait_ms"] is None:
            turn["wait_ms"] = turn["total_ms"]
        if gen["t1"] or turn.get("provider_gen_ms"):
            gen_s = turn["provider_gen_ms"] / 1000 if turn.get("provider_gen_ms") else max(0.001, time.monotonic() - gen["t1"])
            out_tok = gen["out"] or int(gen["chars"] / 3.5)
            turn["out_tokens"] = out_tok
            if out_tok >= 8 and gen_s >= 0.3:
                turn["out_tokens"], turn["gen_ms"] = out_tok, gen_s * 1000
                turn["tps"] = round(out_tok / gen_s, 2)
                run.tps = turn["tps"]
                _emit(run, "speed", tps=run.tps)
        if got_output:
            # Reading speed (ms per 1K prompt tokens): measured on every streamed turn. It sat behind an `elif` of the
            # output-speed branch, so a normal stream never measured it and Settings > Models showed "Read / 1K" empty
            # (U3, 2026-12-09). Only the part the provider really read counts: tokens served from its cache cost no
            # reading time, and counting them made a cached cloud turn look very fast.
            read_tokens = turn.get("fresh_tokens")
            if read_tokens is None:
                read_tokens = int(run.prompt_est * CTX_RATIO.get(model, 1.0))
            _learn_speed(model, turn["wait_ms"], int(read_tokens))
        run.perf["turns"].append(turn)
        if prep_id:  # the real tool steps replace the placeholder
            run.steps = [s for s in run.steps if s["id"] != prep_id]
            _emit(run, "step_remove", step_id=prep_id)
        end_thinking()
        # Kept for a retry if this turn broke off (see _carry_thinking): the plan is not thought out a second time.
        run.last_thinking = "".join(thinking)
        broke_off = sys.exc_info()[1]
        # for the cross-turn repetition check (see handle): turns that came through or that the app cut as a loop.
        # Not a turn a connection drop broke: its retry is the same request and may start with the same words.
        if len(run.last_thinking) >= XTURN_PROBE and (broke_off is None or getattr(broke_off, "code", "") == "looping"):
            past = run.__dict__.setdefault("past_thinking", [])
            past.append(_ws(run.last_thinking[-XTURN_KEEP:]))
            del past[:-XTURN_TURNS]
        run.think_secs = (think_span[1] - think_span[0]) if think_span[0] else 0.0
    if tags and (run.truncated or {}).get("by") and gen.get("raw_at_call"):
        raw = raw[:gen["raw_at_call"]]  # the cut call is told apart (_salvage): not left unclosed in the history
    return after_calls_cut(raw, gen.get("raw_at_call")), tags, calls


AFTER_CALL_KEEP = 1500  # a short closing sentence after the calls stays; a long tail does not


def after_calls_cut(raw: list[str], at: int | None) -> str:
    """The turn as it goes into the history. Text a model wrote after its last complete tool call was written before
    it saw any result: a guess, often made-up results or the next steps "done" (nemotron: 38K tokens of history after
    five small reads, half of it such tails). A short closing sentence is kept; a long tail is left out - the
    results come next and the model goes on from them."""
    text = "".join(raw)
    if at is None:
        return text
    head = "".join(raw[:at])
    return head if len(text) - len(head) > AFTER_CALL_KEEP else text


# A busy or briefly failing provider (HTTP 503/429/5xx, timeouts) is retried with growing waits instead of
# ending a long task; quota/auth errors are not transient and end the run at once.
TRANSIENT = {"overloaded", "rate_limit", "server", "bad_gateway", "timeout", "network", "unavailable", "stalled",
             "looping"}


# Characters of reasoning in one turn with no action before it is cut and acted on (twice per task). Measured on
# 2026-12-22 on 243 cloud turns that acted: 240 stayed under 20,000 (the other three went over the same doubt about a
# tool missing from the list); at 48,000 a small website cost EVREN's DeepSeek 537 s of thought and no file.
THINK_CAP = 30000
THINK_S = 150  # the same in seconds for a cloud model; whoever chose a high level gets the time it needs
# A local model may think until most of the room left in its window is used (local_cap: about 2.4 characters a token),
# never less than this. At a fixed 6,000 characters a cut came after 92 s and cost 70 s of reading the prompt again plus
# 30 s of the same thought (user's task, 2026-12-22): the limit made the task longer, not shorter.
LOCAL_THINK_CAP = 6000
VISIBLE_CAP = 64000  # characters of plain reply text in one turn with no tool call before it is cut (twice per task)
VISIBLE_KEEP = 6000  # of which the start is kept and continued


MIDCALL_STALL = 150  # a file that was streaming and stopped this long mid-way: salvaged and continued (EVREN pauses 60 s+ under load)
CAP_QUIET = 12  # silence (s) that ends a stream which reached its provider's measured request time limit

# Connection check of a silent cloud stream (router.ping): probe after this much silence, and if the provider answers
# a new request at once while this stream (which would arrive live) stays silent, continue where it stopped after
# PROBE_CUT s (at least 4 x the stream's own longest pause) - not after the 300 s stream timeout.
PROBE_AFTER = int(__import__("os").environ.get("AIIQ_PROBE_AFTER") or 30)  # silence once the answer started (s)
PROBE_FIRST = 45  # before the first token (the provider may still be reading a long prompt)
PROBE_CUT = int(__import__("os").environ.get("AIIQ_PROBE_CUT") or 90)
PROBE_CUT_FIRST = 90

# The defaults above; Settings > Agent and security > model connection overrides them (an AIIQ_PROBE_* variable wins, for tests).
_WD = {"midcall_stall": ("MIDCALL_STALL", 30),
       "probe_after": ("PROBE_AFTER", 5), "probe_first": ("PROBE_FIRST", 10), "probe_cut": ("PROBE_CUT", 10)}


# A stream that sends only blank lines is alive to every silence check and still writes nothing: nemotron-3.5-super
# streamed ~5,000 newlines over 14 minutes after "reading all files at once" and the task never moved. It is treated as
# a stall: cut, and the same model continues. Whitespace-only runs this long never occur in real output.
AFTER_CALL_CHARS = 24000  # characters written after the last complete call of a turn before the calls are run
BLANK_CHARS = 1500  # whitespace characters in a row
BLANK_SECS = 60     # or this long with only whitespace (at least BLANK_MIN characters of it)
BLANK_MIN = 200


def _blank_check(blank: dict, text: str, model: str, run) -> None:
    if not text:
        return
    if text.strip():
        blank.update(n=0, since=0.0)
        return
    now = time.monotonic()
    blank["since"] = blank["since"] or now
    blank["n"] += len(text)
    secs = now - blank["since"]
    if blank["n"] >= BLANK_CHARS or (blank["n"] >= BLANK_MIN and secs >= BLANK_SECS):
        run.stalls += 1
        raise ProviderError("stalled", f"{model}: the stream sent only blank lines ({blank['n']} characters in "
                                       f"{int(secs)} s); cut and continued")


def wd(key: str) -> float:
    """A silence watchdog in seconds: the setting (agent.<key>), else the module default."""
    name, floor = _WD[key]
    default = float(globals()[name])
    env = {"probe_after": "AIIQ_PROBE_AFTER", "probe_cut": "AIIQ_PROBE_CUT"}.get(key)
    if env and __import__("os").environ.get(env):
        return default
    try:
        from ..config import load_settings
        v = (load_settings().get("agent") or {}).get(key)
        return max(float(floor), float(v)) if v not in (None, "", 0) else default
    except Exception:  # noqa: BLE001 - a broken setting never stops a stream
        return default


def _mid_sentence(text: str) -> bool:
    """The reasoning stopped in the middle of a sentence (no closing punctuation): it did not finish, it stalled."""
    tail = text.rstrip()[-1:] if text.strip() else "."
    return tail not in ".!?:;)]}\"'`*>" and not text.rstrip().endswith("```")


PATH_IN_ARGS = re.compile(r'"(?:path|file|filename|output)"\s*:\s*"([^"]{1,200})"|\b(?:path|file)="([^"]{1,200})"')


def _doc_preview(run: "Run") -> str:
    """The last lines of a document whose text streams in: a six-page guide took a minute to write and the user saw only a size (finding 1284)."""
    from .continuity import _partial_call
    try:
        got = _partial_call(run)
    except Exception:  # noqa: BLE001 - only a view
        return ""
    if not got or got[0] != "make_doc":
        return ""
    text = str(got[1].get("content") or "")
    if '\\n' in text[-1600:] and "\n" not in text[-1600:]:  # still JSON-escaped in the streamed arguments
        text = text.replace("\\n", "\n").replace('\\"', '"')
    tail = text[-1200:]
    return tail[tail.find("\n") + 1:] if "\n" in tail and len(text) > 1200 else tail


def _partial_target(run: "Run") -> str:
    """The file a tool call being written is about (from its streamed arguments or tag), for the live step."""
    src = run.partial_tag or ("".join(run.partial_args[max(run.partial_args)]["args"]) if run.partial_args else "")
    # Usually at the start; a model may also write the content first and the path last (then it shows once it came).
    m = PATH_IN_ARGS.search(src[:2000]) or PATH_IN_ARGS.search(src[-600:])
    return (m.group(1) or m.group(2)) if m else ""


def _call_open(run: "Run") -> bool:
    """A streamed tool call is still being written (its arguments are not complete JSON yet). A call that already
    arrived whole in this turn (a short todo before a big write_file) does not count: the silence after it is the
    next call being written silently, and the stall guard must still work."""
    if not run.partial_args:
        return False
    last = run.partial_args[max(run.partial_args)]
    try:
        json.loads("".join(last["args"]) or "x")
        return False
    except ValueError:
        return True
