"""Agent traces: one JSON-lines file per task, what happened in order, for evaluation and debugging.

chat/<id>/.session/traces/<run_id>.jsonl
  line 1   {"type": "run", run, model, status, request, started, ended, timing, files, commands, error}
  then     {"type": "turn", i, wait_ms, total_ms, in_tokens, out_tokens, tps} one per model request
           {"type": "step", t, ms, kind, tool, title, status, path, error}    one per step, in time order
           {"type": "todo", t, args, body, ok, out}                           one per todo call (the live list)
           {"type": "step", t, kind: "app_note", turn, title}                  one per app note the model read

Written by the app from the task's own records (steps, per-turn timing), never by the model. Long values are cut,
secrets in commands are already redacted in the steps. Writing a trace never fails a task. The last KEEP traces of
a chat are kept.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .. import sessions
from ..config import mask

DIR = "traces"
KEEP = 30
_ARG_CHARS = 300


def _dir(session_id: str, create: bool = False) -> Path:
    return sessions.path(session_id, create=create) / DIR


def _short(v):
    if isinstance(v, str):
        v = mask(v)
        return v if len(v) <= _ARG_CHARS else v[:_ARG_CHARS] + f"…(+{len(v) - _ARG_CHARS})"
    if isinstance(v, (int, float, bool)) or v is None:
        return v
    return _short(json.dumps(v, ensure_ascii=False, default=str))


def _first_error(step: dict) -> str:
    if step.get("status") != "error":
        return ""
    d = step.get("data") or {}
    text = str(d.get("output") or step.get("detail") or "")
    if d.get("tool") in ("write_file", "edit_file"):
        # The whole refusal: its later lines say what was received and which marker was missing.
        return " ⏎ ".join(ln.strip() for ln in text.splitlines() if ln.strip())[:500]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) > 1 and re.fullmatch(r"#{1,6}\s*\w+", lines[0]):
        lines = lines[1:]  # MCP answers start with a "### Error" / "### Result" heading: the message is below it
    line = lines[0] if lines else ""
    if d.get("tool") in ("run", "start") and len(lines) > 1:
        # A failed command's first line is only "exit_code=1 state=failed"; the error itself (a traceback's last
        # lines, a compiler message) is at the end. Without it a trace could not say why a command failed.
        if len(lines) <= 7:  # short output: all of it, each line once
            return " ⏎ ".join(lines)[:700]
        return (line[:120] + " ⏎ … ⏎ " + " ⏎ ".join(lines[-6:]))[:700]
    return line[:300]


def events(steps: list[dict], perf: dict | None) -> list[dict]:
    out: list[dict] = []
    for i, t in enumerate((perf or {}).get("turns") or []):
        out.append({"type": "turn", "i": i + 1, **{k: (round(t[k]) if isinstance(t.get(k), float) else t.get(k))
                                                   for k in ("wait_ms", "total_ms", "in_tokens", "out_tokens", "tps", "provider_gen_ms", "prefill_ms", "load_ms", "sig",
                                                             "cached_tokens", "fresh_tokens", "cache", "think_off",
                                                             "routed", "tool_offer")
                                                   if k in t}})
    for s in sorted(steps or [], key=lambda s: s.get("t0") or s.get("ts") or 0):
        d = s.get("data") or {}
        ev = {"type": "step", "t": round(s.get("t0") or s.get("ts") or 0, 3), "ms": s.get("ms"), "kind": s.get("kind"),
              "title": _short(str(s.get("title") or "")), "status": s.get("status")}
        if d.get("tool"):
            ev["tool"] = d["tool"]
            args = d.get("args") or {}
            if isinstance(args, dict) and args:
                ev["args"] = {k: _short(v) for k, v in list(args.items())[:8]}
            if d.get("command"):
                ev["command"] = _short(d["command"])
            if d["tool"] in ("run", "start") and (o := mask(str(d.get("output") or "").strip())):
                # F13 (benchmark 2026-12-10): what a command printed, head and tail - a false "all tests pass" could
                # only be explained from workspace zips before
                ev["out_head"] = o[:_ARG_CHARS]
                if len(o) > _ARG_CHARS:
                    ev["out_tail"] = o[-_ARG_CHARS:]
            if d.get("engine"):
                ev["engine"] = d["engine"]  # browser steps: Playwright MCP or the built-in engine
            if isinstance(d.get("timing"), dict) and d["timing"]:
                ev["timing"] = d["timing"]  # make_doc: approval wait / render / read-back check
        if s.get("kind") in ("retry", "fallback", "debug", "budget") and s.get("detail"):
            ev["detail"] = _short(str(s["detail"]))
        if err := mask(_first_error(s)):
            ev["error"] = err
            if d.get("received"):
                ev["received"] = {k: mask(v) if isinstance(v, str) else v for k, v in d["received"].items()} \
                    if isinstance(d["received"], dict) else d["received"]
        out.append(ev)
    return out


def _split_files(files: list[str] | None, steps: list[dict]) -> dict:
    """{"files": written and still there, "deleted": removed later in the task}, by the task's own last operation on
    each path: a deleted stray copy counted as a written file in reports and benchmark counts (2026-12-09)."""
    last: dict[str, str] = {}
    for s in steps or []:
        d = s.get("data") or {}
        if s.get("status") == "done" and d.get("path") and d.get("tool") in (
                "write_file", "edit_file", "make_doc", "delete_file"):
            last[str(d["path"]).replace("\\", "/")] = d["tool"]
    names = list(dict.fromkeys(str(f).replace("\\", "/") for f in files or []))
    gone = [f for f in names if last.get(f) == "delete_file"]
    return {"files": [f for f in names if f not in gone][:200], **({"deleted": gone[:50]} if gone else {})}


def record(session_id: str, run_id: str, *, model: str, status: str, request: str, started: float,
           timing: dict, steps: list[dict], perf: dict | None, files: list[str] | None = None,
           commands: list | None = None, error: str = "", end: dict | None = None,
           todo_log: list | None = None, note_log: list | None = None) -> Path | None:
    """Writes the task's trace; returns its path (None when it could not be written)."""
    try:
        folder = _dir(session_id, create=True)
        folder.mkdir(parents=True, exist_ok=True)
        head = {"type": "run", "run": run_id, "model": model, "status": status, "request": _short(request or ""),
                "started": round(started, 3), "ended": round(time.time(), 3), "timing": timing or {},
                # files still on disk, and the ones deleted in the task apart (counted as written before)
                **_split_files(files, steps), "commands": len(commands or []),
                **({"error": error[:500]} if error else {}),
                **({"end": {k: (v[-1500:] if k == "stream_tail" else _short(v)) if isinstance(v, str) else v
                            for k, v in end.items()}} if end else {})}
        notes = [{"type": "step", "t": x.get("t"), "kind": "app_note", "turn": x.get("turn"), "status": "done",
                  "title": _short(str(x.get("text") or ""))} for x in (note_log or [])]
        evs = events(steps, perf)
        turns = [x for x in evs if x["type"] == "turn"]
        steps_all = sorted([x for x in evs if x["type"] != "turn"] + notes, key=lambda x: x.get("t") or 0)
        lines = [head, *turns, *steps_all, *({"type": "todo", **x} for x in (todo_log or []))]
        path = folder / f"{run_id}.jsonl"
        tmp = path.with_suffix(".tmp")
        tmp.write_text("\n".join(json.dumps(x, ensure_ascii=False, default=str) for x in lines) + "\n", encoding="utf-8")
        tmp.replace(path)
        old = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[:-KEEP]
        for p in old:
            p.unlink(missing_ok=True)
        return path
    except Exception:  # noqa: BLE001 - a trace never breaks a task
        return None


