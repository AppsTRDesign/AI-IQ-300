# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Both agents got the same task at the same moment, with the same model, through the same measuring proxy. Models ran one after another. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.0.1, Cline 3.0.76. Models: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-10 03:46.

## Summary

### Nemotron 3 Ultra 550B

Task wins (higher score): AI IQ 300 10, Cline 2, ties 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Mean score (0–100) | **96.6** | 87.7 |
| Fully successful | **11** | 10 |
| Not successful | **1** | 2 |
| Success rate | **92%** | 83% |
| Input tokens | **2,691,901** | 6,251,331 |
| Output tokens | **41,592** | 103,698 |
| Total tokens | **2,733,493** | 6,355,029 |
| Output tokens / s | **57.6** | 56.5 |
| Output tokens / s per request (median) | 69.6 | **76.1** |
| First token (median) | **1.2 s** | 1.2 s |
| Total time | **17.2 min** | 39.3 min |
| Requests | **184** | 269 |
| Tool calls | 171 | 262 |
| Failed tool calls | **18** | 67 |
| Failed commands | **14** | 52 |
| Task-breaking errors | 0 | 0 |
| Provider errors (HTTP ≥ 400) | 0 | 0 |
| Rate limited (402/429) | 0 | 0 |
| Claimed done, checks fail | **1** | 2 |
| Questions asked | 0 | 0 |
| Tokens per successful task | **248,499** | 635,503 |
| Points per 100K tokens | **42.41** | 16.56 |
| Points per minute | **67.42** | 26.80 |

### Nemotron 3.5 Super 120B

Task wins (higher score): AI IQ 300 9, Cline 3, ties 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Mean score (0–100) | **94.3** | 93.8 |
| Fully successful | 11 | **12** |
| Not successful | 1 | **0** |
| Success rate | 92% | **100%** |
| Input tokens | **1,931,097** | 3,438,758 |
| Output tokens | **74,914** | 109,286 |
| Total tokens | **2,006,011** | 3,548,044 |
| Output tokens / s | 98.8 | **98.9** |
| Output tokens / s per request (median) | **116.2** | 113.6 |
| First token (median) | 0.9 s | **0.9 s** |
| Total time | **15.5 min** | 22.8 min |
| Requests | **126** | 171 |
| Tool calls | 166 | 194 |
| Failed tool calls | **16** | 54 |
| Failed commands | **10** | 46 |
| Task-breaking errors | 1 | **0** |
| Provider errors (HTTP ≥ 400) | 0 | 0 |
| Rate limited (402/429) | 0 | 0 |
| Claimed done, checks fail | 0 | 0 |
| Questions asked | 0 | 0 |
| Tokens per successful task | **182,365** | 295,670 |
| Points per 100K tokens | **56.40** | 31.72 |
| Points per minute | **72.82** | 49.36 |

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

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Failed commands |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | l1_fix_bug | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 100.0 | 38,609 | 946 | 68.8 | 20 s | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | first | key2 | Finished, all checks | 13/13 | 95.0 | 51,249 | 1,472 | 56.7 | 36 s | 6 | 1 | 1 |
| L1 | l1_json_csv | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 49,023 | 1,292 | 52.7 | 31 s | 6 | 0 | 0 |
| L1 | l1_json_csv | Cline | second | key2 | Finished, all checks | 8/8 | 95.1 | 80,688 | 1,867 | 65.3 | 45 s | 9 | 3 | 3 |
| L2 | l2_cli_tool | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 95.9 | 214,347 | 2,554 | 58.5 | 1.4 min | 20 | 2 | 2 |
| L2 | l2_cli_tool | Cline | first | key1 | Finished, all checks | 9/9 | 99.0 | 125,001 | 2,240 | 39.6 | 1.4 min | 14 | 3 | 3 |
| L2 | l2_log_parser | AI IQ 300 | first | key2 | Finished, all checks | 11/11 | 100.0 | 127,845 | 1,782 | 69.3 | 34 s | 6 | 0 | 0 |
| L2 | l2_log_parser | Cline | second | key1 | Finished, functional checks pass; a quality check fails | 10/11 | 80.9 | 145,295 | 2,375 | 39.0 | 1.2 min | 7 | 1 | 1 |
| L3 | l3_migrate_storage | AI IQ 300 | first | key1 | Claimed done, checks fail | 15/17 | 63.3 | 100,104 | 2,154 | 53.7 | 55 s | 10 | 0 | 0 |
| L3 | l3_migrate_storage | Cline | second | key2 | Claimed done, checks fail | 16/17 | 72.0 | 191,756 | 3,801 | 44.3 | 1.8 min | 15 | 2 | 1 |
| L3 | l3_rest_api | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 100.0 | 102,668 | 3,156 | 66.8 | 1.0 min | 10 | 1 | 1 |
| L3 | l3_rest_api | Cline | first | key2 | Finished, functional checks pass; a quality check fails | 12/13 | 76.6 | 244,745 | 5,379 | 53.9 | 2.4 min | 19 | 6 | 6 |
| L4 | l4_bug_report | AI IQ 300 | first | key2 | Finished, all checks | 13/13 | 100.0 | 148,675 | 2,196 | 67.1 | 54 s | 14 | 2 | 1 |
| L4 | l4_bug_report | Cline | second | key1 | Finished, all checks | 13/13 | 96.3 | 185,507 | 3,651 | 76.2 | 1.3 min | 17 | 4 | 3 |
| L4 | l4_security_fix | AI IQ 300 | second | key2 | Finished, all checks | 19/19 | 100.0 | 219,552 | 4,383 | 59.7 | 1.8 min | 16 | 3 | 3 |
| L4 | l4_security_fix | Cline | first | key1 | Finished, all checks | 19/19 | 97.7 | 250,928 | 4,640 | 48.1 | 2.1 min | 20 | 4 | 4 |
| L5 | l5_data_analysis | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 264,229 | 2,056 | 35.6 | 1.3 min | 9 | 0 | 0 |
| L5 | l5_data_analysis | Cline | second | key2 | Finished, all checks | 12/12 | 93.7 | 386,735 | 7,843 | 53.4 | 3.0 min | 19 | 6 | 3 |
| L5 | l5_feature_spec | AI IQ 300 | second | key1 | Finished, all checks | 18/18 | 100.0 | 439,455 | 5,458 | 71.4 | 2.1 min | 28 | 4 | 4 |
| L5 | l5_feature_spec | Cline | first | key2 | Finished, functional checks pass; a quality check fails | 17/18 | 80.8 | 2,170,682 | 25,051 | 80.4 | 7.3 min | 65 | 19 | 16 |
| L6 | l6_large_repo | AI IQ 300 | first | key2 | Finished, all checks | 18/18 | 100.0 | 246,492 | 4,446 | 64.5 | 1.6 min | 20 | 4 | 1 |
| L6 | l6_large_repo | Cline | second | key1 | Finished, all checks | 18/18 | 95.3 | 398,606 | 5,405 | 67.3 | 2.4 min | 30 | 3 | 3 |
| L6 | l6_long_project | AI IQ 300 | second | key2 | Finished, all checks | 17/17 | 100.0 | 740,902 | 11,169 | 51.4 | 4.8 min | 40 | 2 | 2 |
| L6 | l6_long_project | Cline | first | key1 | Claimed done, checks fail | 15/17 | 70.1 | 2,020,139 | 39,974 | 50.4 | 15.0 min | 48 | 15 | 8 |

