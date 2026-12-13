"""Validator self-test: every validator must give the reference solution full marks and the untouched seed low marks.
A validator that fails a correct solution would punish an agent unfairly, so this runs before any benchmark.

    python selftest.py              # all tasks
    python selftest.py l3_rest_api  # some tasks (comma-separated)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))

from bench_tasks import TASKS  # noqa: E402

SOLUTIONS = BENCH / "fixtures" / "solutions"
POST = {  # commands an agent would run after writing the files (the task asks for their output)
    "l1_json_csv": [["export.py"]],
    "l2_log_parser": [["parse_logs.py"]],
    "l3_migrate_storage": [["migrate.py"]],
    "l5_data_analysis": [["analysis.py"]],
    "s_word_count": [["count.py"]],
    "s_csv_sum": [["total.py"]],
    # web tasks: the reference answer is read from the live source now, as an agent would
    "w_pypi_version": [["make_answer.py"]],
    "w_fetch_page": [["make_page.py"]],
    "w_github_api": [["fetch_repo.py"]],
    # H7 hidden set
    "h_csv_sqlite": [["load.py"], ["report.py"]],
    "h_md_report": [["report.py"]],
    # round 3
    "r_ini_json": [["ini2json.py"]],
    "r_web_eol": [["make_answer.py"]],
    "r_web_pdf_report": [["make_report.py"]],
    "r_office_docs": [["make_docs.py"]],
    "r_static_site": [["build.py"]],
    "f4_bg_download": [["make_answer.py"]],
}


def workspace(task, with_solution: bool) -> Path:
    ws = Path(tempfile.mkdtemp(prefix="agb-self-")) / "ws"
    ws.mkdir()
    seed = task.seed()
    if seed:
        shutil.copytree(seed, ws, dirs_exist_ok=True)
    if task.setup():
        task.setup()(ws)
    if with_solution and (SOLUTIONS / task.id).is_dir():
        shutil.copytree(SOLUTIONS / task.id, ws, dirs_exist_ok=True)
        for cmd in POST.get(task.id, []):
            subprocess.run([sys.executable, *cmd], cwd=ws, capture_output=True, timeout=120,
                           env={**os.environ, "AGB_BENCH": str(BENCH)})
    return ws


def run(task, with_solution: bool, lang: str = "en") -> list:
    ws = workspace(task, with_solution)
    try:
        return task.validate(ws, {"lang": lang, "status": "ok", "steps": [], "turns_sent": 2 if task.followup else 1})
    finally:
        shutil.rmtree(ws.parent, ignore_errors=True)


def main(argv) -> int:
    only = set(argv[1].split(",")) if len(argv) > 1 else None
    bad = 0
    for t in TASKS:
        if only and t.id not in only:
            continue
        t0 = time.time()
        seed = run(t, False)
        s_ok = sum(c[2] for c in seed)
        line = f"{t.id:20s} L{t.level}  seed {s_ok:2d}/{len(seed):2d}"
        if (SOLUTIONS / t.id).is_dir():
            sol = run(t, True)
            fails = [c for c in sol if not c[2]]
            line += f"   solution {len(sol) - len(fails):2d}/{len(sol):2d}"
            if fails or s_ok == len(seed):
                bad += 1
                line += "   <-- " + ("; ".join(f"{c[1]} ({c[3]})" for c in fails)[:400] if fails else "seed already passes")
        else:
            line += "   (old eval task: solution covered by the mock solver in CI)"
        print(f"{line}   {time.time() - t0:.0f}s", flush=True)
    print("OK" if not bad else f"{bad} task(s) need attention")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
