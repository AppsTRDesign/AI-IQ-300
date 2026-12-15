# Agent benchmark: AI IQ 300, Cline, OpenCode, Roo Code and Continue

[Türkçe](README.tr.md)

Coding agents on the same tasks with the same model, through the same measuring proxy. The first attempt is the
result: nothing is retried or corrected. How often does each agent really finish the job, and at what cost?
Rounds 1 and 2 (2026-12-09 / 10) compared AI IQ 300 with Cline on 12 tasks in six levels. Since 2026-12-11 five agents
run one after another on each task; round 3 (`r3`, 2026-12-12) has 20 tasks no fix was tuned on.

- **Rules:** [METHODOLOGY.md](METHODOLOGY.md) (fixed before any result was seen)
- **Results:** one folder per run, listed in [runs/INDEX.md](runs/INDEX.md); each has `report/report.html` and
  `report/REPORT.md`
- **Findings:** what each round found and how it was fixed, in English and Turkish:
  [FINDINGS.md](FINDINGS.md) (rounds 1-2, items 1-35), [FINDINGS2.md](FINDINGS2.md) (round 2 with five agents),
  [FINDINGS3.md](FINDINGS3.md) (round 3 and the final checks), [FINDINGS4.md](FINDINGS4.md) (research evidence,
  prompt cache, background jobs; the `f4` suite), [FINDINGS5.md](FINDINGS5.md) (coding agents as the main model:
  context, memory, token accounting, the native CLI comparison, setup wizard and module manager). The `f4` runs of 2026-12-12 / 13 show AI IQ 300 1.3.1: they ran on
  the development code that became v1.3.2, before the version number was raised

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

## A local model, five agents

```
..\..\.venv\Scripts\python.exe setup_agents.py
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --models ollama:cyber-coder-uncensored:latest --ollama-ctx 32768 --agents aiiq,cline --suite simple --timeout-scale 2 --label simple-cyber
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --models ollama:cyber-coder-uncensored:latest --ollama-ctx 32768 --agents aiiq,cline,opencode,roo,continue --suite full --timeout-scale 2 --label full-5-agents
```

- `setup_agents.py` checks Cline, OpenCode, Roo Code and Continue; installs the missing ones.
- On a local model no key is needed and the agents run one after another; `--ollama-ctx` gives all of them the same
  context window. Details: [METHODOLOGY.md](METHODOLOGY.md).
- `--suite`: `default`, `simple`, `web`, `full`, `hidden`, `r3`, `cli` (six level tasks + four terminal-agent tasks: c1_git_regression, c2_sql_report, c3_fix_ci, c4_pdf_report).
- `--agents native,aiiq` with a `codex-cli:`, `claude-code:` or `antigravity-cli:` model compares the subscription agent alone with the same agent inside AI IQ 300; `--effort low|medium|high` sets the reasoning effort for both sides.
- Runs stay on this computer (`runs/` is not committed): they are for finding and fixing problems, not for publishing.
- `r3` (round 3, 2026-12-12): 20 tasks no fix was tuned on. 12 new ones (`tasks/round3/`, checks in
  `validators/round3.py`): unit converter, INI to typed JSON, rate limiter, splitting a script into a package, a race
  condition, flaky tests, a static site generator, upgrading legacy code to Python 3.12, a cron parser, end-of-life
  dates from the web, a PDF report from web research, and Word + Excel documents from data. Plus the 8 hidden H7 tasks
  (`tasks/hidden/`: Node.js, TypeScript, PHP, Java, CSV to SQLite, a Markdown report, a bug in an unknown project, a
  long booking package). Every task's reference solution scores full marks in `selftest.py`.

## Layout

| Path | Content |
|---|---|
| `tasks/level-1` … `tasks/level-6` | Seed folders |
| `validators/`, `fixtures/` | The checks, hidden tests, reference solutions, data generators |
| `runs/INDEX.md` | All runs: date, agents, models, mean scores, link to each report |
| `runs/<id>/results/` | One JSON per agent run, workspace zips for re-scoring |
| `runs/<id>/report/` | HTML and Markdown report (EN and TR), charts as JPG, `summary.json` |
| `runs/<id>/run.json` | What was run: agents and versions, models, tasks, languages, start and end |
