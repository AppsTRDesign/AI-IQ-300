# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Both agents got the same task at the same moment, with the same model, through the same measuring proxy. Models ran one after another. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.0.1 (code `4107a34`), Cline 3.0.76. Models: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-10 05:25.

## Summary

### Nemotron 3 Ultra 550B

Task wins (higher score): AI IQ 300 11, Cline 1, ties 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Mean score (0–100) | **97.1** | 87.9 |
| Fully successful | **11** | 10 |
| Not successful | **1** | 2 |
| Success rate | **92%** | 83% |
| Input tokens | **2,755,080** | 4,921,462 |
| Output tokens | **45,420** | 85,197 |
| Total tokens | **2,800,500** | 5,006,659 |
| Output tokens / s | **53.6** | 51.1 |
| Output tokens / s per request (median) | **68.0** | 66.7 |
| First token (median) | **1.3 s** | 1.3 s |
| Total time | **19.6 min** | 36.6 min |
| Requests | **177** | 254 |
| Tool calls | 161 | 244 |
| Failed tool calls | **12** | 60 |
| Failed commands | **12** | 46 |
| Task-breaking errors | 0 | 0 |
| Provider errors (HTTP ≥ 400) | 0 | 0 |
| Rate limited (402/429) | 0 | 0 |
| Claimed done, checks fail | **1** | 2 |
| Questions asked | 0 | 0 |
| Tokens per successful task | **254,591** | 500,666 |
| Points per 100K tokens | **41.61** | 21.06 |
| Points per minute | **59.41** | 28.78 |

### Nemotron 3.5 Super 120B

Task wins (higher score): AI IQ 300 11, Cline 1, ties 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Mean score (0–100) | **99.8** | 91.4 |
| Fully successful | 12 | 12 |
| Not successful | 0 | 0 |
| Success rate | 100% | 100% |
| Input tokens | **1,515,815** | 4,668,334 |
| Output tokens | **79,750** | 117,584 |
| Total tokens | **1,595,565** | 4,785,918 |
| Output tokens / s | 90.2 | **95.1** |
| Output tokens / s per request (median) | **112.8** | 110.1 |
| First token (median) | **0.9 s** | 0.9 s |
| Total time | **17.2 min** | 25.2 min |
| Requests | **108** | 185 |
| Tool calls | 127 | 218 |
| Failed tool calls | **6** | 60 |
| Failed commands | **5** | 49 |
| Task-breaking errors | 0 | 0 |
| Provider errors (HTTP ≥ 400) | 0 | 0 |
| Rate limited (402/429) | 0 | 0 |
| Claimed done, checks fail | 0 | 0 |
| Questions asked | 0 | 0 |
| Tokens per successful task | **132,964** | 398,826 |
| Points per 100K tokens | **75.07** | 22.91 |
| Points per minute | **69.57** | 43.49 |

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
| L1 | l1_fix_bug | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 100.0 | 38,739 | 984 | 46.4 | 31 s | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | first | key2 | Finished, all checks | 13/13 | 94.8 | 67,534 | 1,328 | 51.0 | 37 s | 8 | 1 | 1 |
| L1 | l1_json_csv | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 48,695 | 1,147 | 52.3 | 33 s | 6 | 0 | 0 |
| L1 | l1_json_csv | Cline | second | key2 | Finished, all checks | 8/8 | 91.4 | 101,220 | 1,949 | 28.4 | 1.8 min | 12 | 1 | 1 |
| L2 | l2_cli_tool | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 98.6 | 156,288 | 2,167 | 61.2 | 1.0 min | 16 | 2 | 2 |
| L2 | l2_cli_tool | Cline | first | key1 | Finished, all checks | 9/9 | 99.0 | 133,835 | 2,314 | 54.1 | 1.2 min | 15 | 3 | 3 |
| L2 | l2_log_parser | AI IQ 300 | first | key2 | Finished, all checks | 11/11 | 100.0 | 128,027 | 1,638 | 51.2 | 40 s | 6 | 0 | 0 |
| L2 | l2_log_parser | Cline | second | key1 | Finished, functional checks pass; a quality check fails | 10/11 | 76.3 | 344,143 | 3,343 | 57.0 | 1.4 min | 13 | 3 | 3 |
| L3 | l3_migrate_storage | AI IQ 300 | first | key1 | Claimed done, checks fail | 16/17 | 74.2 | 76,095 | 1,771 | 62.8 | 41 s | 8 | 0 | 0 |
| L3 | l3_migrate_storage | Cline | second | key2 | Claimed done, checks fail | 16/17 | 72.0 | 276,563 | 4,488 | 54.1 | 2.0 min | 20 | 5 | 3 |
| L3 | l3_rest_api | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 92.5 | 222,566 | 6,002 | 41.0 | 3.2 min | 16 | 3 | 3 |
| L3 | l3_rest_api | Cline | first | key2 | Finished, functional checks pass; a quality check fails | 12/13 | 85.0 | 110,076 | 2,985 | 39.6 | 1.8 min | 12 | 3 | 3 |
| L4 | l4_bug_report | AI IQ 300 | first | key2 | Finished, all checks | 13/13 | 100.0 | 100,508 | 2,574 | 62.5 | 53 s | 9 | 1 | 1 |
| L4 | l4_bug_report | Cline | second | key1 | Finished, all checks | 13/13 | 92.0 | 189,799 | 5,076 | 40.4 | 2.5 min | 14 | 4 | 4 |
| L4 | l4_security_fix | AI IQ 300 | second | key2 | Finished, all checks | 19/19 | 100.0 | 158,484 | 2,675 | 44.1 | 1.4 min | 15 | 0 | 0 |
| L4 | l4_security_fix | Cline | first | key1 | Finished, all checks | 19/19 | 93.3 | 350,057 | 4,783 | 63.4 | 2.3 min | 27 | 8 | 7 |
| L5 | l5_data_analysis | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 264,130 | 2,258 | 53.7 | 56 s | 8 | 0 | 0 |
| L5 | l5_data_analysis | Cline | second | key2 | Finished, all checks | 12/12 | 91.5 | 482,791 | 7,827 | 42.3 | 4.0 min | 22 | 6 | 4 |
| L5 | l5_feature_spec | AI IQ 300 | second | key1 | Finished, all checks | 18/18 | 100.0 | 322,813 | 4,196 | 52.7 | 2.0 min | 23 | 4 | 4 |
| L5 | l5_feature_spec | Cline | first | key2 | Finished, all checks | 18/18 | 90.9 | 957,970 | 10,777 | 69.8 | 3.8 min | 50 | 13 | 11 |
| L6 | l6_large_repo | AI IQ 300 | first | key2 | Finished, all checks | 18/18 | 100.0 | 155,455 | 3,949 | 44.1 | 2.0 min | 14 | 0 | 0 |
| L6 | l6_large_repo | Cline | second | key1 | Finished, all checks | 18/18 | 95.1 | 216,319 | 5,939 | 38.8 | 3.5 min | 18 | 3 | 3 |
| L6 | l6_long_project | AI IQ 300 | second | key2 | Finished, all checks | 17/17 | 100.0 | 1,083,280 | 16,059 | 64.2 | 5.8 min | 51 | 2 | 2 |
| L6 | l6_long_project | Cline | first | key1 | Claimed done, checks fail | 15/17 | 73.1 | 1,691,155 | 34,388 | 55.5 | 11.9 min | 43 | 10 | 3 |

