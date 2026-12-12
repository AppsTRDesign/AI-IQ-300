r"""Score finished runs again after a scorer fix, from the workspaces they left - the agents are never run again.

    python rescore.py --run 2026-12-11_0135_full5-evren --tasks w_counter_page

For each result of the given tasks: the zipped workspace (results/_workspaces/...) is unpacked to a temp folder and
the task's current validator runs on it; the checks are replaced and the result records what changed and why
("rescored": date, reason, the old pass count). It also brings older results up to the current adapters' step
records (X3): OpenCode shell steps get their exit code from the raw events, Roo Code command steps are marked
"status unknown" (its CLI gives no exit code). Nothing else in a result changes.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(BENCH / "validators"))

import runs  # noqa: E402
from benchmark_runner import write_json  # noqa: E402
from bench_tasks import BY_ID  # noqa: E402
from more_agents import opencode_exit  # noqa: E402


def migrate_steps(res: dict) -> int:
    """X3 on an older result: OpenCode exit codes from its raw events, Roo Code commands marked unknown."""
    changed = 0
    steps = res.get("steps") or []
    if res.get("agent") == "opencode":
        raw = []
        for line in res.get("raw_tool_events") or []:
            try:
                d = json.loads(line)
            except ValueError:
                raw.append(None)  # cut at 1200 characters when stored: its exit code cannot be read
                continue
            raw.append(d.get("part") or {})
        shells = [s for s in steps if s.get("tool") in ("bash", "shell")]
        parts = [p for p in raw if p is None or p.get("tool") in ("bash", "shell")]
        for i, s in enumerate(shells):
            if "exit_code" in s or s.get("status_unknown"):
                continue
            code = opencode_exit((parts[i] or {}).get("state") or {}) if i < len(parts) and parts[i] else None
            if code is None:
                s["status_unknown"] = True
            else:
                s["exit_code"] = code
                s["ok"] = bool(s.get("ok")) and code == 0
            changed += 1
    elif res.get("agent") == "roo":
        for s in steps:
            if s.get("tool") == "execute_command" and not s.get("status_unknown") and "exit_code" not in s:
                s["status_unknown"] = True
                changed += 1
    return changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--tasks", default="", help="comma list of task ids to validate again (empty: none)")
    ap.add_argument("--reason", default="scorer fix")
    a = ap.parse_args()
    run = runs.run_dir(a.run)
    results = run / "results"
    tasks = {t.strip() for t in a.tasks.split(",") if t.strip()}
    n_val = n_mig = 0
    for p in sorted(results.glob("*/*/*/*__r*.json")):
        if p.parts[-4] == "_workspaces":
            continue
        res = json.loads(p.read_text(encoding="utf-8"))
        dirty = migrate_steps(res) > 0
        n_mig += dirty
        if res["task"] in tasks:
            z = results / "_workspaces" / p.relative_to(results).with_suffix(".zip")
            tmp = Path(tempfile.mkdtemp(prefix="agb-rescore-"))
            try:
                ws = tmp / "ws"
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(ws)
                checks = BY_ID[res["task"]].validate(ws, res)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            old = sum(c["ok"] for c in res["checks"]), len(res["checks"])
            res["checks"] = [{"cat": c, "name": n, "ok": bool(ok), "info": str(i)[:300]} for c, n, ok, i in checks]
            new = sum(c["ok"] for c in res["checks"]), len(res["checks"])
            res.setdefault("rescored", []).append({"date": time.strftime("%Y-%m-%d %H:%M"), "reason": a.reason,
                                                   "before": f"{old[0]}/{old[1]}", "after": f"{new[0]}/{new[1]}"})
            print(f"{res['agent']:10s} {res['model'][-28:]:28s} {res['task']}: {old[0]}/{old[1]} -> {new[0]}/{new[1]}")
            dirty, n_val = True, n_val + 1
        if dirty:
            write_json(p, res)
    print(f"validated again: {n_val}, step records brought up to date: {n_mig}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