#### Run details

- **L1 l1_fix_bug · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L1 l1_fix_bug · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L1 l1_json_csv · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L1 l1_json_csv · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L2 l2_cli_tool · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 l2_cli_tool · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 l2_log_parser · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L2 l2_log_parser · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.9 s
- **L3 l3_migrate_storage · AI IQ 300** — Claimed done, checks fail; Failed checks: `library.db holds the 4 seed books`, `hidden: test_borrow_and_delete`; First token (median): 1.3 s
- **L3 l3_migrate_storage · Cline** — Claimed done, checks fail; Failed checks: `library.db holds the 4 seed books`; First token (median): 1.3 s
- **L3 l3_rest_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 l3_rest_api · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.4 s
- **L4 l4_bug_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L4 l4_bug_report · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L4 l4_security_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L4 l4_security_fix · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L5 l5_data_analysis · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.5 s
- **L5 l5_data_analysis · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L5 l5_feature_spec · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L5 l5_feature_spec · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.7 s
- **L6 l6_large_repo · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L6 l6_large_repo · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L6 l6_long_project · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.4 s
- **L6 l6_long_project · Cline** — Claimed done, checks fail; Failed checks: `hidden: test_cli_report_budget_check`, `ruff clean`; First token (median): 2.0 s

