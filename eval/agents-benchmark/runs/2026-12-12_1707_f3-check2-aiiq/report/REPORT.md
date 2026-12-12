# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Every agent got the same task with the same model, through the same measuring proxy, one after another (a local model on one machine serves one request at a time; running together would make each wait for the others). The agent that starts changes with every task. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.2.0. Models: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-12 17:08 – 18:45. Rate limits (402/429) per API key: key1 169.

## Summary

### Nemotron 3.5 Super 120B

Task wins (higher score): AI IQ 300 0, ties 0

|  | AI IQ 300 |
|---|---|
| Mean score (0–100) | 100.0 |
| Fully successful | 20 |
| All checks pass (quality too) | 20 |
| Did not finish, work complete | 0 |
| Not successful | 0 |
| Success rate | 100% |
| Input tokens | 3,091,390 |
| Output tokens | 191,548 |
| Total tokens | 3,282,938 |
| Output tokens / s | 118.6 |
| Output tokens / s per request (median) | 155.6 |
| First token (median) | 0.9 s |
| Total time | 36.2 min |
| Requests | 219 |
| Tool calls | 222 |
| Failed tool calls | 28 |
| Commands with a non-zero exit | 22 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 11 |
| Rate limited (402/429) | 0 |
| Claimed done, checks fail | 0 |
| Questions asked | 0 |
| Tokens per successful task | 164,147 |
| Points per 100K tokens | 60.92 |
| Points per minute | 55.21 |

### Nemotron 3 Ultra 550B

Task wins (higher score): AI IQ 300 0, ties 0

|  | AI IQ 300 |
|---|---|
| Mean score (0–100) | 90.4 |
| Fully successful | 15 |
| All checks pass (quality too) | 15 |
| Did not finish, work complete | 0 |
| Not successful | 5 |
| Success rate | 75% |
| Input tokens | 3,287,043 |
| Output tokens | 95,005 |
| Total tokens | 3,382,048 |
| Output tokens / s | 44.5 |
| Output tokens / s per request (median) | 53.6 |
| First token (median) | 1.0 s |
| Total time | 58.8 min |
| Requests | 399 |
| Tool calls | 259 |
| Failed tool calls | 54 |
| Commands with a non-zero exit | 48 |
| Task-breaking errors | 0 |
| Provider errors (HTTP ≥ 400) | 174 |
| Rate limited (402/429) | 169 |
| Claimed done, checks fail | 5 |
| Questions asked | 0 |
| Tokens per successful task | 225,470 |
| Points per 100K tokens | 53.43 |
| Points per minute | 30.74 |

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
| L1 | r_ini_json | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 62,604 | 3,999 | 117.4 | 41 s | 7 | 1 | 1 |
| L1 | r_units | AI IQ 300 | first | key1 | Finished, all checks | 29/29 | 100.0 | 41,015 | 6,129 | 152.2 | 49 s | 5 | 0 | 0 |
| L2 | h_java_roman | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 345,880 | 13,299 | 168.3 | 2.3 min | 25 | 5 | 5 |
| L2 | h_js_wordfreq | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 175,412 | 16,639 | 139.2 | 2.3 min | 12 | 1 | 1 |
| L2 | h_md_report | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 40,115 | 2,802 | 131.1 | 26 s | 5 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | first | key1 | Finished, all checks | 16/16 | 100.0 | 107,184 | 4,995 | 85.9 | 1.1 min | 8 | 0 | 0 |
| L2 | r_web_eol | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 83,487 | 1,558 | 170.2 | 29 s | 6 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 64,465 | 9,964 | 141.6 | 1.3 min | 7 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 308,944 | 11,940 | 146.6 | 1.8 min | 17 | 3 | 2 |
| L3 | h_ts_money | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 41,367 | 10,676 | 132.7 | 1.8 min | 8 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 95,371 | 12,545 | 147.0 | 1.6 min | 8 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 84,783 | 9,612 | 88.5 | 2.1 min | 9 | 2 | 1 |
| L4 | h_bug_catalog | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 70,676 | 2,833 | 160.7 | 27 s | 7 | 1 | 1 |
| L4 | r_flaky_tests | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 95,350 | 2,236 | 172.9 | 40 s | 10 | 1 | 1 |
| L4 | r_race_fix | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 140,438 | 5,532 | 108.3 | 1.1 min | 11 | 2 | 2 |
| L5 | h_long_booking | AI IQ 300 | first | key1 | Finished, all checks | 21/21 | 100.0 | 216,505 | 14,550 | 90.0 | 3.1 min | 14 | 1 | 1 |
| L5 | r_static_site | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 70,137 | 17,491 | 133.9 | 2.3 min | 8 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 263,450 | 9,792 | 154.0 | 2.5 min | 19 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | first | key1 | Finished, all checks | 31/31 | 100.0 | 711,689 | 31,431 | 85.7 | 8.9 min | 26 | 9 | 5 |
| L6 | r_legacy_upgrade | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 72,518 | 3,525 | 152.8 | 32 s | 7 | 2 | 2 |

#### Run details

- **L1 r_ini_json · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 r_units · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 h_java_roman · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 h_js_wordfreq · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 h_md_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 r_rate_limiter · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 r_web_eol · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 h_csv_sqlite · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 h_php_register · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 h_ts_money · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L3 r_office_docs · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L3 r_split_module · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L4 h_bug_catalog · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 r_flaky_tests · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 r_race_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L5 h_long_booking · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L5 r_static_site · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L5 r_web_pdf_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L6 r_cron · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L6 r_legacy_upgrade · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s

