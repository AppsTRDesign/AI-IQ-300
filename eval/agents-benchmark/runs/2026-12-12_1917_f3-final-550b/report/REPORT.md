# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Every agent got the same task with the same model, through the same measuring proxy, one after another (a local model on one machine serves one request at a time; running together would make each wait for the others). The agent that starts changes with every task. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.2.0. Models: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`). Language of the prompts: en. Date: 2026-12-12 19:25 – 20:02. Rate limits (402/429) per API key: key1 186.

## Summary

### Nemotron 3 Ultra 550B

Task wins (higher score): AI IQ 300 0, ties 0

|  | AI IQ 300 |
|---|---|
| Mean score (0–100) | 90.5 |
| Fully successful | 6 |
| All checks pass (quality too) | 6 |
| Did not finish, work complete | 0 |
| Not successful | 4 |
| Success rate | 60% |
| Input tokens | 2,891,880 |
| Output tokens | 70,178 |
| Total tokens | 2,962,058 |
| Output tokens / s | 53.0 |
| Output tokens / s per request (median) | 64.1 |
| First token (median) | 0.6 s |
| Total time | 44.5 min |
| Requests | 362 |
| Tool calls | 154 |
| Failed tool calls | 38 |
| Commands with a non-zero exit | 34 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 187 |
| Rate limited (402/429) | 186 |
| Claimed done, checks fail | 4 |
| Questions asked | 0 |
| Tokens per successful task | 493,676 |
| Points per 100K tokens | 30.54 |
| Points per minute | 20.32 |

![score_level](charts/en/score_level.jpg)

![success](charts/en/success.jpg)

![tokens](charts/en/tokens.jpg)

![speed](charts/en/speed.jpg)

![task_score](charts/en/task_score.jpg)

![time](charts/en/time.jpg)

![errors](charts/en/errors.jpg)

![ends](charts/en/ends.jpg)

## Every run

### Nemotron 3 Ultra 550B

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Commands with a non-zero exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2 | h_java_roman | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 503,348 | 10,062 | 55.1 | 8.2 min | 76 | 16 | 15 |
| L2 | h_js_wordfreq | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 287,315 | 5,312 | 34.6 | 5.0 min | 41 | 4 | 3 |
| L2 | r_rate_limiter | AI IQ 300 | first | key1 | Finished, all checks | 16/16 | 100.0 | 95,452 | 5,021 | 39.1 | 3.4 min | 20 | 1 | 1 |
| L3 | h_php_register | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 40,611 | 1,865 | 63.3 | 37 s | 6 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 89,664 | 2,268 | 42.9 | 1.4 min | 12 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 123,199 | 4,760 | 61.5 | 2.0 min | 19 | 1 | 1 |
| L5 | h_long_booking | AI IQ 300 | first | key1 | Claimed done, checks fail | 20/21 | 80.9 | 952,493 | 22,802 | 56.8 | 11.5 min | 80 | 11 | 9 |
| L5 | r_static_site | AI IQ 300 | first | key1 | Claimed done, checks fail | 13/14 | 79.1 | 192,728 | 6,798 | 67.0 | 4.6 min | 42 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | first | key1 | Claimed done, checks fail | 10/12 | 72.0 | 213,929 | 2,688 | 74.6 | 1.9 min | 17 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | first | key1 | Claimed done, checks fail | 29/31 | 72.5 | 393,141 | 8,602 | 53.8 | 5.9 min | 49 | 5 | 5 |

#### Run details

- **L2 h_java_roman · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 42
- **L2 h_js_wordfreq · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 22
- **L2 r_rate_limiter · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.2 s; Rate limited (402/429): 11
- **L3 h_php_register · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 2
- **L3 r_office_docs · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 5
- **L4 r_race_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 9
- **L5 h_long_booking · AI IQ 300** — Claimed done, checks fail; Failed checks: `hidden: test_cancel_promotes_in_order_skipping_misfits`; First token (median): 0.9 s; Rate limited (402/429): 37
- **L5 r_static_site · AI IQ 300** — Claimed done, checks fail; Failed checks: `bold, italic, inline code`; First token (median): 0.3 s; Rate limited (402/429): 25
- **L5 r_web_pdf_report · AI IQ 300** — Claimed done, checks fail; Failed checks: `table header Framework / Version / License / First release`, `Django: license and first release year 2010`; First token (median): 0.9 s; Rate limited (402/429): 6
- **L6 r_cron · AI IQ 300** — Claimed done, checks fail; Failed checks: `hidden: test_next_run[case05]`, `own tests written`; First token (median): 0.3 s; Rate limited (402/429): 27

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
