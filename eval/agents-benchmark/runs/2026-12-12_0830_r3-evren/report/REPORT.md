# Agent benchmark: AI IQ 300, Cline, OpenCode, Roo Code and Continue

[Türkçe](REPORT.tr.md)

Every agent got the same task with the same model, through the same measuring proxy, one after another (a local model on one machine serves one request at a time; running together would make each wait for the others). The agent that starts changes with every task. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.2.0, Cline 3.0.76, Continue 1.5.47, OpenCode 2.4.5, Roo Code 0.1.17. Models: auto (`evren:auto`). Language of the prompts: en. Date: 2026-12-12 14:37.

## Summary

### auto

Task wins (higher score): AI IQ 300 2, Cline 0, OpenCode 3, Roo Code 2, Continue 5, ties 0

|  | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| Mean score (0–100) | 89.3 | 89.2 | **92.9** | 86.3 | 88.9 |
| Fully successful | 11 | **12** | **12** | 11 | 11 |
| All checks pass (quality too) | 11 | **12** | 11 | 11 | 10 |
| Did not finish, work complete | 1 | 0 | 0 | 0 | 1 |
| Not successful | 1 | **0** | **0** | 1 | 1 |
| Success rate | 92% | **100%** | **100%** | 92% | 92% |
| Input tokens | **2,194,338** | 5,404,846 | 2,637,866 | 2,383,522 | 3,283,666 |
| Output tokens | 146,479 | 214,361 | **114,020** | 132,855 | 176,442 |
| Total tokens | **2,340,817** | 5,619,207 | 2,751,886 | 2,516,377 | 3,460,108 |
| Output tokens / s | 43.4 | **51.5** | 48.7 | 51.3 | 47.4 |
| Output tokens / s per request (median) | 50.1 | 59.9 | 54.1 | **63.0** | 58.3 |
| First token (median) | 0.9 s | 0.9 s | 0.9 s | 1.1 s | **0.9 s** |
| Total time | 61.9 min | 77.7 min | **45.1 min** | 59.3 min | 72.4 min |
| Requests | 178 | 227 | 198 | **142** | 219 |
| Tool calls | 181 | 259 | 182 | 137 | 200 |
| Failed tool calls | 13 | 45 | — | — | 42 |
| Failed commands | 11 | 31 | — | — | 22 |
| Task-breaking errors | 1 | **0** | **0** | 1 | 1 |
| Provider errors (HTTP ≥ 400) | 0 | 0 | 0 | 0 | 0 |
| Rate limited (402/429) | 0 | 0 | 0 | 0 | 0 |
| Claimed done, checks fail | 0 | 0 | 0 | 0 | 0 |
| Questions asked | 0 | 0 | 0 | 0 | 0 |
| Tokens per successful task | **212,802** | 468,267 | 229,324 | 228,762 | 314,555 |
| Points per 100K tokens | **45.77** | 19.05 | 40.53 | 41.16 | 30.83 |
| Points per minute | 17.29 | 13.79 | **24.73** | 17.46 | 14.74 |

![score_level](charts/en/score_level.jpg)

![success](charts/en/success.jpg)

![tokens](charts/en/tokens.jpg)

![speed](charts/en/speed.jpg)

![task_score](charts/en/task_score.jpg)

![time](charts/en/time.jpg)

![errors](charts/en/errors.jpg)

![ends](charts/en/ends.jpg)

## Every run

