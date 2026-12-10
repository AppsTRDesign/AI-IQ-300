# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](README.tr.md)

The same 12 coding tasks in six levels, easy to hard; both agents on each task at the same time; the same models one
after another. How often does each agent really finish the job, and at what cost?

- **Rules:** [METHODOLOGY.md](METHODOLOGY.md) (fixed before any result was seen)
- **Results:** one folder per run, listed in [runs/INDEX.md](runs/INDEX.md); each has `report/report.html` and
  `report/REPORT.md`
- **Findings:** `FINDINGS.md` (errors and findings of the runs; English only)

## Run it

```
cd eval\agents-benchmark
$env:AGB_KEY_1 = "<first API key>"; $env:AGB_KEY_2 = "<second API key>"
..\..\.venv\Scripts\python.exe selftest.py
..\..\.venv\Scripts\python.exe preflight.py
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --dry-run
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --label after-fixes
..\..\.venv\Scripts\python.exe build_report.py
```

- `selftest.py` checks every validator against its reference solution.
- `preflight.py` checks both keys, both models, the proxy and both agents without running a task.
- `--dry-run` prints the schedule: start order and key of each agent per task.
- The runner uses `agbpy.exe`, a copy of the `.venv` Python under another name, so an agent that stops every process
  named `python` cannot stop the benchmark.
- Defaults: models `nvidia/nemotron-3-ultra-550b-a55b`, then `nvidia/nemotron-3.5-super-vl-120b-a12b`; English prompts;
  the 12 tasks of `SUITE`. Change them with `--models`, `--langs`, `--tasks`.
- It needs Cline CLI (`npm install -g cline`) and AI IQ 300's provider settings in `data/settings.json`. Keys come only
  from the environment; nothing writes a key to a file.
- Every run gets its own folder `runs/<date>_<time>[_label]/` with `results/`, `report/` and `run.json` (agents
  and versions, models, tasks, dates; never a key). A new run never writes into an earlier one, so each run's
  numbers can be published on their own. `build_report.py` reports the newest run (`--run <id>` for another)
  and rewrites `runs/INDEX.md` / `INDEX.tr.md`.
- An interrupted run continues where it stopped: `benchmark_runner.py --run <id>`; finished result files are
  skipped.
- More agents: `--agents aiiq,cline,...` takes any agent in `AGENT_TYPES` (benchmark_runner.py). A new agent
  (opencode, ...) is one class with Cline's interface (`name`, `version`, `proxy_id`, `run`, `stop`) and one
  line there; its results go to `results/<its name>/` and the report adds it with the next palette colour.

## Layout

| Path | Content |
|---|---|
| `tasks/level-1` … `tasks/level-6` | Seed folders |
| `validators/`, `fixtures/` | The checks, hidden tests, reference solutions, data generators |
| `runs/INDEX.md` | All runs: date, agents, models, mean scores, link to each report |
| `runs/<id>/results/` | One JSON per agent run, workspace zips for re-scoring |
| `runs/<id>/report/` | HTML and Markdown report (EN and TR), charts as JPG, `summary.json` |
| `runs/<id>/run.json` | What was run: agents and versions, models, tasks, languages, start and end |
