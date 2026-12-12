# Agent benchmark: AI IQ 300 vs Cline

[Türkçe](REPORT.tr.md)

Every agent got the same task with the same model, through the same measuring proxy, one after another (a local model on one machine serves one request at a time; running together would make each wait for the others). The agent that starts changes with every task. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.2.0, Cline 3.0.76. Models: agb-cyber-coder-uncensored-32k (`ollama:agb-cyber-coder-uncensored-32k`). Language of the prompts: en. Date: 2026-12-10 21:38.

## Summary

### agb-cyber-coder-uncensored-32k

Task wins (higher score): AI IQ 300 8, Cline 0, ties 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Mean score (0–100) | **99.6** | 79.4 |
| Fully successful | **8** | 7 |
| Not successful | **0** | 1 |
| Success rate | **100%** | 88% |
| Input tokens | **114,069** | 437,642 |
| Output tokens | 10,611 | **10,226** |
| Total tokens | **124,680** | 447,868 |
| Output tokens / s | **15.7** | 15.0 |
| Output tokens / s per request (median) | **17.7** | 15.4 |
| First token (median) | 14.7 s | **7.4 s** |
| Total time | **19.5 min** | 23.4 min |
| Requests | **30** | 59 |
| Tool calls | 34 | 54 |
| Failed tool calls | **2** | 8 |
| Failed commands | **1** | 8 |
| Task-breaking errors | 0 | 0 |
| Provider errors (HTTP ≥ 400) | 0 | 0 |
| Rate limited (402/429) | 0 | 0 |
| Claimed done, checks fail | **0** | 1 |
| Questions asked | 0 | 0 |
| Tokens per successful task | **15,585** | 63,981 |
| Points per 100K tokens | **639.16** | 141.82 |
| Points per minute | **40.91** | 27.19 |

![score_level](charts/en/score_level.jpg)

![success](charts/en/success.jpg)

![tokens](charts/en/tokens.jpg)

![speed](charts/en/speed.jpg)

![task_score](charts/en/task_score.jpg)

![time](charts/en/time.jpg)

![errors](charts/en/errors.jpg)

![ends](charts/en/ends.jpg)

## Every run

### agb-cyber-coder-uncensored-32k

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Failed commands |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | s_add_function | AI IQ 300 | first | local | Finished, all checks | 13/13 | 100.0 | 19,374 | 485 | 17.1 | 2.7 min | 5 | 1 | 1 |
| L1 | s_add_function | Cline | second | local | Finished, all checks | 13/13 | 93.2 | 33,567 | 893 | 15.2 | 2.1 min | 5 | 0 | 0 |
| L1 | s_csv_sum | AI IQ 300 | second | local | Finished, all checks | 5/5 | 100.0 | 19,125 | 359 | 18.1 | 1.1 min | 5 | 0 | 0 |
| L1 | s_csv_sum | Cline | first | local | Finished, all checks | 5/5 | 90.5 | 41,392 | 1,614 | 15.3 | 2.9 min | 6 | 1 | 1 |
| L1 | s_fix_syntax | AI IQ 300 | second | local | Finished, all checks | 4/4 | 100.0 | 18,608 | 352 | 17.0 | 1.1 min | 5 | 1 | 0 |
| L1 | s_fix_syntax | Cline | first | local | Finished, all checks | 4/4 | 92.9 | 33,356 | 709 | 15.5 | 1.7 min | 5 | 0 | 0 |
| L1 | s_hello | AI IQ 300 | second | local | Finished, all checks | 3/3 | 100.0 | 6,783 | 75 | 18.3 | 1.4 min | 2 | 0 | 0 |
| L1 | s_hello | Cline | first | local | Finished, all checks | 3/3 | 90.1 | 19,021 | 250 | 15.5 | 3.0 min | 3 | 0 | 0 |
| L1 | s_json_config | AI IQ 300 | second | local | Finished, all checks | 6/6 | 100.0 | 10,459 | 174 | 18.4 | 47 s | 3 | 0 | 0 |
| L1 | s_json_config | Cline | first | local | Finished, all checks | 6/6 | 88.3 | 47,687 | 701 | 15.8 | 1.8 min | 7 | 1 | 1 |
| L1 | s_readme | AI IQ 300 | first | local | Finished, all checks | 5/5 | 100.0 | 10,693 | 187 | 18.0 | 48 s | 3 | 0 | 0 |
| L1 | s_readme | Cline | second | local | Finished, all checks | 5/5 | 88.5 | 47,057 | 686 | 15.6 | 1.7 min | 7 | 0 | 0 |
| L1 | s_rename | AI IQ 300 | first | local | Finished, all checks | 6/6 | 96.9 | 18,542 | 8,799 | 15.4 | 10.7 min | 4 | 0 | 0 |
| L1 | s_rename | Cline | second | local | Finished, all checks | 6/6 | 91.7 | 159,172 | 3,084 | 14.4 | 6.6 min | 18 | 3 | 3 |
| L1 | s_word_count | AI IQ 300 | first | local | Finished, all checks | 4/4 | 100.0 | 10,485 | 180 | 17.5 | 48 s | 3 | 0 | 0 |
| L1 | s_word_count | Cline | second | local | Claimed done, checks fail | 1/4 | 0.0 | 56,390 | 2,289 | 15.0 | 3.7 min | 8 | 3 | 3 |

#### Run details

- **L1 s_add_function · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 15.9 s
- **L1 s_add_function · Cline** — Finished, all checks; Failed checks: none; First token (median): 11.3 s
- **L1 s_csv_sum · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 3.9 s
- **L1 s_csv_sum · Cline** — Finished, all checks; Failed checks: none; First token (median): 8.3 s
- **L1 s_fix_syntax · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 4.7 s
- **L1 s_fix_syntax · Cline** — Finished, all checks; Failed checks: none; First token (median): 6.5 s
- **L1 s_hello · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 40.5 s
- **L1 s_hello · Cline** — Finished, all checks; Failed checks: none; First token (median): 5.1 s
- **L1 s_json_config · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 15.2 s
- **L1 s_json_config · Cline** — Finished, all checks; Failed checks: none; First token (median): 8.0 s
- **L1 s_readme · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 14.3 s
- **L1 s_readme · Cline** — Finished, all checks; Failed checks: none; First token (median): 6.2 s
- **L1 s_rename · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 14.2 s
- **L1 s_rename · Cline** — Finished, all checks; Failed checks: none; First token (median): 7.9 s
- **L1 s_word_count · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 15.7 s
- **L1 s_word_count · Cline** — Claimed done, checks fail; Failed checks: `counts.json is a JSON object`, `words = 42`, `lines = 7`; First token (median): 6.9 s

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