#### Run details

- **L1 l1_fix_bug · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L1 l1_fix_bug · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L1 l1_json_csv · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L1 l1_json_csv · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L2 l2_cli_tool · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L2 l2_cli_tool · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.5 s
- **L2 l2_log_parser · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L2 l2_log_parser · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.4 s
- **L3 l3_migrate_storage · AI IQ 300** — Claimed done, checks fail; Failed checks: `hidden: test_borrow_and_delete`; First token (median): 1.4 s
- **L3 l3_migrate_storage · Cline** — Claimed done, checks fail; Failed checks: `library.db holds the 4 seed books`; First token (median): 1.3 s
- **L3 l3_rest_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.6 s
- **L3 l3_rest_api · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.2 s
- **L4 l4_bug_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L4 l4_bug_report · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L4 l4_security_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L4 l4_security_fix · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L5 l5_data_analysis · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L5 l5_data_analysis · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L5 l5_feature_spec · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L5 l5_feature_spec · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L6 l6_large_repo · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L6 l6_large_repo · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L6 l6_long_project · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L6 l6_long_project · Cline** — Claimed done, checks fail; Failed checks: `hidden: test_cli_report_budget_check`, `ruff clean`; First token (median): 1.7 s

### Nemotron 3.5 Super 120B

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Failed commands |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | l1_fix_bug | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 98.6 | 38,482 | 740 | 79.8 | 14 s | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | first | key2 | Finished, all checks | 13/13 | 99.3 | 32,492 | 1,306 | 124.3 | 16 s | 4 | 1 | 1 |
| L1 | l1_json_csv | AI IQ 300 | first | key1 | Finished, all checks | 8/8 | 100.0 | 48,756 | 1,859 | 116.4 | 26 s | 6 | 0 | 0 |
| L1 | l1_json_csv | Cline | second | key2 | Finished, all checks | 8/8 | 93.0 | 91,706 | 2,954 | 110.6 | 40 s | 10 | 3 | 3 |
| L2 | l2_cli_tool | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 100.0 | 39,564 | 2,289 | 106.1 | 30 s | 5 | 0 | 0 |
| L2 | l2_cli_tool | Cline | first | key1 | Finished, all checks | 9/9 | 93.8 | 69,574 | 3,028 | 87.7 | 46 s | 8 | 4 | 4 |
| L2 | l2_log_parser | AI IQ 300 | first | key2 | Finished, all checks | 11/11 | 100.0 | 128,040 | 6,511 | 93.5 | 1.3 min | 6 | 0 | 0 |
| L2 | l2_log_parser | Cline | second | key1 | Finished, all checks | 11/11 | 90.1 | 634,290 | 11,148 | 99.4 | 2.3 min | 20 | 7 | 6 |
| L3 | l3_migrate_storage | AI IQ 300 | first | key1 | Finished, all checks | 17/17 | 100.0 | 130,464 | 5,455 | 117.0 | 1.0 min | 12 | 0 | 0 |
| L3 | l3_migrate_storage | Cline | second | key2 | Finished, all checks | 17/17 | 98.0 | 138,378 | 6,390 | 100.9 | 1.3 min | 10 | 3 | 2 |
| L3 | l3_rest_api | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 100.0 | 102,999 | 8,044 | 81.5 | 1.9 min | 10 | 0 | 0 |
| L3 | l3_rest_api | Cline | first | key2 | Finished, all checks | 13/13 | 95.1 | 183,998 | 11,427 | 107.5 | 2.1 min | 14 | 5 | 5 |
| L4 | l4_bug_report | AI IQ 300 | first | key2 | Finished, all checks | 13/13 | 100.0 | 120,777 | 4,053 | 112.8 | 50 s | 11 | 1 | 1 |
| L4 | l4_bug_report | Cline | second | key1 | Finished, all checks | 13/13 | 97.4 | 143,220 | 4,918 | 109.2 | 58 s | 13 | 4 | 3 |
| L4 | l4_security_fix | AI IQ 300 | second | key2 | Finished, all checks | 19/19 | 100.0 | 41,920 | 2,491 | 114.9 | 26 s | 5 | 0 | 0 |
| L4 | l4_security_fix | Cline | first | key1 | Finished, functional checks pass; a quality check fails | 18/19 | 80.6 | 220,471 | 6,546 | 73.2 | 1.9 min | 16 | 7 | 5 |
| L5 | l5_data_analysis | AI IQ 300 | first | key1 | Finished, all checks | 12/12 | 100.0 | 294,903 | 1,882 | 100.8 | 30 s | 7 | 0 | 0 |
| L5 | l5_data_analysis | Cline | second | key2 | Finished, all checks | 12/12 | 88.2 | 1,218,159 | 11,781 | 97.0 | 2.6 min | 20 | 7 | 6 |
| L5 | l5_feature_spec | AI IQ 300 | second | key1 | Finished, all checks | 18/18 | 99.1 | 253,440 | 20,907 | 69.1 | 5.5 min | 16 | 2 | 1 |
| L5 | l5_feature_spec | Cline | first | key2 | Finished, all checks | 18/18 | 94.4 | 594,427 | 23,112 | 93.5 | 4.7 min | 22 | 3 | 2 |
| L6 | l6_large_repo | AI IQ 300 | first | key2 | Finished, all checks | 18/18 | 100.0 | 116,212 | 3,978 | 106.2 | 48 s | 11 | 0 | 0 |
| L6 | l6_large_repo | Cline | second | key1 | Finished, all checks | 18/18 | 90.4 | 330,034 | 7,500 | 75.9 | 2.2 min | 18 | 5 | 4 |
| L6 | l6_long_project | AI IQ 300 | second | key2 | Finished, all checks | 17/17 | 100.0 | 200,258 | 21,541 | 104.7 | 3.8 min | 14 | 3 | 3 |
| L6 | l6_long_project | Cline | first | key1 | Finished, functional checks pass; a quality check fails | 16/17 | 75.8 | 1,011,585 | 27,474 | 97.8 | 5.4 min | 30 | 11 | 8 |

#### Run details

- **L1 l1_fix_bug · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 l1_fix_bug · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 l1_json_csv · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L1 l1_json_csv · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 l2_cli_tool · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 l2_cli_tool · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 l2_log_parser · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 l2_log_parser · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L3 l3_migrate_storage · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 l3_migrate_storage · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L3 l3_rest_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L3 l3_rest_api · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L4 l4_bug_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L4 l4_bug_report · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_security_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_security_fix · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.8 s
- **L5 l5_data_analysis · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.4 s
- **L5 l5_data_analysis · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.6 s
- **L5 l5_feature_spec · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L5 l5_feature_spec · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L6 l6_large_repo · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L6 l6_large_repo · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L6 l6_long_project · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L6 l6_long_project · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.0 s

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
