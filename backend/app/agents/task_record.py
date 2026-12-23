"""Small, serializable receipts for interrupted tasks and local delivery summaries."""
import asyncio
import hashlib
import json
import re
import time
from pathlib import Path

from ..tools.registry import ToolResult


class TaskBudgetStop(Exception):
    pass


# Sorun 37 / 34 (2026-12-19): the token budget added up every turn's whole prompt, so a provider that serves most of
# it from its cache reached 5M in 15 minutes for a fraction of that cost. New input, cached reads and output are kept
# apart; a cached token counts as a tenth, which is about what providers charge for it.
CACHE_WEIGHT = 0.1
CLOSE_PROMPT = 16000  # a closing call works from the task record, not from the whole conversation
CLOSE_OUTPUT = 3000


def spend(run) -> dict:
    """What the task has used so far (with what an interrupted earlier part of it used): new input, cached input,
    output, and `used` - the number the budget is compared with."""
    prior = getattr(run, "prior_spend", None) or {}
    new, cached, out = (int(prior.get(k) or 0) for k in ("new", "cached", "out"))
    for t in run.perf.get("turns") or []:
        hit = min(int(t.get("cached_tokens") or 0), int(t.get("in_tokens") or 0))
        cached += hit
        new += int(t.get("in_tokens") or 0) - hit
        out += int(t.get("out_tokens") or 0)
    return {"new": new, "cached": cached, "out": out, "used": int(new + cached * CACHE_WEIGHT + out),
            "cap": int(getattr(run, "token_cap", 0) or 0),
            "prior": int(prior.get("used") or 0)}


def next_cost(run, prompt: int) -> int:
    """The budget cost of sending a prompt of this size next: the part the provider served from its cache last time
    is expected to come from the cache again."""
    turns = run.perf.get("turns") or []
    last = turns[-1] if turns and not getattr(run, "closing", False) else {}
    share = min(0.95, int(last.get("cached_tokens") or 0) / max(1, int(last.get("in_tokens") or 0)))
    return int(prompt * (1 - share + share * CACHE_WEIGHT))


