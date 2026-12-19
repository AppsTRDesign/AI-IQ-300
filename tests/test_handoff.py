import asyncio

from app.agents import continuity, handoff
from app.agents.runstate import Run
from app.tools import task_proof
from app.tools.registry import ToolContext


def test_transfer_checks_and_resolved_error(tmp_path):
    ctx = ToolContext("task", tmp_path, "full", asyncio.Event(), goal="Build\nOnly XML")
    run = Run(id="task", session={"id": "s"})
    run.live_ctx = ctx
    run.todos = [{"content": "Install", "status": "in_progress"}]
    file = tmp_path / "app.apk"
    file.write_bytes(b"one")
    ctx.files_changed.append(file.name)
    task_proof.record(ctx, "output", tmp_path, [file], "PASSED")
    run.proofs = ctx.proofs
    run.steps = [{"status": status, "data": {"tool": "run", "command": "private command",
                                              "output": "plugin missing"}} for status in ("error", "done")]
    note = continuity._handover(run)
    assert all(v in note for v in ["Only XML", "app.apk", "PASSED", "resolved", "Next: Install", str(tmp_path)])
    assert "private command" not in note
    file.write_bytes(b"changed")
    assert "STALE" in continuity._handover(run)


def test_consent_is_destination_specific(tmp_path, monkeypatch):
    ctx = ToolContext("task", tmp_path, "full", asyncio.Event())
    monkeypatch.setattr(handoff.router, "is_local", lambda model: model == "local")
    seen = []

    async def ask(run_id, op, category, reasons):
        seen.append(op["model"])
        return op["model"] == "allowed"

    monkeypatch.setattr(handoff.approvals, "request", ask)

    async def check():
        assert await handoff.permit(ctx, "local")
        assert not await handoff.permit(ctx, "other")
        assert await handoff.permit(ctx, "allowed")
        assert await handoff.permit(ctx, "allowed")

    asyncio.run(check())
    assert seen == ["other", "allowed"]
