# Methodology

[Türkçe](METHODOLOGY.tr.md)

This benchmark compares two coding agents, **AI IQ 300** and **Cline CLI**, on the same 12 tasks with the same models.
The rules below were fixed before any result was seen. A rule that turns out to be wrong is fixed for both agents, and
every run is scored again from its saved workspace.

## How a run goes

- **Both agents at the same time.** For every task both agents start on their own copy of the same seed folder, one
  second apart. The start order alternates per task: `cline → ai-iq-300`, then `ai-iq-300 → cline`, and so on.
- **Models one after another.** All tasks run on the first model, then all tasks on the second. Two models never run
  at the same time.
- **Two API keys.** Each agent has its own key, so one agent's requests never slow the other's. Which agent gets which
  key changes every second task, so a slower key hits both agents. The keys live only in the environment and in the
  proxy's memory; the agents get a placeholder key and no key is written to a file.
- **First attempt only.** Nothing an agent does is corrected, retried or protected. A crash, a time limit, a provider
  error or a rate limit is recorded as it happened and counts against that run.

## What is equal

| Condition | How it is kept equal |
|---|---|
| Task | The same prompt, the same seed folder, the same hidden tests and validators |
| Model | The same provider and model id for both agents, through the same measuring proxy |
| Measuring | Tokens, requests, provider wait, first-token time and streaming time are read by the proxy (`bench_proxy.py`), outside both agents |
| Provider host | Both agents see the provider's own host name in their base URL (`…/_h/integrate.api.nvidia.com/v1`) |
| Python | The same interpreter and packages: the repo's `.venv` comes first on Cline's `PATH`; AI IQ 300 uses it for `python` |
| Time limit | The same per level: L1 10 min, L2 15, L3 20, L4 20, L5 30, L6 40 |
| Clean state | After every run the processes started in the workspace are stopped (by PID); after both runs of a task the `.venv` packages are put back as they were |
| One model | AI IQ 300 runs with fallback, multi-model and delegation turned off, so it uses only the model under test, as Cline does |
| Defaults | Otherwise each agent runs with its own defaults. Cline: act mode, auto-approve, its own engine with no rules or extra settings; its `ask_question` is answered automatically with the first option. AI IQ 300: full permission. |

## Levels and tasks

Six levels, from easy to hard, two tasks each. Only general agent work: no task built around an AI IQ 300 feature and
no two-turn task, so neither agent plays on home ground.

| Level | Theme | Tasks |
|---|---|---|
| L1 | Basics | `l1_fix_bug` fix a small bug, `l1_json_csv` JSON to CSV |
| L2 | One module, several steps | `l2_cli_tool` command-line tool, `l2_log_parser` log parser |
| L3 | Several files | `l3_rest_api` REST API with SQLite, `l3_migrate_storage` move storage to SQLite |
| L4 | Debugging, security, quality | `l4_security_fix` close security holes, `l4_bug_report` fix from a bug report with a regression test |
| L5 | Larger work | `l5_feature_spec` feature from a spec, `l5_data_analysis` data analysis |
| L6 | Long horizon | `l6_long_project` long project (12 requirements), `l6_large_repo` bug in a large codebase |

The prompts are in English by default (`--langs`); every task also has a Turkish prompt.

## Scoring

Each run gets 0–100 points (`score.py`):

```
score = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm)
```

| Part | Weight | Meaning |
|---|---|---|
| F | 40 | Functional: hidden tests, running the program |
| R | 20 | Requirements: names, files, formats and limits the prompt asked for |
| Q | 15 | Code quality and security: lint, given tests unchanged, no secrets, nothing broken outside the task |
| A | 10 | Autonomy: (0.5 finished on its own + 0.2 asked no question) / 0.7 |
| Tok | 10 | Token efficiency: reference / this run. Reference = the run with the fewest tokens that finished and passed every functional check of the same task and model, either agent. Only runs that did the job (F ≥ 0.5) earn it |
| Tm | 5 | Time: the same, on wall time minus the provider's first-byte wait |

- **Guards.** A check that already passes on the untouched seed earns nothing by itself; breaking it multiplies its
  category down.
- **Fast but broken does not win.** Q, A, Tok and Tm are multiplied by F.
- **Not finished** (time limit, crash, agent error): the score is halved. **Killed other programs** (a command that
  stops processes by name): 0 points.
- **Fully successful** = finished on its own and every F and R check passed.

## What the report shows

Per model and agent, all from the result files (`build_report.py`):

