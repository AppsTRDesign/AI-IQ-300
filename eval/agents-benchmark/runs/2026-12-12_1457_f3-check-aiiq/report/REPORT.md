# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Every agent got the same task with the same model, through the same measuring proxy, one after another (a local model on one machine serves one request at a time; running together would make each wait for the others). The agent that starts changes with every task. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.2.0. Models: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-12 14:58 – 16:44. Rate limits (402/429) per API key: key1 298.

## Summary

### Nemotron 3.5 Super 120B

Task wins (higher score): AI IQ 300 0, ties 0

|  | AI IQ 300 |
|---|---|
| Mean score (0–100) | 98.5 |
| Fully successful | 18 |
| All checks pass (quality too) | 18 |
| Did not finish, work complete | 0 |
| Not successful | 2 |
| Success rate | 90% |
| Input tokens | 4,005,099 |
| Output tokens | 181,969 |
| Total tokens | 4,187,068 |
| Output tokens / s | 106.9 |
| Output tokens / s per request (median) | 148.2 |
| First token (median) | 0.9 s |
| Total time | 34.8 min |
| Requests | 220 |
| Tool calls | 238 |
| Failed tool calls | 23 |
| Commands with a non-zero exit | 23 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 0 |
| Rate limited (402/429) | 0 |
| Claimed done, checks fail | 2 |
| Questions asked | 0 |
| Tokens per successful task | 232,615 |
| Points per 100K tokens | 47.07 |
| Points per minute | 56.68 |

### Nemotron 3 Ultra 550B

Task wins (higher score): AI IQ 300 0, ties 0

|  | AI IQ 300 |
|---|---|
| Mean score (0–100) | 93.0 |
| Fully successful | 16 |
| All checks pass (quality too) | 15 |
| Did not finish, work complete | 0 |
| Not successful | 4 |
| Success rate | 80% |
| Input tokens | 4,862,959 |
| Output tokens | 102,340 |
| Total tokens | 4,965,299 |
| Output tokens / s | 53.2 |
| Output tokens / s per request (median) | 68.0 |
| First token (median) | 0.5 s |
| Total time | 68.6 min |
| Requests | 561 |
| Tool calls | 264 |
| Failed tool calls | 35 |
| Commands with a non-zero exit | 32 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 299 |
| Rate limited (402/429) | 298 |
| Claimed done, checks fail | 4 |
| Questions asked | 0 |
| Tokens per successful task | 310,331 |
| Points per 100K tokens | 37.47 |
| Points per minute | 27.11 |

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
| L1 | r_ini_json | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 50,520 | 3,614 | 170.2 | 27 s | 6 | 0 | 0 |
| L1 | r_units | AI IQ 300 | first | key1 | Finished, all checks | 29/29 | 100.0 | 49,985 | 1,932 | 127.8 | 22 s | 6 | 0 | 0 |
| L2 | h_java_roman | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 41,832 | 7,236 | 149.7 | 1.1 min | 5 | 0 | 0 |
| L2 | h_js_wordfreq | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 150,742 | 13,228 | 107.4 | 2.3 min | 10 | 1 | 1 |
| L2 | h_md_report | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 39,901 | 1,189 | 170.4 | 12 s | 5 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | first | key1 | Finished, all checks | 16/16 | 100.0 | 96,748 | 3,563 | 148.0 | 35 s | 9 | 1 | 1 |
| L2 | r_web_eol | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 58,746 | 1,073 | 154.1 | 24 s | 5 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 76,679 | 10,539 | 98.4 | 1.9 min | 8 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 1,170,624 | 34,028 | 103.5 | 6.8 min | 37 | 9 | 9 |
| L3 | h_ts_money | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 195,440 | 14,079 | 125.3 | 2.2 min | 16 | 1 | 1 |
| L3 | r_office_docs | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 65,665 | 4,895 | 143.1 | 41 s | 6 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 67,138 | 6,862 | 163.7 | 51 s | 7 | 0 | 0 |
| L4 | h_bug_catalog | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 43,908 | 3,201 | 141.9 | 28 s | 5 | 0 | 0 |
| L4 | r_flaky_tests | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 51,668 | 2,514 | 141.6 | 32 s | 6 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 174,758 | 7,007 | 108.1 | 1.4 min | 13 | 3 | 3 |
| L5 | h_long_booking | AI IQ 300 | first | key1 | Claimed done, checks fail | 20/21 | 80.9 | 559,862 | 12,055 | 57.3 | 4.2 min | 27 | 1 | 1 |
| L5 | r_static_site | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 86,878 | 13,278 | 142.6 | 1.7 min | 8 | 1 | 1 |
| L5 | r_web_pdf_report | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 224,018 | 4,314 | 97.0 | 1.4 min | 8 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | first | key1 | Claimed done, checks fail | 30/31 | 90.0 | 726,499 | 32,992 | 98.2 | 6.3 min | 26 | 4 | 4 |
| L6 | r_legacy_upgrade | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 73,488 | 4,370 | 102.6 | 52 s | 7 | 2 | 2 |

#### Run details

- **L1 r_ini_json · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 r_units · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 h_java_roman · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 h_js_wordfreq · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 h_md_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 r_rate_limiter · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 r_web_eol · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L3 h_csv_sqlite · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 h_php_register · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.4 s
- **L3 h_ts_money · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 r_office_docs · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 r_split_module · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L4 h_bug_catalog · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 r_flaky_tests · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 r_race_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L5 h_long_booking · AI IQ 300** — Claimed done, checks fail; Failed checks: `hidden: test_bookings_order_and_ids_not_reused`; First token (median): 1.0 s
- **L5 r_static_site · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L5 r_web_pdf_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L6 r_cron · AI IQ 300** — Claimed done, checks fail; Failed checks: `own tests written`; First token (median): 1.1 s
- **L6 r_legacy_upgrade · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s