def must_close(run) -> bool:
    """Sorun 38: the next call and a closing answer no longer both fit into the token budget. The task then closes
    with the model's own answer instead of being cut by limit_request with no answer at all."""
    cap = int(getattr(run, "token_cap", 0) or 0)
    if not cap:
        return False
    used = spend(run)["used"]
    if used >= cap:
        return True
    prompt = int(getattr(run, "prompt_real", 0) or run.prompt_est or 0)
    if not prompt:
        return False
    closing = min(min(prompt, CLOSE_PROMPT) + CLOSE_OUTPUT, cap // 4)
    return used + next_cost(run, prompt) + min(1024, cap // 20) + closing > cap


def budget_text(run, lang: str, limit: str, n=0) -> str:
    """Why a task stopped at a limit, with the numbers and where the limit is set."""
    from .checks import ui_text
    if limit == "tokens":
        s = spend(run)
        return ui_text(lang, "ai_budget_tokens", "Token budget: {used} of {cap} used (new input {new}, from cache "
                       "{cached} counted at 10%, output {out}). The limit is set in Settings > Agent and security > Task token "
                       "budget.", used=f"{s['used']:,}", cap=f"{s['cap']:,}", new=f"{s['new']:,}",
                       cached=f"{s['cached']:,}", out=f"{s['out']:,}")
    return ui_text(lang, f"ai_budget_{limit}", {
        "steps": "Step limit: {n} steps. The limit is set in Settings > Agent and security.",
        "calls": "Tool call limit: {n} calls. The limit is set in Settings > Agent and security > Task tool call budget.",
        "minutes": "Time limit: {n} minutes. The limit is set in Settings > Agent and security > Task time budget."}[limit], n=n)


def limit_request(run, messages, opts):
    cap = getattr(run, "token_cap", 0)
    if not cap:
        return opts
    from .. import tokens
    from .history import estimate_tokens
    spent = spend(run)["used"]
    tools = tokens.count(json.dumps(opts["tools"], ensure_ascii=False)) if opts.get("tools") else 0
    prompt = max(int(run.prompt_est or 0), estimate_tokens(messages) + tools,
                 int(getattr(run, "prompt_real", 0)))
    # Keep room for tokenizer differences and a verification / wrap-up turn.
    margin = max(64, prompt // 20)
    reserve = 0 if getattr(run, "tools_off", False) else min(2048, cap // 20)
    cost = next_cost(run, prompt)
    room = cap - spent - cost - margin - reserve
    if room < 128:
        raise TaskBudgetStop(f"{spent:,} + ~{cost:,} / {cap:,}")
    run.output_room = room
    if room >= 128000 and not opts.get("max_tokens"):
        return opts
    from ..llm import router
    profile = router.profile(run.model).get("max_tokens") if run.model else None
    return {**opts, "max_tokens": min(int(opts.get("max_tokens") or profile or room), room)}


def version(path):
    try:
        st = path.stat()
        if path.is_file():
            return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]
    except OSError:
        pass
    return None


def sending(name, args):
    action = " ".join(str(args.get(k, "")) for k in ("action", "method", "tool", "name", "url"))
    return bool(re.search(r"(?i)(?:^|[./_\s:-])(?:send(?:mail|message)?|publish|post)(?:$|[./_\s:?-])",
                          name + " " + action))


def receipt_key(name, args, body):
    if name not in {"write_file", "edit_file", "make_doc", "delete_file"} and not (
            name == "fetch_url" and args.get("save")) and not sending(name, args):
        return ""
    # No prompt, recipient, OAuth headers or payload in the receipt.
    return hashlib.sha256(json.dumps([name, args, body], sort_keys=True, default=str).encode()).hexdigest()


def replay(run, ctx, key):
    if not key or key not in getattr(run, "receipts", {}):
        return None
    receipt = run.receipts[key]
    if receipt.get("pending"):
        return ToolResult(False, "Delivery unconfirmed after interruption. Verify remotely before retrying.")
    if key not in getattr(run, "resumed_keys", ()):
        return None
    if path := receipt.get("path"):
        target = Path(ctx.root) / path
        if receipt.get("deleted"):
            if target.exists() or target.is_symlink():
                return None
        elif not receipt.get("version") or version(target) != receipt["version"]:
            return None
    return ToolResult(True, "Already completed before interruption. Not repeated. " + receipt.get("path", ""),
                      {"replayed": True, **receipt})


def save(run):
    if callback := getattr(run, "save_progress", None):
        callback()


async def invoke(run, ctx, name, args, body, fn):
    key = receipt_key(name, args, body)
    if prior := replay(run, ctx, key):
        return prior
    send = bool(key and sending(name, args))
    receipts = run.__dict__.setdefault("receipts", {})
    if send:
        receipts[key] = {"tool": name, "pending": True}
        save(run)
    count = len(ctx.files_changed)
    result = await fn(ctx, args, body)
    from ..tools.task_proof import observe
    observe(ctx, name, args, body, result, ctx.files_changed[count:])
    run.proofs = ctx.proofs
    if result.ok and key:
        item = {"tool": name, "at": time.time()}
        path = (result.data or {}).get("path") or args.get("save") or args.get("path")
        if not path and len(ctx.files_changed) > count:
            path = ctx.files_changed[-1]
        if path and not send:
            item.update(path=str(path), version=version(ctx.root / str(path)), deleted=name == "delete_file")
        if send or path:
            receipts[key] = item
    if key or name in ("run", "start", "todo", "mobile_env", "inspect_media", "read_document",
                       "browser_navigate", "browser_check") or len(ctx.files_changed) != count:
        run.progress_files = list(dict.fromkeys(str(x) for x in ctx.files_changed))[-80:]
        run.proofs = ctx.__dict__.get("proofs", {})
        save(run)
    return result


def delivery(run, ctx, lang):
    from .checks import ui_text
    files = list(dict.fromkeys([*getattr(run, "prior_files", []), *map(str, ctx.files_changed)]))
    failed = [s.get("title", "") for s in run.steps if s["status"] == "error" and s["kind"] != "budget"]
    todo = [str(t.get("text") or t.get("title") or t.get("content") or "?") for t in run.todos
            if t.get("state", t.get("status")) != "completed"]
    for row in getattr(ctx, "proofs", {}).values():
        if row["state"] == "PASSED":
            files.extend(row.get("outputs", []))
        elif row.get("required", True):
            todo.append(row["stage"])
    if not todo and run.end.get("closed_by") == "task_budget":
        todo.append(ui_text(lang, "ai_rec_final", "Final verification and delivery"))
    if not (files or failed or todo):  # nothing was done or left open (a request the provider refused): the error says it
        return ""
    labels = (ui_text(lang, "ai_rec_files", "Files"), ui_text(lang, "ai_rec_errors", "Errors"),
              ui_text(lang, "ai_rec_open", "Remaining"))
    lines = ["**" + ui_text(lang, "ai_rec_title", "Task record") + "**"]
    for label, entries in zip(labels, (files, failed, todo)):
        lines.append(f"- **{label}** · " + (", ".join(dict.fromkeys(str(x)[:180] for x in entries[-15:])) or "—"))
    return "\n".join(lines)


async def end_processes(run, ctx, status, lang) -> None:
    """The end of a task for what it started (the app's own loop and the coding agents): what belongs to the task stops."""
    from ..process_manager import manager
    from .checks import ui_text
    from .runstate import _step
    if status == "cancelled":
        # Stop: the model stops; its background jobs go on (no wake when they end - the user stopped the task;
        # the next task of the chat is told they run)
        for p in manager.procs.values():
            if p.owner == ctx.owner and p.state == "running" and p.background and p.job:
                p.notify = False
    # Sorun 55 (2026-12-19): what the task leaves behind is said, not left to the user ("close the code --wait
    # window"): background processes that end with it are listed as stopped, jobs and servers as left running.
    bg = [p for p in manager.procs.values() if p.owner == ctx.owner and p.state == "running" and p.background]
    await asyncio.shield(manager.stop_owner(ctx.owner, keep_session=status != "cancelled", keep_jobs=True))
    stopped = [p for p in bg if p.state != "running"]
    kept = [p for p in bg if p.state == "running"]
    if stopped or kept:
        name = lambda p: f"{p.id} ({(p.label or ' '.join(p.argv))[:70]})"  # noqa: E731
        _step(run, "note", "process", "done", ui_text(
            lang, "ai_note_bg_end", "Background processes at the end of the task - stopped: {stopped}; "
            "still running: {kept}.", stopped=", ".join(map(name, stopped)) or "—",
            kept=", ".join(f"{name(p)} · {p.kind or 'job'}" for p in kept) or "—"),
            {"role": "system", "source": "app"})


def end_activity(run, ctx, status, manager):
    from ..tools.task_scratch import cleanup
    from .runstate import _step
    owned = [p for p in manager.procs.values() if p.owner == ctx.owner]
    if not any(p.state in ("running", "queued") for p in owned):
        cleanup(ctx)
    if getattr(run, "cancel_requested", None):
        result = "cancelled" if status == "cancelled" else "already_finished"
        _step(run, "note", "cancel_result", "done", result,
              {"role": "system", "source": "cancel", "result": result, "run_id": run.id,
               "requested_at": run.cancel_requested, "finished_at": time.time(),
               "temp": getattr(ctx, "scratch", {}).get("path", ""),
               "processes": [{"id": p.id, "pid": p.pid, "state": p.state} for p in owned]})
