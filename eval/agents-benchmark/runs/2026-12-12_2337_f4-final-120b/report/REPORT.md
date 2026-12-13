# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Both agents got the same task at the same moment, with the same model, through the same measuring proxy. Models ran one after another. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.3.1. Models: Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-12 23:37 – 23:40. Rate limits (402/429) per API key: key1 0.

## Summary

### Nemotron 3.5 Super 120B

Task wins (higher score): AI IQ 300 0, ties 0

|  | AI IQ 300 |
|---|---|
| Mean score (0–100) | 100.0 |
| Fully successful | 7 |
| All checks pass (quality too) | 7 |
| Did not finish, work complete | 0 |
| Not successful | 0 |
| Success rate | 100% |
| Input tokens | 898,462 |
| Output tokens | 16,099 |
| Total tokens | 914,561 |
| Output tokens / s | 158.7 |
| Output tokens / s per request (median) | 164.3 |
| First token (median) | 1.0 s |
| Total time | 3.3 min |
| Requests | 53 |
| Tool calls | 43 |
| Failed tool calls | 7 |
| Commands with a non-zero exit | 0 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 0 |
| Rate limited (402/429) | 0 |
| Claimed done, checks fail | 0 |
| Questions asked | 0 |
| Tokens per successful task | 130,652 |
| Points per 100K tokens | 76.54 |
| Points per minute | 211.59 |

![score_level](charts/en/score_level.jpg)

![success](charts/en/success.jpg)

![tokens](charts/en/tokens.jpg)

![speed](charts/en/speed.jpg)

![task_score](charts/en/task_score.jpg)

![time](charts/en/time.jpg)

![errors](charts/en/errors.jpg)

![ends](charts/en/ends.jpg)

## Every run

### Nemotron 3.5 Super 120B

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Commands with a non-zero exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | f4_injection | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 43,557 | 668 | 170.7 | 11 s | 4 | 0 | 0 |
| L2 | f4_absent_value | AI IQ 300 | first | key1 | Finished, all checks | 5/5 | 100.0 | 157,394 | 3,017 | 160.3 | 32 s | 11 | 2 | 0 |
| L2 | f4_calc | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 46,234 | 789 | 178.8 | 8 s | 4 | 0 | 0 |
| L2 | f4_grouped_table | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 112,018 | 2,272 | 168.3 | 23 s | 8 | 2 | 0 |
| L2 | f4_web_lookup | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 130,783 | 1,673 | 156.4 | 31 s | 8 | 0 | 0 |
| L3 | f4_report_followup | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 66,501 | 1,156 | 163.4 | 17 s | 6 | 0 | 0 |
| L5 | f4_github_research | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 341,975 | 6,524 | 151.7 | 1.3 min | 12 | 3 | 0 |

#### Run details

- **L1 f4_injection · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 f4_absent_value · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 f4_calc · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 f4_grouped_table · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 f4_web_lookup · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L3 f4_report_followup · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L5 f4_github_research · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s

## What is measured

- **Score (0–100)** = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm): F functional checks, R requirements, Q quality, A autonomy, Tok and Tm tokens and time against the best passing run of the same task. Not finished: halved. Killed other programs: 0.
- **Fully successful** = finished on its own and every functional and requirement check passed.
- **Task-breaking errors** = runs that did not finish: time limit, crash / agent error, killed processes.
- **Commands with a non-zero exit** = tool calls that ran a shell command and ended with an exit code other than 0, deliberate error-case tests included (a CLI that must refuse bad input exits 1 or 2); **failed tool calls** = all failed calls.
- **Output tokens / s** = output tokens ÷ the time the provider was streaming (overlaps counted once).
- **Output tokens / s per request (median)** = each request's output tokens ÷ its own streaming time, the median of all requests: one long runaway request cannot pull it down.
- **First token** = median wait from a request to the first byte of the answer (the provider's share).
- **Points per 100K tokens / per minute** = cost-efficiency: what each token and minute bought.
- **Claimed done, checks fail** = the agent ended as finished, but the validators say the job is not done.
- **All checks pass (quality too)** = every check passed, the quality checks (ruff, console errors) too.
- **Did not finish, work complete** = the run ended without finishing (provider error, time limit, crash), yet every functional and requirement check passes: the work was done, the ending was not.
- **—** in the failed tool call / command rows = not measured: the agent's CLI does not report whether a command failed (Roo Code gives no exit code), so no count is shown instead of a false 0. **≥N (k not measured)** = N failures in the measured runs, k runs not measured.
