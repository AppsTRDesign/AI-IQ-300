"""Workflows: the definition (the editor's own problems plus steps no edge reaches) and every run (a run called
"ok" while a step failed is not ok)."""
from __future__ import annotations

from .core import Finding, Result


def verify_definition(wf: dict) -> Result:
    findings = []
    try:
        from ..workflows.nodes import check
        problems = check(wf)
    except Exception as e:  # noqa: BLE001 - a definition the checker cannot read is itself a problem
        problems = [f"the definition cannot be read: {e}"]
    for p in problems:
        findings.append(Finding("WORKFLOW_INVALID", "error", "a valid step", p[:160], p[:200]))
    nodes = wf.get("nodes") or []
    reached = {e.get("to") for e in wf.get("edges") or []}
    for n in nodes:
        if n.get("type") != "trigger" and n.get("id") not in reached:
            findings.append(Finding("WORKFLOW_NODE_UNREACHABLE", "warning", "an edge into the step", "none",
                                    f"step '{n.get('label') or n.get('id')}' has no edge into it: it never runs"))
    return Result.of("workflow", findings, checked=["definition"], target=str(wf.get("name") or wf.get("id") or ""))


def verify_run(wf: dict, run: dict) -> Result:
    by_id = {n.get("id"): n for n in wf.get("nodes") or []}
    findings = []
    for nid, st in (run.get("nodes") or {}).items():
        if st.get("status") == "error" and not st.get("tolerated"):  # a step set to "go on when it fails" is a warning
            name = (by_id.get(nid) or {}).get("label") or nid
            findings.append(Finding("WORKFLOW_STEP_FAILED", "error", "the step done", "error",
                                    f"step '{name}' failed: {str(st.get('error') or '')[:160]}"))
    if run.get("status") == "error" and not findings:
        findings.append(Finding("WORKFLOW_RUN_FAILED", "error", "a finished run", "error",
                                f"the run failed: {str(run.get('error') or '')[:160]}"))
    if run.get("status") == "stopped":
        findings.append(Finding("WORKFLOW_RUN_STOPPED", "unverified", "a finished run", "stopped",
                                "the run was stopped before it finished", False))
    return Result.of("workflow", findings, checked=["every step's status"],
                     target=str(wf.get("name") or wf.get("id") or ""))
