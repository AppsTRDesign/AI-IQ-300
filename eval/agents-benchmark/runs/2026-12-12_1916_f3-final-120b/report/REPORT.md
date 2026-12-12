# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Every agent got the same task with the same model, through the same measuring proxy, one after another (a local model on one machine serves one request at a time; running together would make each wait for the others). The agent that starts changes with every task. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.2.0. Models: Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-12 19:18 – 19:35. Rate limits (402/429) per API key: key1 0.

## Summary

### Nemotron 3.5 Super 120B

Task wins (higher score): AI IQ 300 0, ties 0

|  | AI IQ 300 |
|---|---|
| Mean score (0–100) | 100.0 |
| Fully successful | 10 |
| All checks pass (quality too) | 10 |
| Did not finish, work complete | 0 |
| Not successful | 0 |
| Success rate | 100% |
| Input tokens | 1,647,427 |
| Output tokens | 124,516 |
| Total tokens | 1,771,943 |
| Output tokens / s | 136.8 |
| Output tokens / s per request (median) | 156.3 |
| First token (median) | 1.0 s |
| Total time | 17.9 min |
| Requests | 109 |
| Tool calls | 105 |
| Failed tool calls | 8 |
| Commands with a non-zero exit | 8 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 0 |
| Rate limited (402/429) | 0 |
| Claimed done, checks fail | 0 |
| Questions asked | 0 |
| Tokens per successful task | 177,194 |
| Points per 100K tokens | 56.44 |
| Points per minute | 55.93 |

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
| L2 | h_java_roman | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 30,028 | 11,199 | 114.0 | 1.8 min | 4 | 0 | 0 |
| L2 | h_js_wordfreq | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 180,980 | 15,068 | 141.5 | 2.1 min | 12 | 1 | 1 |
| L2 | r_rate_limiter | AI IQ 300 | first | key1 | Finished, all checks | 16/16 | 100.0 | 118,835 | 4,178 | 116.3 | 48 s | 10 | 1 | 1 |
| L3 | h_php_register | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 186,444 | 17,048 | 131.2 | 2.4 min | 11 | 1 | 1 |
| L3 | r_office_docs | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 110,809 | 7,021 | 145.6 | 60 s | 9 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 98,079 | 4,980 | 100.8 | 1.0 min | 9 | 1 | 1 |
| L5 | h_long_booking | AI IQ 300 | first | key1 | Finished, all checks | 21/21 | 100.0 | 398,852 | 18,359 | 165.0 | 2.4 min | 20 | 2 | 2 |
| L5 | r_static_site | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 80,026 | 13,203 | 134.6 | 1.9 min | 8 | 1 | 1 |
| L5 | r_web_pdf_report | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 197,920 | 5,472 | 151.2 | 53 s | 10 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | first | key1 | Finished, all checks | 31/31 | 100.0 | 245,454 | 27,988 | 142.6 | 3.6 min | 16 | 1 | 1 |

#### Run details

- **L2 h_java_roman · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 h_js_wordfreq · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 r_rate_limiter · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 h_php_register · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 r_office_docs · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L4 r_race_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L5 h_long_booking · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L5 r_static_site · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L5 r_web_pdf_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L6 r_cron · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s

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