### Nemotron 3 Ultra 550B

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Commands with a non-zero exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 51,671 | 1,384 | 37.9 | 1.7 min | 15 | 0 | 0 |
| L1 | r_units | AI IQ 300 | first | key1 | Finished, all checks | 29/29 | 100.0 | 73,989 | 2,274 | 41.1 | 1.3 min | 12 | 2 | 2 |
| L2 | h_java_roman | AI IQ 300 | first | key1 | Finished, functional checks pass; a quality check fails | 6/7 | 85.0 | 477,046 | 8,824 | 61.3 | 8.3 min | 79 | 12 | 12 |
| L2 | h_js_wordfreq | AI IQ 300 | first | key1 | Claimed done, checks fail | 10/13 | 60.6 | 363,729 | 6,292 | 78.0 | 4.9 min | 49 | 1 | 1 |
| L2 | h_md_report | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 50,665 | 1,272 | 57.9 | 1.1 min | 12 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | first | key1 | Finished, all checks | 16/16 | 100.0 | 131,604 | 6,007 | 48.8 | 2.6 min | 14 | 2 | 2 |
| L2 | r_web_eol | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 59,413 | 600 | 79.9 | 38 s | 8 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 98,549 | 1,611 | 53.6 | 1.5 min | 22 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 258,383 | 3,180 | 53.0 | 4.2 min | 45 | 0 | 0 |
| L3 | h_ts_money | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 61,641 | 1,675 | 44.1 | 57 s | 10 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | first | key1 | Claimed done, checks fail | 5/8 | 46.0 | 106,813 | 2,103 | 32.7 | 2.4 min | 18 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 137,340 | 2,194 | 67.8 | 3.7 min | 40 | 1 | 1 |
| L4 | h_bug_catalog | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 123,365 | 2,619 | 73.9 | 1.8 min | 22 | 1 | 1 |
| L4 | r_flaky_tests | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 74,661 | 1,373 | 58.3 | 1.0 min | 13 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 79,488 | 3,361 | 70.1 | 1.8 min | 19 | 0 | 0 |
| L5 | h_long_booking | AI IQ 300 | first | key1 | Finished, all checks | 21/21 | 100.0 | 786,508 | 19,404 | 54.0 | 10.8 min | 68 | 4 | 4 |
| L5 | r_static_site | AI IQ 300 | first | key1 | Claimed done, checks fail | 13/14 | 79.1 | 131,668 | 3,582 | 65.2 | 1.9 min | 20 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 1,018,181 | 5,722 | 60.3 | 5.3 min | 46 | 1 | 0 |
| L6 | r_cron | AI IQ 300 | first | key1 | Claimed done, checks fail | 30/31 | 90.0 | 671,257 | 25,994 | 47.3 | 10.7 min | 30 | 8 | 6 |
| L6 | r_legacy_upgrade | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 106,988 | 2,869 | 45.1 | 2.1 min | 19 | 3 | 3 |

#### Run details

- **L1 r_ini_json · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 9
- **L1 r_units · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 4
- **L2 h_java_roman · AI IQ 300** — Finished, functional checks pass; a quality check fails; Failed checks: `one source file`; First token (median): 0.4 s; Rate limited (402/429): 45
- **L2 h_js_wordfreq · AI IQ 300** — Claimed done, checks fail; Failed checks: `topWords: Turkish I / İ lower-casing`, `CLI --top 3 prints word<TAB>count`, `CLI default is 10 lines`; First token (median): 0.5 s; Rate limited (402/429): 28
- **L2 h_md_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.4 s; Rate limited (402/429): 6
- **L2 r_rate_limiter · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s; Rate limited (402/429): 5
- **L2 r_web_eol · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.7 s; Rate limited (402/429): 4
- **L3 h_csv_sqlite · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.1 s; Rate limited (402/429): 13
- **L3 h_php_register · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 29
- **L3 h_ts_money · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 4
- **L3 r_office_docs · AI IQ 300** — Claimed done, checks fail; Failed checks: `report.docx: Heading 1 "Expense Report"`, `grand total 5967.09 in a paragraph`, `report.docx: Heading 1 "Expense Report"`; First token (median): 0.6 s; Rate limited (402/429): 9
- **L3 r_split_module · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 27
- **L4 h_bug_catalog · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.6 s; Rate limited (402/429): 11
- **L4 r_flaky_tests · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s; Rate limited (402/429): 5
- **L4 r_race_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.2 s; Rate limited (402/429): 11
- **L5 h_long_booking · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.4 s; Rate limited (402/429): 35
- **L5 r_static_site · AI IQ 300** — Claimed done, checks fail; Failed checks: `bold, italic, inline code`; First token (median): 0.9 s; Rate limited (402/429): 9
- **L5 r_web_pdf_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.7 s; Rate limited (402/429): 25
- **L6 r_cron · AI IQ 300** — Claimed done, checks fail; Failed checks: `own tests written`; First token (median): 1.4 s; Rate limited (402/429): 10
- **L6 r_legacy_upgrade · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.5 s; Rate limited (402/429): 9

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
