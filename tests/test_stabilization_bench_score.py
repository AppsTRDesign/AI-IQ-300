"""Stabilization round 2026-12-06, section 12 (BENCH-01 / BENCH-02): the benchmark score is the formula METHODOLOGY.md
declares (40/20/15/10/10/5); the token/time reference is the best functionally passing run of the same task, model
and language (never a median, never another language or model); unknown tool telemetry is "not measured", never 0;
the Comparable Score uses the same rule for both agents."""
import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1] / "eval" / "agent-benchmark"
if not (BENCH / "score.py").is_file():  # the benchmark kit is local only until its results are published
    pytest.skip("eval/agent-benchmark is not in this checkout", allow_module_level=True)
sys.path.insert(0, str(BENCH))
import score  # noqa: E402


def run(agent="aiiq", task="t1", model="m", lang="en", tokens=1000, secs=100.0, ok=(True, True, True), unknown=False,
        status="ok", steps=None):
    checks = [{"name": "f", "cat": "F", "ok": ok[0]}, {"name": "r", "cat": "R", "ok": ok[1]}, {"name": "q", "cat": "Q", "ok": ok[2]}]
    return {"agent": agent, "task": task, "model": model, "lang": lang, "rep": 1, "status": status, "checks": checks,
            "steps": steps if steps is not None else [{"ok": True}, {"ok": False}], "tool_status_unknown": unknown,
            "net": {"requests": 1, "errors": 0}, "_tokens": tokens, "_secs": secs}


def scored(rows, monkeypatch):
    monkeypatch.setattr(score, "tokens", lambda r: r["_tokens"])
    monkeypatch.setattr(score, "agent_time", lambda r: r["_secs"])
    return score.score_all(rows, {})


def test_the_declared_weights(monkeypatch):
    (r,) = scored([run()], monkeypatch)
    # F=R=Q=1, A_full = 0.5 + 0.2 + 0.3*(1-0.5) = 0.85, A = 0.7/0.7 = 1, Tok = Tm = 1 (it is its own reference)
    assert r["A"] == 1.0 and r["A_full"] == 0.85
    assert r["score"] == 100.0 and r["score_full"] == round(40 + 20 + 15 + 10 * 0.85 + 10 + 5, 2)


def test_the_reference_is_the_best_functionally_passing_run_of_the_same_task_model_language(monkeypatch):
    rows = [run(agent="aiiq", tokens=2000, secs=200), run(agent="cline", tokens=1000, secs=50),
            run(agent="cline", tokens=100, secs=10, ok=(False, True, True)),  # did not pass F: never the reference
            run(agent="aiiq", tokens=10, secs=1, lang="tr"),  # another language: never the reference
            run(agent="aiiq", tokens=10, secs=1, model="other")]  # another model: never the reference
    a = scored(rows, monkeypatch)[0]
    assert (a["ref_tokens"], a["ref_s"]) == (1000, 50)
    assert a["Tok"] == 0.5 and a["Tm"] == 0.25


def test_no_functionally_passing_run_means_no_reference(monkeypatch):
    rows = [run(ok=(False, True, True)), run(agent="cline", ok=(False, True, True))]
    for r in scored(rows, monkeypatch):
        assert r["ref_tokens"] == 0 and r["Tok"] == 0 and r["Tm"] == 0


def test_unknown_telemetry_is_not_measured_not_zero(monkeypatch):
    known, unknown = scored([run(agent="aiiq"), run(agent="cline", unknown=True)], monkeypatch)
    assert unknown["A_full"] is None and unknown["score_full"] is None and unknown["tool_error_rate"] is None
    assert unknown["A"] == known["A"] == 1.0  # the comparable part is the same rule for both


def test_unfinished_and_killed_runs(monkeypatch):
    half, killed = scored([run(status="timeout"), run(agent="cline", steps=[{"ok": True, "args": "taskkill /IM node.exe"}])],
                          monkeypatch)
    assert half["score"] < 50 and killed["score"] == 0.0


def test_methodology_and_code_say_the_same():
    text = (BENCH / "METHODOLOGY.md").read_text(encoding="utf-8")
    assert "score = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm)" in text
    assert "40 * r[\"F\"] + 20 * r[\"R\"]" in Path(score.__file__).read_text(encoding="utf-8")
    assert "F = 1" in text and "Comparable Score" in text and "Full Telemetry Score" in text
