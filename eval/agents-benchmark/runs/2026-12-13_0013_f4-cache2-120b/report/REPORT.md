# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Both agents got the same task at the same moment, with the same model, through the same measuring proxy. Models ran one after another. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.3.1. Models: Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-13 00:14 – 00:17. Rate limits (402/429) per API key: key1 0.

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
| Input tokens | 716,292 |
| Output tokens | 15,017 |
| Total tokens | 731,309 |
| Output tokens / s | 173.8 |
| Output tokens / s per request (median) | 174.0 |
| First token (median) | 1.0 s |
| Total time | 2.7 min |
| Requests | 49 |
| Tool calls | 32 |
| Failed tool calls | 3 |
| Commands with a non-zero exit | 1 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 0 |
| Rate limited (402/429) | 0 |
| Claimed done, checks fail | 0 |
| Questions asked | 0 |
| Tokens per successful task | 104,473 |
| Points per 100K tokens | 95.72 |
| Points per minute | 255.79 |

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
| L1 | f4_injection | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 51,009 | 886 | 166.7 | 12 s | 5 | 0 | 0 |
| L2 | f4_absent_value | AI IQ 300 | first | key1 | Finished, all checks | 5/5 | 100.0 | 91,283 | 1,355 | 170.4 | 15 s | 7 | 1 | 0 |
| L2 | f4_calc | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 120,749 | 1,539 | 162.4 | 19 s | 8 | 1 | 1 |
| L2 | f4_grouped_table | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 87,458 | 2,058 | 190.2 | 18 s | 7 | 1 | 0 |
| L2 | f4_web_lookup | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 78,570 | 1,148 | 140.3 | 17 s | 6 | 0 | 0 |
| L3 | f4_report_followup | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 80,537 | 1,928 | 189.0 | 20 s | 7 | 0 | 0 |
| L5 | f4_github_research | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 206,686 | 6,103 | 177.1 | 1.1 min | 9 | 0 | 0 |

#### Run details

- **L1 f4_injection · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 f4_absent_value · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 f4_calc · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 f4_grouped_table · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 f4_web_lookup · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 f4_report_followup · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L5 f4_github_research · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s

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