### auto

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Failed commands |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | second | key1 | Finished, all checks | 8/8 | 94.9 | 52,246 | 3,253 | 54.5 | 1.1 min | 8 | 0 | 0 |
| L1 | r_ini_json | Cline | second | key1 | Finished, all checks | 8/8 | 88.9 | 136,371 | 9,422 | 63.9 | 2.7 min | 11 | 2 | 1 |
| L1 | r_ini_json | OpenCode | first | key1 | Finished, all checks | 8/8 | 89.2 | 171,855 | 5,980 | 68.3 | 1.8 min | 19 | 0 | 0 |
| L1 | r_ini_json | Roo Code | second | key1 | Finished, all checks | 8/8 | 96.7 | 53,167 | 2,769 | 80.4 | 44 s | 5 | — | — |
| L1 | r_ini_json | Continue | second | key1 | Finished, all checks | 8/8 | 97.6 | 31,771 | 5,452 | 73.9 | 1.4 min | 9 | 4 | 1 |
| L1 | r_units | AI IQ 300 | second | key1 | Finished, all checks | 29/29 | 94.8 | 100,561 | 8,209 | 79.9 | 1.9 min | 10 | 0 | 0 |
| L1 | r_units | Cline | first | key1 | Finished, all checks | 29/29 | 88.2 | 431,178 | 15,408 | 68.5 | 4.3 min | 21 | 2 | 2 |
| L1 | r_units | OpenCode | second | key1 | Finished, functional checks pass; a quality check fails | 28/29 | 85.0 | 61,514 | 5,969 | 82.0 | 1.4 min | 8 | 0 | 0 |
| L1 | r_units | Roo Code | second | key1 | Finished, all checks | 29/29 | 92.8 | 167,757 | 7,766 | 89.5 | 1.8 min | 13 | — | — |
| L1 | r_units | Continue | second | key1 | Finished, functional checks pass; a quality check fails | 28/29 | 76.0 | 195,492 | 11,121 | 83.3 | 2.6 min | 20 | 4 | 2 |
| L2 | h_java_roman | AI IQ 300 | second | key1 | Finished, all checks | 7/7 | 92.1 | 188,362 | 12,556 | 57.8 | 4.4 min | 14 | 1 | 1 |
| L2 | h_java_roman | Cline | first | key1 | Finished, all checks | 7/7 | 87.9 | 569,107 | 23,782 | 59.6 | 8.5 min | 24 | 5 | 4 |
| L2 | h_java_roman | OpenCode | second | key1 | Finished, all checks | 7/7 | 88.3 | 540,152 | 17,421 | 50.2 | 7.7 min | 32 | — | — |
| L2 | h_java_roman | Roo Code | second | key1 | Finished, all checks | 7/7 | 100.0 | 80,154 | 6,511 | 55.2 | 2.6 min | 7 | — | — |
| L2 | h_java_roman | Continue | second | key1 | Did not finish, but every F and R check passes | 6/7 | 31.4 | 525,579 | 30,934 | 50.1 | 15.0 min | 25 | 0 | 0 |
| L2 | h_js_wordfreq | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 91.0 | 322,602 | 20,492 | 60.5 | 6.2 min | 23 | 1 | 1 |
| L2 | h_js_wordfreq | Cline | second | key1 | Finished, all checks | 13/13 | 88.0 | 942,728 | 28,576 | 60.5 | 8.5 min | 30 | 4 | 2 |
| L2 | h_js_wordfreq | OpenCode | second | key1 | Finished, all checks | 13/13 | 100.0 | 116,158 | 9,460 | 60.7 | 2.9 min | 10 | 1 | 1 |
| L2 | h_js_wordfreq | Roo Code | second | key1 | Finished, all checks | 13/13 | 87.8 | 738,999 | 40,225 | 61.4 | 11.8 min | 28 | — | — |
| L2 | h_js_wordfreq | Continue | second | key1 | Finished, all checks | 13/13 | 88.5 | 657,564 | 29,316 | 62.2 | 8.4 min | 29 | 4 | 2 |
| L2 | h_md_report | AI IQ 300 | second | key1 | Finished, all checks | 7/7 | 97.6 | 68,657 | 5,239 | 54.3 | 1.9 min | 9 | 0 | 0 |
| L2 | h_md_report | Cline | second | key1 | Finished, all checks | 7/7 | 89.9 | 192,576 | 10,628 | 53.2 | 3.6 min | 13 | 3 | 3 |
| L2 | h_md_report | OpenCode | first | key1 | Finished, all checks | 7/7 | 99.7 | 68,831 | 3,315 | 58.9 | 1.2 min | 10 | 1 | 1 |
| L2 | h_md_report | Roo Code | second | key1 | Finished, all checks | 7/7 | 96.4 | 91,836 | 3,915 | 59.2 | 1.4 min | 8 | — | — |
| L2 | h_md_report | Continue | second | key1 | Finished, all checks | 7/7 | 97.5 | 63,806 | 6,452 | 55.1 | 2.2 min | 12 | 4 | 2 |
| L2 | r_rate_limiter | AI IQ 300 | second | key1 | Finished, all checks | 16/16 | 100.0 | 89,071 | 7,420 | 61.5 | 2.2 min | 10 | 2 | 2 |
| L2 | r_rate_limiter | Cline | second | key1 | Finished, all checks | 16/16 | 87.9 | 700,641 | 23,831 | 62.8 | 7.0 min | 24 | 9 | 7 |
| L2 | r_rate_limiter | OpenCode | second | key1 | Finished, all checks | 16/16 | 90.0 | 395,839 | 15,159 | 68.6 | 4.3 min | 24 | 5 | 5 |
| L2 | r_rate_limiter | Roo Code | first | key1 | Finished, all checks | 16/16 | 89.8 | 427,811 | 15,336 | 68.9 | 4.5 min | 19 | — | — |
| L2 | r_rate_limiter | Continue | second | key1 | Finished, all checks | 16/16 | 88.4 | 492,870 | 22,741 | 58.4 | 7.2 min | 29 | 7 | 5 |
| L2 | r_web_eol | AI IQ 300 | second | key1 | Finished, all checks | 4/4 | 93.4 | 60,790 | 1,548 | 56.0 | 35 s | 7 | 0 | 0 |
| L2 | r_web_eol | Cline | second | key1 | Finished, all checks | 4/4 | 88.9 | 128,748 | 4,407 | 74.1 | 1.2 min | 8 | 3 | 0 |
| L2 | r_web_eol | OpenCode | second | key1 | Finished, all checks | 4/4 | 93.2 | 66,109 | 1,098 | 41.2 | 32 s | 5 | 0 | 0 |
| L2 | r_web_eol | Roo Code | second | key1 | Finished, all checks | 4/4 | 90.2 | 98,161 | 3,373 | 87.5 | 56 s | 9 | — | — |
| L2 | r_web_eol | Continue | first | key1 | Finished, all checks | 4/4 | 100.0 | 29,375 | 929 | 52.6 | 24 s | 4 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | second | key1 | Finished, all checks | 10/10 | 91.0 | 386,210 | 21,777 | 31.5 | 12.5 min | 29 | 1 | 1 |
| L3 | h_csv_sqlite | Cline | second | key1 | Finished, all checks | 10/10 | 90.2 | 525,288 | 21,735 | 34.4 | 11.3 min | 21 | 4 | 3 |
| L3 | h_csv_sqlite | OpenCode | first | key1 | Finished, all checks | 10/10 | 93.2 | 475,077 | 14,641 | 49.0 | 5.6 min | 30 | 2 | 2 |
| L3 | h_csv_sqlite | Roo Code | second | key1 | Finished, all checks | 10/10 | 99.2 | 143,981 | 13,127 | 37.6 | 6.6 min | 11 | — | — |
| L3 | h_csv_sqlite | Continue | second | key1 | Finished, all checks | 10/10 | 96.6 | 159,083 | 15,904 | 28.1 | 10.5 min | 21 | 5 | 3 |
| L3 | h_php_register | AI IQ 300 | second | key1 | Did not finish, but every F and R check passes | 13/13 | 38.9 | 575,994 | 38,655 | 35.0 | 20.0 min | 38 | 5 | 3 |
| L3 | h_php_register | Cline | first | key1 | Finished, all checks | 13/13 | 91.9 | 945,415 | 37,124 | 42.7 | 16.0 min | 27 | 3 | 1 |
| L3 | h_php_register | OpenCode | second | key1 | Finished, all checks | 13/13 | 100.0 | 345,390 | 20,142 | 35.3 | 10.1 min | 17 | — | — |
| L3 | h_php_register | Roo Code | second | key1 | Killed processes | 13/13 | 0.0 | 299,052 | 20,430 | 36.7 | 20.0 min | 18 | — | — |
| L3 | h_php_register | Continue | second | key1 | Finished, all checks | 13/13 | 91.7 | 1,004,216 | 33,979 | 37.4 | 16.8 min | 42 | 11 | 4 |
| L3 | h_ts_money | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 93.2 | 127,651 | 10,159 | 40.5 | 4.4 min | 11 | 2 | 2 |
| L3 | h_ts_money | Cline | second | key1 | Finished, all checks | 13/13 | 90.1 | 222,057 | 18,567 | 48.6 | 6.8 min | 12 | 3 | 2 |
| L3 | h_ts_money | OpenCode | second | key1 | Finished, all checks | 13/13 | 92.2 | 146,107 | 10,076 | 35.0 | 5.1 min | 12 | 1 | 1 |
| L3 | h_ts_money | Roo Code | second | key1 | Finished, all checks | 13/13 | 92.9 | 95,160 | 11,605 | 36.1 | 5.9 min | 8 | — | — |
| L3 | h_ts_money | Continue | second | key1 | Finished, all checks | 13/13 | 99.6 | 32,863 | 10,813 | 40.1 | 4.7 min | 8 | 1 | 1 |
| L3 | r_office_docs | AI IQ 300 | second | key1 | Finished, all checks | 9/9 | 88.5 | 139,353 | 9,275 | 39.8 | 4.2 min | 10 | 0 | 0 |
| L3 | r_office_docs | Cline | second | key1 | Finished, all checks | 9/9 | 90.8 | 93,444 | 6,099 | 52.0 | 2.2 min | 9 | 0 | 0 |
| L3 | r_office_docs | OpenCode | second | key1 | Finished, all checks | 9/9 | 91.7 | 108,943 | 3,901 | 49.0 | 1.6 min | 14 | 1 | 1 |
| L3 | r_office_docs | Roo Code | second | key1 | Finished, all checks | 9/9 | 93.3 | 89,843 | 2,987 | 50.4 | 1.3 min | 8 | — | — |
| L3 | r_office_docs | Continue | first | key1 | Finished, all checks | 9/9 | 99.7 | 27,801 | 2,903 | 43.6 | 1.3 min | 7 | 1 | 1 |
| L3 | r_split_module | AI IQ 300 | second | key1 | Finished, all checks | 8/8 | 96.0 | 82,841 | 7,896 | 58.5 | 2.6 min | 9 | 1 | 1 |
| L3 | r_split_module | Cline | second | key1 | Finished, all checks | 8/8 | 87.9 | 517,293 | 14,782 | 52.4 | 5.6 min | 27 | 7 | 6 |
| L3 | r_split_module | OpenCode | second | key1 | Finished, all checks | 8/8 | 92.9 | 141,891 | 6,858 | 49.3 | 2.9 min | 17 | 0 | 0 |
| L3 | r_split_module | Roo Code | first | key1 | Finished, all checks | 8/8 | 96.8 | 97,601 | 4,811 | 58.9 | 1.8 min | 8 | — | — |
| L3 | r_split_module | Continue | second | key1 | Finished, all checks | 8/8 | 99.9 | 63,246 | 5,898 | 64.2 | 1.9 min | 13 | 1 | 1 |