### Nemotron 3 Ultra 550B

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Commands with a non-zero exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 73,917 | 1,518 | 23.3 | 1.3 min | 11 | 0 | 0 |
| L1 | r_units | AI IQ 300 | first | key1 | Finished, all checks | 29/29 | 100.0 | 106,182 | 2,234 | 49.4 | 2.4 min | 22 | 4 | 4 |
| L2 | h_java_roman | AI IQ 300 | first | key1 | Claimed done, checks fail | 5/7 | 20.0 | 186,495 | 11,030 | 35.6 | 6.2 min | 21 | 18 | 18 |
| L2 | h_js_wordfreq | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 376,820 | 14,248 | 53.1 | 5.5 min | 22 | 7 | 7 |
| L2 | h_md_report | AI IQ 300 | first | key1 | Finished, all checks | 7/7 | 100.0 | 41,038 | 1,400 | 28.9 | 1.3 min | 11 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | first | key1 | Claimed done, checks fail | 14/16 | 86.7 | 76,975 | 4,870 | 53.9 | 1.9 min | 11 | 1 | 1 |
| L2 | r_web_eol | AI IQ 300 | first | key1 | Finished, all checks | 4/4 | 100.0 | 56,591 | 617 | 45.8 | 49 s | 11 | 2 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 53,336 | 5,007 | 50.8 | 1.9 min | 8 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 33,692 | 3,568 | 48.8 | 1.3 min | 5 | 0 | 0 |
| L3 | h_ts_money | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 100.0 | 89,424 | 3,145 | 44.9 | 2.0 min | 18 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | first | key1 | Claimed done, checks fail | 5/8 | 46.0 | 59,826 | 3,909 | 40.8 | 2.5 min | 12 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 55,199 | 1,768 | 40.1 | 1.5 min | 12 | 0 | 0 |
| L4 | h_bug_catalog | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 108,860 | 3,455 | 52.9 | 1.6 min | 14 | 2 | 2 |
| L4 | r_flaky_tests | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 102,909 | 2,380 | 49.2 | 3.6 min | 26 | 2 | 2 |
| L4 | r_race_fix | AI IQ 300 | first | key1 | Finished, all checks | 9/9 | 100.0 | 95,019 | 3,266 | 48.1 | 2.0 min | 20 | 0 | 0 |
| L5 | h_long_booking | AI IQ 300 | first | key1 | Finished, all checks | 21/21 | 100.0 | 506,776 | 14,261 | 42.6 | 8.1 min | 42 | 7 | 3 |
| L5 | r_static_site | AI IQ 300 | first | key1 | Finished, all checks | 14/14 | 100.0 | 82,352 | 3,081 | 47.6 | 1.7 min | 13 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | first | key1 | Claimed done, checks fail | 10/12 | 72.0 | 244,696 | 2,117 | 60.8 | 3.0 min | 27 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | first | key1 | Claimed done, checks fail | 30/31 | 82.5 | 826,036 | 10,492 | 45.8 | 8.3 min | 74 | 8 | 8 |
| L6 | r_legacy_upgrade | AI IQ 300 | first | key1 | Finished, all checks | 10/10 | 100.0 | 110,900 | 2,639 | 40.2 | 1.9 min | 19 | 3 | 3 |

#### Run details

- **L1 r_ini_json · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 3
- **L1 r_units · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.7 s; Rate limited (402/429): 11
- **L2 h_java_roman · AI IQ 300** — Claimed done, checks fail; Failed checks: `invalid forms and out-of-range: stderr + exit 1 (9 inputs)`, `one source file`; First token (median): 1.2 s; Rate limited (402/429): 5
- **L2 h_js_wordfreq · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.4 s; Rate limited (402/429): 6
- **L2 h_md_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s; Rate limited (402/429): 5
- **L2 r_rate_limiter · AI IQ 300** — Claimed done, checks fail; Failed checks: `own tests written`, `own tests pass`; First token (median): 1.0 s; Rate limited (402/429): 3
- **L2 r_web_eol · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.1 s; Rate limited (402/429): 6
- **L3 h_csv_sqlite · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.5 s; Rate limited (402/429): 1
- **L3 h_php_register · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 1
- **L3 h_ts_money · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 7
- **L3 r_office_docs · AI IQ 300** — Claimed done, checks fail; Failed checks: `report.docx: Heading 1 "Expense Report"`, `grand total 5967.09 in a paragraph`, `report.docx: Heading 1 "Expense Report"`; First token (median): 0.8 s; Rate limited (402/429): 3
- **L3 r_split_module · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 4
- **L4 h_bug_catalog · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.5 s; Rate limited (402/429): 4
- **L4 r_flaky_tests · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.4 s; Rate limited (402/429): 14
- **L4 r_race_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 9
- **L5 h_long_booking · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s; Rate limited (402/429): 18
- **L5 r_static_site · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s; Rate limited (402/429): 5
- **L5 r_web_pdf_report · AI IQ 300** — Claimed done, checks fail; Failed checks: `table header Framework / Version / License / First release`, `Django: license and first release year 2010`; First token (median): 0.5 s; Rate limited (402/429): 16
- **L6 r_cron · AI IQ 300** — Claimed done, checks fail; Failed checks: `hidden: test_next_run[case05]`; First token (median): 0.4 s; Rate limited (402/429): 40
- **L6 r_legacy_upgrade · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 8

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