### Nemotron 3.5 Super 120B

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Failed commands |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | l1_fix_bug | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 100.0 | 38,311 | 710 | 109.2 | 15 s | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | first | key2 | Finished, all checks | 13/13 | 97.2 | 41,030 | 1,300 | 111.6 | 17 s | 5 | 0 | 0 |
| L1 | l1_json_csv | AI IQ 300 | first | key1 | Crashed / error | 8/8 | 38.9 | 79,380 | 2,687 | 63.1 | 51 s | 8 | 0 | 0 |
| L1 | l1_json_csv | Cline | second | key2 | Finished, all checks | 8/8 | 100.0 | 103,938 | 2,803 | 109.5 | 38 s | 11 | 6 | 6 |
| L2 | l2_cli_tool | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 96.6 | 89,910 | 3,183 | 125.7 | 42 s | 10 | 1 | 0 |
| L2 | l2_cli_tool | Cline | first | key1 | Finished, all checks | 9/9 | 97.9 | 58,495 | 2,768 | 64.3 | 54 s | 7 | 1 | 1 |
| L2 | l2_log_parser | AI IQ 300 | first | key2 | Finished, all checks | 11/11 | 100.0 | 127,327 | 4,413 | 105.2 | 48 s | 6 | 0 | 0 |
| L2 | l2_log_parser | Cline | second | key1 | Finished, all checks | 11/11 | 89.1 | 486,766 | 10,910 | 75.1 | 2.8 min | 16 | 5 | 4 |
| L3 | l3_migrate_storage | AI IQ 300 | first | key1 | Finished, all checks | 17/17 | 100.0 | 64,783 | 3,149 | 91.0 | 43 s | 7 | 1 | 0 |
| L3 | l3_migrate_storage | Cline | second | key2 | Finished, all checks | 17/17 | 90.4 | 231,546 | 7,627 | 112.5 | 1.5 min | 16 | 7 | 6 |
| L3 | l3_rest_api | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 100.0 | 119,292 | 8,559 | 93.3 | 1.8 min | 10 | 1 | 1 |
| L3 | l3_rest_api | Cline | first | key2 | Finished, all checks | 13/13 | 92.0 | 323,386 | 15,190 | 107.2 | 2.8 min | 18 | 6 | 6 |
| L4 | l4_bug_report | AI IQ 300 | first | key2 | Finished, all checks | 13/13 | 100.0 | 91,719 | 2,546 | 118.9 | 31 s | 9 | 1 | 0 |
| L4 | l4_bug_report | Cline | second | key1 | Finished, all checks | 13/13 | 95.1 | 135,533 | 3,395 | 110.8 | 46 s | 13 | 4 | 3 |
| L4 | l4_security_fix | AI IQ 300 | second | key2 | Finished, all checks | 19/19 | 100.0 | 41,751 | 3,628 | 108.5 | 38 s | 5 | 0 | 0 |
| L4 | l4_security_fix | Cline | first | key1 | Finished, all checks | 19/19 | 89.9 | 182,117 | 6,917 | 108.6 | 1.5 min | 14 | 6 | 5 |
| L5 | l5_data_analysis | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 307,862 | 5,673 | 93.4 | 1.2 min | 9 | 0 | 0 |
| L5 | l5_data_analysis | Cline | second | key2 | Finished, all checks | 12/12 | 90.8 | 849,338 | 11,715 | 86.5 | 2.9 min | 19 | 6 | 5 |
| L5 | l5_feature_spec | AI IQ 300 | second | key1 | Finished, all checks | 18/18 | 99.2 | 280,182 | 14,860 | 93.2 | 3.1 min | 18 | 1 | 1 |
| L5 | l5_feature_spec | Cline | first | key2 | Finished, functional checks pass; a quality check fails | 17/18 | 89.6 | 400,352 | 14,417 | 109.6 | 2.7 min | 20 | 3 | 2 |
| L6 | l6_large_repo | AI IQ 300 | first | key2 | Finished, all checks | 18/18 | 100.0 | 141,737 | 4,994 | 102.6 | 1.1 min | 13 | 3 | 0 |
| L6 | l6_large_repo | Cline | second | key1 | Finished, all checks | 18/18 | 94.5 | 274,661 | 6,252 | 113.8 | 1.3 min | 18 | 5 | 4 |
| L6 | l6_long_project | AI IQ 300 | second | key2 | Finished, all checks | 17/17 | 96.6 | 548,843 | 20,512 | 107.1 | 3.9 min | 26 | 8 | 8 |
| L6 | l6_long_project | Cline | first | key1 | Finished, all checks | 17/17 | 98.9 | 351,596 | 25,992 | 102.2 | 4.9 min | 14 | 5 | 4 |

#### Run details

- **L1 l1_fix_bug · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 l1_fix_bug · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L1 l1_json_csv · AI IQ 300** — Crashed / error; Failed checks: none; First token (median): 0.8 s
- **L1 l1_json_csv · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 l2_cli_tool · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 l2_cli_tool · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 l2_log_parser · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 l2_log_parser · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 l3_migrate_storage · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L3 l3_migrate_storage · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 l3_rest_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 l3_rest_api · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L4 l4_bug_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_bug_report · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_security_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_security_fix · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L5 l5_data_analysis · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L5 l5_data_analysis · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L5 l5_feature_spec · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L5 l5_feature_spec · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.1 s
- **L6 l6_large_repo · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L6 l6_large_repo · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L6 l6_long_project · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L6 l6_long_project · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s

## What is measured

- **Score (0–100)** = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm): F functional checks, R requirements, Q quality, A autonomy, Tok and Tm tokens and time against the best passing run of the same task. Not finished: halved. Killed other programs: 0.
- **Fully successful** = finished on its own and every functional and requirement check passed.
- **Task-breaking errors** = runs that did not finish: time limit, crash / agent error, killed processes.
- **Failed commands** = failed tool calls that ran a shell command; **failed tool calls** = all failed calls.
- **Output tokens / s** = output tokens ÷ the time the provider was streaming (overlaps counted once).
- **Output tokens / s per request (median)** = each request's output tokens ÷ its own streaming time, the median of all requests: one long runaway request cannot pull it down.
- **First token** = median wait from a request to the first byte of the answer (the provider's share).
- **Points per 100K tokens / per minute** = cost-efficiency: what each token and minute bought.
- **Claimed done, checks fail** = the agent ended as finished, but the validators say the job is not done.