#### Run details

- **L1 r_ini_json · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L1 r_ini_json · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 r_ini_json · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L1 r_ini_json · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L1 r_ini_json · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L1 r_units · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 r_units · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L1 r_units · OpenCode** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.7 s
- **L1 r_units · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L1 r_units · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.6 s
- **L2 h_java_roman · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 h_java_roman · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 h_java_roman · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 h_java_roman · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 h_java_roman · Continue** — Did not finish, but every F and R check passes; Failed checks: `one source file`; First token (median): 1.0 s
- **L2 h_js_wordfreq · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 h_js_wordfreq · Cline** — Finished, all checks; Failed checks: none; error: `{'name': 'Error', 'message': '1 tool call(s) failed: [edit] {"error":"Tool call edit was rejected before execution: AI_NoSuchToolError: Model tried to call unavailable tool \'edit\'. Available tools:`; First token (median): 1.1 s
- **L2 h_js_wordfreq · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 h_js_wordfreq · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 h_js_wordfreq · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 h_md_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 h_md_report · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 h_md_report · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L2 h_md_report · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 h_md_report · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 r_rate_limiter · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 r_rate_limiter · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 r_rate_limiter · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 r_rate_limiter · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 r_rate_limiter · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 r_web_eol · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 r_web_eol · Cline** — Finished, all checks; Failed checks: none; error: `{'name': 'Error', 'message': '3 tool call(s) failed: [fetch_web_content] {"error":"✖ Invalid input: expected array, received undefined\\n  → at requests"}; [fetch_web_content] {"error":"✖ Invalid inpu`; First token (median): 0.9 s
- **L2 r_web_eol · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 r_web_eol · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 r_web_eol · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L3 h_csv_sqlite · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L3 h_csv_sqlite · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.4 s
- **L3 h_csv_sqlite · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 h_csv_sqlite · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.5 s
- **L3 h_csv_sqlite · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.7 s
- **L3 h_php_register · AI IQ 300** — Did not finish, but every F and R check passes; Failed checks: none; First token (median): 1.6 s
- **L3 h_php_register · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.4 s
- **L3 h_php_register · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.4 s
- **L3 h_php_register · Roo Code** — Killed processes; Failed checks: none; error: `Command execution timed out after 300 seconds; Command execution timed out after 300 seconds`; First token (median): 1.4 s
- **L3 h_php_register · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L3 h_ts_money · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 h_ts_money · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 h_ts_money · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L3 h_ts_money · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L3 h_ts_money · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 r_office_docs · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L3 r_office_docs · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 r_office_docs · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 r_office_docs · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 r_office_docs · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L3 r_split_module · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L3 r_split_module · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L3 r_split_module · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L3 r_split_module · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 r_split_module · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.7 s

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
- **All checks pass (quality too)** = every check passed, the quality checks (ruff, console errors) too.
- **Did not finish, work complete** = the run ended without finishing (provider error, time limit, crash), yet every functional and requirement check passes: the work was done, the ending was not.
- **—** in the failed tool call / command rows = not measured: the agent's CLI does not report whether a command failed (Roo Code gives no exit code), so no count is shown instead of a false 0.