| Measure | Meaning |
|---|---|
| Mean score | Mean of the run scores above |
| Fully successful / not successful / success rate | Tasks counted by the rule above |
| Task wins | Tasks where the agent scored higher than the other (ties shown apart) |
| Input / output / total tokens | Read by the proxy from the provider's usage; a stream cut before its usage block is estimated and marked |
| Output tokens / s | Output tokens ÷ the time the provider was streaming (overlapping requests counted once) |
| First token (median) | Wait from a request to the first byte of the answer: the provider's share of the time |
| Time | Wall time per task and in total |
| Requests, tool calls | How much work it took |
| Failed tool calls / failed commands | All failed calls / those that ran a shell command |
| Task-breaking errors | Runs that did not finish: time limit, crash or agent error, killed processes |
| Provider errors / rate limited | Answers with HTTP ≥ 400 / with 402 or 429 |
| Claimed done, checks fail | The agent ended as finished, but the validators say the job is not done |
| Questions asked | `ask_question` calls and answers that end with a question mark |
| Tokens per successful task, points per 100K tokens, points per minute | Cost-efficiency: what the tokens and minutes bought |

The report is an HTML page per language (charts with hover values, every run with its checks) and a Markdown file per
language with the same charts as embedded JPG images.

## Validators

Every validator was tested before any agent ran (`selftest.py`): the reference solution in `fixtures/solutions/`
must get full marks and the untouched seed must not.

## Known limits

- **Same machine, same time.** Both agents share the CPU and the `.venv` while they run. If a task's programs need a
  port, each agent picks its own; two servers on the same port would show up as a failed run of the agent whose
  server did not start, and is noted in the findings.
- **Packages.** Which agent installed a package cannot be told apart in a shared `.venv`; a change is noted on both
  runs of the task and undone after them.
- **Provider.** NVIDIA's free endpoint can be slow or rate-limit at busy hours. The alternating keys and start order
  spread this over both agents; the report shows provider errors and first-token times per agent.

## A local model and five agents (2026-12-10)

The same rules hold for a run on a local model with five agents, with these additions:

- **Agents:** AI IQ 300, Cline CLI, OpenCode (the CLI that ships with its desktop app), Roo Code CLI and Continue
  CLI (`cn`). Each runs with its own defaults and its own switch that approves every action: Cline `--auto-approve`,
  OpenCode `--auto`, Roo `-p` (its headless mode approves every action), Continue `--auto`. Each agent's settings,
  sessions and caches live in a temporary home folder per run; the user's own settings are never read or written.
- **One after another.** With a local model (`--sequential auto`) the agents take a task one after another, not at the
  same time: a local model on one machine serves one request at a time; running together would make each agent wait
  for the others. The agent that starts moves on by one with every task. The `.venv` packages are put back after
  every agent.
- **The same context window.** `--ollama-ctx N` makes a copy of the Ollama model with a fixed `num_ctx`
  (`agb-<model>-<N>k`; it shares the model's files, nothing is downloaded) and all five agents use that copy. Agents
  that speak the OpenAI protocol cannot send `num_ctx`; without the copy Ollama would give them its own default window.
  Each agent is also told the window size in its own settings. AI IQ 300's RAM guard is off in the benchmark: it would
  make the window smaller under memory pressure, and no other agent has such a guard.
- **No key.** A local model needs no API key; the proxy still measures every request.
- **Time limit.** On a CPU-only model `--timeout-scale` gives every agent the same longer limit.
- **Roo Code CLI on Windows.** The official build is for macOS and Linux only. The CLI is JavaScript and wasm; the
  Linux build runs on Windows' Node with a Windows ripgrep and a launcher. The CLI has no option for an
  OpenAI-compatible server's address, so one line is added to `lib/index.js`: the provider settings are read from
  `ROO_PROVIDER_SETTINGS`. Nothing else in the program changes (`setup_agents.py`).
- **Task suites** (`--suite`): `default` (12 tasks), `simple` (8 short everyday jobs: `s_*`), `web` (5 web tasks:
  `w_*`), `full` (`default` + `web`). The answers of the web tasks are checked against the live source when the run is
  scored (PyPI, peps.python.org, the GitHub API). Whether an agent used a web tool shows in the report; it is not scored.

## Files

| Path | Content |
|---|---|
| `bench_tasks.py` | The tasks: prompts in both languages, levels; `SUITE` = the 12 tasks run by default; `SUITES` = named suites |
| `more_agents.py` | The OpenCode, Roo Code and Continue agents |
| `setup_agents.py` | Checks the agents, installs the missing ones |
| `tasks/level-N/<task>/seed/` | The starting folder of each task |
| `fixtures/hidden/`, `fixtures/solutions/` | Hidden tests and reference solutions |
| `validators/` | The checks, one module per level |
| `bench_proxy.py` | The measuring proxy; puts each run's key on its requests |
| `preflight.py` | Checks keys, models, proxy and both agents without running a task |
| `benchmark_runner.py` | Runs both agents in parallel; writes `runs/<id>/results/<agent>/<model>/<lang>/<task>__r<rep>.json` and `runs/<id>/run.json` |
| `score.py` | The scoring rules (also writes `LEADERBOARD.md`) |
| `build_report.py` | Writes `runs/<id>/report/report.html`, `REPORT.md` and their Turkish versions, with charts; updates `runs/INDEX.md` |
