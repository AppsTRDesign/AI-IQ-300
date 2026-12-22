"""Bounded provider handoff. Never copy raw commands, tool payloads or file bodies."""
import asyncio
import hashlib
import re
from pathlib import Path

from .. import approvals
from ..config import redact
from ..llm import router
from ..tools.task_proof import refresh, stamp


async def permit(ctx, destination, role: str = ""):
    """Consent is per task and destination, including automatic retries and role changes."""
    if router.is_local(destination):
        ctx.local_origin = True
        ctx.local_model = destination  # where the task goes back to when the user declines (see orchestrator)
        return True
    if not getattr(ctx, "local_origin", False):
        return True
    decisions = ctx.__dict__.setdefault("handoff_decisions", {})
    async with ctx.__dict__.setdefault("handoff_lock", asyncio.Lock()):
        if destination not in decisions:
            op = {"tool": "handoff", "model": destination, "action": "local_to_cloud", **({"role": role} if role else {})}
            from .checks import ui_text
            reason = ui_text(ctx.lang, "ai_handoff_ask", "Share local task history, file content and tool results with "
                             "{model}?", model=destination)
            decisions[destination] = await approvals.request(ctx.run_id, op, "local_to_cloud", [reason])
        return decisions[destination]


def short(value, limit):
    return redact(" ".join(str(value or "").split()))[:limit]


def attempts(steps, previous=()):
    rows = {a["id"]: dict(a) for a in previous}
    for step in steps:
        d = step.get("data") or {}
        tool = d.get("tool")
        if not tool or step.get("status") not in ("done", "error"):
            continue
        target = d.get("path") or d.get("command") or step.get("title", "")
        key = hashlib.sha256(str((tool, d.get("cwd"), target)).encode()).hexdigest()[:16]
        if step["status"] == "error":
            error = d.get("output") or step.get("detail") or ""
            category = re.search(r"\[Failure category: ([\w ]+)\]", error)
            label = category[1] if category else short(next((s for s in error.splitlines()
                                                            if s.strip() and not s.startswith("exit_code=")), ""), 100)
            rows.pop(key, None)
            rows[key] = {"id": key, "tool": tool, "error": label, "resolved": False}
        elif key in rows:
            rows[key]["resolved"] = True
    return list(rows.values())[-6:]


def snapshot(ctx, files):
    root = Path(ctx.root).resolve()
    versions = {}
    for name in files[-12:]:
        try:
            path = (root / name).resolve()
        except (ValueError, OSError, RuntimeError):
            continue
        if path.is_relative_to(root):
            versions[str(name)] = stamp(path)
    return versions


def brief(ctx, state):
    proofs = state.get("proofs") or {}
    refresh(proofs)
    todo = state.get("todos") or []
    current = next((t for t in todo if t.get("status") == "in_progress"), None)
    current = current or next((t for t in todo if t.get("status") != "completed"), {})
    goal = state.get("request") or ctx.goal
    constraints = [line for line in goal.splitlines() if re.search(
        r"(?i)\b(?:must|only|never|without|do not|keep|sadece|yalnızca|zorunlu|koru|dokunma|yasak)\b|"
        r"\b\w+(?:ma|me)y[ıi]n\b", line)]
    files = state.get("files") or []
    versions = state.get("file_versions") or {}
    now = snapshot(ctx, files)
    changed = [n for n in versions if n not in now or now[n] != versions[n]]
    stale = [r["stage"] for r in proofs.values() if r["state"] == "STALE"]
    checks = [f"{Path(r['module']).name}/{r['stage']}={r['state']}" for r in proofs.values()]
    failures = [f"{a['tool']} {a['error']} ({'resolved' if a['resolved'] else 'failed'})"
                for a in state.get("attempts", [])]
    next_step = current.get("content") or "verify remaining requirements and report"
    if changed or stale:
        next_step = "Recheck changed evidence first: " + ", ".join(stale + changed)[:140] + ". " + next_step
    return "\n".join([
        "[Task handoff. Keep verified work. Never repeat resolved failures. Retry a failed approach only after a fix.",
        "Goal: " + short(goal, 480),
        "Constraints: " + short(" | ".join(constraints) or "preserve original user requirements", 320),
        "Workspace: " + short(ctx.root, 240) + " / cwd: " + short(ctx.shell_cwd or ".", 160),
        "Changed files: " + short(", ".join(map(str, files[-12:])), 420),
        "Checks: " + short(", ".join(checks[-12:]) or "no verified checks", 380),
        "Attempts: " + short(" | ".join(failures), 540),
        "Next: " + short(next_step, 320) + "]",
    ])