def load(session_id: str, run_id: str) -> list[dict]:
    path = _dir(session_id) / f"{run_id}.jsonl"
    if not path.is_file():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def time_split(lines: list[dict]) -> dict:
    """Where a task's time went, in seconds, so a slow task shows whether the provider or the work was slow:
    wait_s       until each request's first token: provider queue + reading the prompt (grows with in_tokens)
    gen_s        streaming the answers after the first token (output speed)
    tools_s      running tools;  retry_s  waiting after provider errors;  app_s  the rest (the app's own work)
    max_wait_s   the slowest single wait;  wait_per_1k  wait seconds per 1,000 prompt tokens (median of turns
                 with a known prompt size); a high value with small prompts points at the provider (queue/latency)."""
    head = next((x for x in lines if x.get("type") == "run"), {})
    timing = head.get("timing") or {}
    turns = [x for x in lines if x.get("type") == "turn"]
    s = lambda ms: round((ms or 0) / 1000, 1)  # noqa: E731
    wait = sum(t.get("wait_ms") or 0 for t in turns) if turns else timing.get("model_wait_ms")
    model = sum(t.get("total_ms") or 0 for t in turns) if turns else timing.get("model_ms")
    per_k = sorted((t["wait_ms"] / 1000) / (t["in_tokens"] / 1000) for t in turns
                   if (t.get("in_tokens") or 0) >= 500 and t.get("wait_ms"))
    # Tools of one turn run in parallel: their wall time, not the sum of their durations (four research calls of
    # 20 s each showed 66 s of tools in a 59 s task).
    spans = sorted((x["t"], x["t"] + x["ms"] / 1000) for x in lines
                   if x.get("type") == "step" and x.get("tool") and x.get("t") and x.get("ms"))
    tools_ms, end = timing.get("tools_ms"), None
    if spans:
        wall = 0.0
        for a, b in spans:
            if end is None or a > end:
                wall += b - a
                end = b
            elif b > end:
                wall += b - end
                end = b
        tools_ms = wall * 1000
    return {"wait_s": s(wait), "gen_s": s(max(0, (model or 0) - (wait or 0))), "tools_s": s(tools_ms),
            "retry_s": s(timing.get("retry_ms")), "app_s": s(timing.get("overhead_ms")),
            "max_wait_s": s(max((t.get("wait_ms") or 0 for t in turns), default=timing.get("slowest_wait_ms") or 0)),
            "wait_per_1k": round(per_k[len(per_k) // 2], 2) if per_k else None}


def summary(lines: list[dict]) -> dict:
    """Counts from a trace: turns, tool calls (failed), tokens out, retries, model switches, error kinds."""
    head = next((x for x in lines if x.get("type") == "run"), {})
    steps = [x for x in lines if x.get("type") == "step"]
    tools = [x for x in steps if x.get("tool")]
    errs: dict[str, int] = {}
    for x in tools:
        if x.get("status") == "error":
            errs[x["tool"]] = errs.get(x["tool"], 0) + 1
    timing = head.get("timing") or {}
    return {**time_split(lines),"status": head.get("status"), "model": head.get("model"), "seconds": round((timing.get("total_ms") or 0) / 1000, 1),
            "turns": timing.get("turns") or sum(x.get("type") == "turn" for x in lines),
            "out_tokens": timing.get("out_tokens") or 0, "tool_calls": len(tools),
            "tool_errors": sum(errs.values()), "errors_by_tool": errs,
            "retries": sum(x.get("kind") == "retry" for x in steps),
            "fallbacks": sum(x.get("kind") == "fallback" for x in steps),
            "debug_rounds": sum(x.get("kind") == "debug" for x in steps)}
