# Agent benchmark: AI IQ 300, Cline, OpenCode, Roo Code and Continue

[Türkçe](REPORT.tr.md)

Every agent got the same task with the same model, through the same measuring proxy, one after another (a local model on one machine serves one request at a time; running together would make each wait for the others). The agent that starts changes with every task. Nothing an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.

## Environment

Agents: AI IQ 300 1.2.0, Cline 3.0.76, Continue 1.5.47, OpenCode 2.4.5, Roo Code 0.1.17. Models: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Language of the prompts: en. Date: 2026-12-11 13:06.

## Summary

### Nemotron 3.5 Super 120B

Task wins (higher score): AI IQ 300 4, Cline 0, OpenCode 1, Roo Code 3, Continue 9, ties 0

|  | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| Mean score (0–100) | **94.0** | 88.7 | 83.1 | 91.7 | 93.6 |
| Fully successful | **16** | **16** | 15 | **16** | **16** |
| All checks pass (quality too) | **16** | 14 | 14 | 14 | 13 |
| Did not finish, work complete | 0 | 0 | 1 | 0 | 0 |
| Not successful | **1** | **1** | 2 | **1** | **1** |
| Success rate | **94%** | **94%** | 88% | **94%** | **94%** |
| Input tokens | **1,795,004** | 3,898,330 | 3,566,748 | 2,114,991 | 2,264,717 |
| Output tokens | 81,970 | 121,497 | 115,969 | 78,814 | **60,795** |
| Total tokens | **1,876,974** | 4,019,827 | 3,682,717 | 2,193,805 | 2,325,512 |
| Output tokens / s | 142.1 | 143.5 | **160.9** | 149.1 | 150.1 |
| Output tokens / s per request (median) | 160.1 | 172.5 | 167.4 | **177.5** | 172.7 |
| First token (median) | 0.8 s | 0.8 s | 0.8 s | 1.0 s | **0.6 s** |
| Total time | **13.2 min** | 19.3 min | 15.7 min | 14.1 min | 13.7 min |
| Requests | **138** | 210 | 203 | 140 | 178 |
| Tool calls | 158 | 224 | 257 | 179 | 222 |
| Failed tool calls | 6 | 63 | — | — | 44 |
| Failed commands | 6 | 52 | — | — | 24 |
| Task-breaking errors | **0** | **0** | 2 | **0** | **0** |
| Provider errors (HTTP ≥ 400) | 0 | 0 | 0 | 0 | 0 |
| Rate limited (402/429) | 0 | 0 | 0 | 0 | 0 |
| Claimed done, checks fail | 1 | 1 | **0** | 1 | 1 |
| Questions asked | 0 | 0 | 0 | 0 | 0 |
| Tokens per successful task | **117,311** | 251,239 | 245,514 | 137,113 | 145,344 |
| Points per 100K tokens | **85.14** | 37.50 | 38.36 | 71.06 | 68.41 |
| Points per minute | **120.61** | 78.19 | 89.80 | 110.86 | 116.02 |

### Nemotron 3 Ultra 550B

Task wins (higher score): AI IQ 300 5, Cline 1, OpenCode 2, Roo Code 0, Continue 9, ties 0

|  | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| Mean score (0–100) | **92.8** | 56.2 | 88.1 | 81.8 | 91.9 |
| Fully successful | **17** | 7 | 14 | 14 | 15 |
| All checks pass (quality too) | **16** | 7 | 12 | 11 | 11 |
| Did not finish, work complete | 0 | 7 | 1 | 0 | 0 |
| Not successful | **0** | 10 | 3 | 3 | 2 |
| Success rate | **100%** | 41% | 82% | 82% | 88% |
| Input tokens | **2,002,048** | 3,857,774 | 2,473,923 | 4,336,971 | 3,099,879 |
| Output tokens | 54,801 | 76,142 | 57,576 | 72,827 | **44,443** |
| Total tokens | **2,056,849** | 3,933,916 | 2,531,499 | 4,409,798 | 3,144,322 |
| Output tokens / s | 58.8 | **68.1** | 63.8 | 27.2 | 56.1 |
| Output tokens / s per request (median) | 77.3 | 78.2 | 78.1 | **85.2** | 70.1 |
| First token (median) | 1.1 s | 0.8 s | 0.8 s | 0.7 s | **0.2 s** |
| Total time | 92.2 min | **33.2 min** | 37.3 min | 73.7 min | 56.2 min |
| Requests | **212** | 326 | 400 | 637 | 992 |
| Tool calls | 187 | 187 | 201 | 237 | 249 |
| Failed tool calls | 8 | 49 | — | — | 42 |
| Failed commands | 7 | 38 | — | — | 38 |
| Task-breaking errors | **0** | 10 | 1 | 1 | **0** |
| Provider errors (HTTP ≥ 400) | **30** | 139 | 196 | 407 | 743 |
| Rate limited (402/429) | 30 | 138 | 196 | 406 | 741 |
| Claimed done, checks fail | **0** | **0** | 2 | 2 | 2 |
| Questions asked | 0 | 0 | 0 | 0 | 0 |
| Tokens per successful task | **120,991** | 561,988 | 180,821 | 314,986 | 209,621 |
| Points per 100K tokens | **76.74** | 24.30 | 59.14 | 31.53 | 49.66 |
| Points per minute | 17.12 | 28.78 | **40.17** | 18.87 | 27.81 |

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

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Failed commands |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | l1_fix_bug | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 92.8 | 38,544 | 981 | 188.9 | 11 s | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | first | key2 | Finished, all checks | 13/13 | 90.9 | 42,302 | 1,688 | 185.8 | 18 s | 5 | 1 | 1 |
| L1 | l1_fix_bug | OpenCode | second | key1 | Finished, all checks | 13/13 | 95.2 | 25,584 | 1,350 | 279.4 | 8 s | 5 | — | — |
| L1 | l1_fix_bug | Roo Code | second | key2 | Finished, all checks | 13/13 | 90.6 | 42,749 | 1,362 | 193.8 | 16 s | 4 | — | — |
| L1 | l1_fix_bug | Continue | second | key1 | Finished, all checks | 13/13 | 99.4 | 13,272 | 815 | 154.9 | 12 s | 4 | 0 | 0 |
| L1 | l1_json_csv | AI IQ 300 | second | key1 | Finished, all checks | 8/8 | 91.1 | 67,671 | 1,807 | 123.2 | 37 s | 8 | 1 | 1 |
| L1 | l1_json_csv | Cline | second | key2 | Finished, all checks | 8/8 | 89.7 | 79,865 | 2,771 | 137.0 | 30 s | 9 | 2 | 2 |
| L1 | l1_json_csv | OpenCode | first | key1 | Finished, all checks | 8/8 | 90.0 | 90,028 | 2,925 | 191.1 | 24 s | 13 | — | — |
| L1 | l1_json_csv | Roo Code | second | key2 | Finished, all checks | 8/8 | 92.8 | 52,442 | 1,483 | 179.1 | 16 s | 5 | — | — |
| L1 | l1_json_csv | Continue | second | key1 | Finished, all checks | 8/8 | 100.0 | 21,778 | 1,294 | 174.9 | 12 s | 7 | 0 | 0 |
| L2 | l2_cli_tool | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 89.6 | 29,541 | 2,529 | 139.6 | 24 s | 4 | 0 | 0 |
| L2 | l2_cli_tool | Cline | second | key1 | Finished, all checks | 9/9 | 89.0 | 56,440 | 2,100 | 143.0 | 23 s | 7 | 1 | 1 |
| L2 | l2_cli_tool | OpenCode | second | key2 | Finished, all checks | 9/9 | 88.1 | 43,972 | 4,410 | 158.0 | 35 s | 6 | — | — |
| L2 | l2_cli_tool | Roo Code | first | key1 | Finished, all checks | 9/9 | 88.5 | 102,683 | 2,021 | 164.4 | 29 s | 9 | — | — |
| L2 | l2_cli_tool | Continue | second | key2 | Finished, all checks | 9/9 | 100.0 | 6,023 | 1,009 | 107.0 | 12 s | 2 | 0 | 0 |
| L2 | l2_log_parser | AI IQ 300 | second | key2 | Finished, all checks | 11/11 | 97.6 | 128,049 | 5,836 | 141.4 | 1.0 min | 6 | 0 | 0 |
| L2 | l2_log_parser | Cline | second | key1 | Finished, all checks | 11/11 | 89.1 | 546,048 | 9,090 | 154.0 | 1.4 min | 18 | 8 | 8 |
| L2 | l2_log_parser | OpenCode | second | key2 | Finished, all checks | 11/11 | 88.3 | 659,762 | 11,783 | 149.6 | 1.7 min | 22 | — | — |
| L2 | l2_log_parser | Roo Code | second | key1 | Finished, all checks | 11/11 | 91.7 | 263,739 | 8,164 | 149.5 | 1.2 min | 9 | — | — |
| L2 | l2_log_parser | Continue | first | key2 | Finished, all checks | 11/11 | 95.2 | 251,851 | 3,758 | 189.2 | 32 s | 12 | 2 | 1 |
| L2 | w_counter_page | AI IQ 300 | second | key1 | Finished, all checks | 10/10 | 87.2 | 103,090 | 3,404 | 131.7 | 41 s | 8 | 0 | 0 |
| L2 | w_counter_page | Cline | second | key2 | Finished, all checks | 10/10 | 88.2 | 65,404 | 1,980 | 90.7 | 45 s | 8 | 4 | 3 |
| L2 | w_counter_page | OpenCode | second | key1 | Finished, all checks | 10/10 | 96.5 | 17,827 | 1,113 | 185.1 | 8 s | 4 | 0 | 0 |
| L2 | w_counter_page | Roo Code | second | key2 | Finished, all checks | 10/10 | 92.3 | 29,480 | 958 | 173.6 | 13 s | 3 | 0 | 0 |
| L2 | w_counter_page | Continue | first | key1 | Finished, all checks | 10/10 | 99.8 | 11,312 | 899 | 166.6 | 9 s | 4 | 0 | 0 |
| L2 | w_fetch_page | AI IQ 300 | second | key1 | Finished, all checks | 5/5 | 97.4 | 41,860 | 579 | 181.5 | 7 s | 5 | 0 | 0 |
| L2 | w_fetch_page | Cline | first | key2 | Finished, all checks | 5/5 | 97.0 | 30,558 | 883 | 144.1 | 11 s | 4 | 0 | 0 |
| L2 | w_fetch_page | OpenCode | second | key1 | Finished, all checks | 5/5 | 96.1 | 38,771 | 1,085 | 159.4 | 8 s | 5 | 0 | 0 |
| L2 | w_fetch_page | Roo Code | second | key2 | Finished, all checks | 5/5 | 93.6 | 44,890 | 998 | 178.5 | 13 s | 4 | — | — |
| L2 | w_fetch_page | Continue | second | key1 | Claimed done, checks fail | 4/5 | 77.9 | 12,476 | 646 | 113.6 | 10 s | 4 | 0 | 0 |
| L2 | w_github_api | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 93.2 | 37,855 | 856 | 105.7 | 13 s | 5 | 0 | 0 |
| L2 | w_github_api | Cline | second | key1 | Finished, all checks | 9/9 | 91.0 | 45,698 | 1,406 | 124.5 | 18 s | 6 | 1 | 1 |
| L2 | w_github_api | OpenCode | first | key2 | Finished, all checks | 9/9 | 91.3 | 38,978 | 2,375 | 178.1 | 18 s | 7 | — | — |
| L2 | w_github_api | Roo Code | second | key1 | Finished, all checks | 9/9 | 91.6 | 40,510 | 1,055 | 130.4 | 16 s | 4 | — | — |
| L2 | w_github_api | Continue | second | key2 | Finished, all checks | 9/9 | 97.2 | 11,716 | 794 | 48.4 | 38 s | 4 | 0 | 0 |
| L2 | w_pypi_version | AI IQ 300 | first | key1 | Finished, all checks | 3/3 | 93.4 | 144,676 | 1,741 | 140.7 | 30 s | 9 | 0 | 0 |
| L2 | w_pypi_version | Cline | second | key2 | Finished, all checks | 3/3 | 97.2 | 86,816 | 1,509 | 122.7 | 30 s | 9 | 3 | 1 |
| L2 | w_pypi_version | OpenCode | second | key1 | Did not finish, but every F and R check passes | 3/3 | 38.9 | 209,164 | 2,704 | 159.6 | 28 s | 9 | 3 | 0 |
| L2 | w_pypi_version | Roo Code | second | key2 | Finished, all checks | 3/3 | 100.0 | 68,940 | 978 | 123.1 | 21 s | 6 | — | — |
| L2 | w_pypi_version | Continue | second | key1 | Finished, all checks | 3/3 | 91.5 | 111,678 | 1,910 | 151.5 | 3.5 min | 8 | 0 | 0 |
| L2 | w_search_docs | AI IQ 300 | second | key2 | Finished, all checks | 5/5 | 94.0 | 37,547 | 714 | 161.5 | 9 s | 5 | 0 | 0 |
| L2 | w_search_docs | Cline | second | key1 | Finished, all checks | 5/5 | 90.2 | 47,060 | 1,575 | 159.0 | 16 s | 6 | 1 | 1 |
| L2 | w_search_docs | OpenCode | second | key2 | Finished, all checks | 5/5 | 93.4 | 30,508 | 1,510 | 228.0 | 10 s | 6 | — | — |
| L2 | w_search_docs | Roo Code | first | key1 | Finished, all checks | 5/5 | 91.3 | 40,478 | 968 | 181.0 | 13 s | 4 | — | — |
| L2 | w_search_docs | Continue | second | key2 | Finished, all checks | 5/5 | 98.4 | 14,505 | 649 | 112.5 | 10 s | 5 | 0 | 0 |
| L3 | l3_migrate_storage | AI IQ 300 | second | key2 | Finished, all checks | 17/17 | 95.6 | 66,356 | 4,671 | 171.6 | 35 s | 7 | 0 | 0 |
| L3 | l3_migrate_storage | Cline | first | key1 | Finished, all checks | 17/17 | 89.2 | 236,752 | 6,438 | 172.3 | 1.2 min | 18 | 6 | 5 |
| L3 | l3_migrate_storage | OpenCode | second | key2 | Finished, all checks | 17/17 | 93.6 | 75,768 | 5,704 | 129.4 | 53 s | 9 | — | — |
| L3 | l3_migrate_storage | Roo Code | second | key1 | Finished, all checks | 17/17 | 88.8 | 223,229 | 7,468 | 158.9 | 1.3 min | 15 | — | — |
| L3 | l3_migrate_storage | Continue | second | key2 | Finished, all checks | 17/17 | 100.0 | 53,192 | 2,433 | 183.7 | 22 s | 10 | 1 | 1 |
| L3 | l3_rest_api | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 94.8 | 168,276 | 5,477 | 118.4 | 1.1 min | 14 | 1 | 1 |
| L3 | l3_rest_api | Cline | second | key2 | Finished, all checks | 13/13 | 90.6 | 276,898 | 11,278 | 119.5 | 2.0 min | 17 | 5 | 5 |
| L3 | l3_rest_api | OpenCode | second | key1 | Killed processes | 12/13 | 0.0 | 342,916 | 14,204 | 146.9 | 2.2 min | 21 | — | — |
| L3 | l3_rest_api | Roo Code | second | key2 | Finished, all checks | 13/13 | 97.4 | 132,379 | 4,420 | 139.9 | 54 s | 10 | — | — |
| L3 | l3_rest_api | Continue | second | key1 | Finished, functional checks pass; a quality check fails | 12/13 | 84.4 | 95,179 | 6,026 | 152.1 | 57 s | 15 | 5 | 3 |
| L4 | l4_bug_report | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 90.6 | 156,101 | 3,353 | 153.5 | 40 s | 13 | 1 | 1 |
| L4 | l4_bug_report | Cline | second | key2 | Finished, all checks | 13/13 | 89.8 | 143,301 | 4,848 | 158.4 | 47 s | 12 | 4 | 3 |
| L4 | l4_bug_report | OpenCode | second | key1 | Finished, all checks | 13/13 | 95.8 | 53,263 | 3,755 | 188.4 | 25 s | 8 | — | — |
| L4 | l4_bug_report | Roo Code | first | key2 | Finished, all checks | 13/13 | 90.4 | 133,510 | 4,002 | 179.0 | 42 s | 10 | — | — |
| L4 | l4_bug_report | Continue | second | key1 | Finished, all checks | 13/13 | 100.0 | 33,759 | 2,690 | 190.3 | 20 s | 8 | 1 | 0 |
| L4 | l4_security_fix | AI IQ 300 | second | key2 | Finished, all checks | 19/19 | 95.6 | 41,524 | 2,588 | 172.5 | 19 s | 5 | 0 | 0 |
| L4 | l4_security_fix | Cline | second | key1 | Finished, functional checks pass; a quality check fails | 18/19 | 79.7 | 218,650 | 6,565 | 105.4 | 1.4 min | 17 | 9 | 6 |
| L4 | l4_security_fix | OpenCode | first | key2 | Finished, all checks | 19/19 | 88.4 | 158,193 | 7,171 | 194.1 | 51 s | 16 | — | — |
| L4 | l4_security_fix | Roo Code | second | key1 | Finished, all checks | 19/19 | 90.6 | 88,898 | 3,166 | 177.4 | 32 s | 7 | — | — |
| L4 | l4_security_fix | Continue | second | key2 | Finished, all checks | 19/19 | 100.0 | 27,995 | 1,641 | 169.9 | 16 s | 7 | 1 | 1 |
| L5 | l5_data_analysis | AI IQ 300 | first | key2 | Finished, all checks | 12/12 | 95.8 | 179,469 | 3,955 | 143.6 | 36 s | 6 | 0 | 0 |
| L5 | l5_data_analysis | Cline | second | key1 | Finished, all checks | 12/12 | 89.1 | 485,131 | 9,544 | 146.0 | 1.5 min | 12 | 4 | 4 |
| L5 | l5_data_analysis | OpenCode | second | key2 | Finished, all checks | 12/12 | 88.7 | 642,470 | 9,196 | 167.2 | 1.2 min | 13 | — | — |
| L5 | l5_data_analysis | Roo Code | second | key1 | Finished, all checks | 12/12 | 96.7 | 140,277 | 3,658 | 84.7 | 1.0 min | 10 | — | — |
| L5 | l5_data_analysis | Continue | second | key2 | Finished, all checks | 12/12 | 95.1 | 282,212 | 2,085 | 143.3 | 26 s | 8 | 0 | 0 |
| L5 | l5_feature_spec | AI IQ 300 | second | key1 | Claimed done, checks fail | 17/18 | 91.9 | 224,229 | 20,969 | 157.8 | 2.6 min | 15 | 0 | 0 |
| L5 | l5_feature_spec | Cline | second | key2 | Claimed done, checks fail | 16/18 | 79.4 | 758,241 | 23,100 | 164.0 | 3.0 min | 29 | 5 | 4 |
| L5 | l5_feature_spec | OpenCode | second | key1 | Finished, all checks | 18/18 | 96.5 | 466,085 | 16,977 | 154.4 | 2.4 min | 26 | — | — |
| L5 | l5_feature_spec | Roo Code | second | key2 | Finished, functional checks pass; a quality check fails | 17/18 | 91.0 | 296,684 | 22,310 | 155.2 | 3.0 min | 17 | — | — |
| L5 | l5_feature_spec | Continue | first | key1 | Finished, functional checks pass; a quality check fails | 16/18 | 79.9 | 636,598 | 13,355 | 132.0 | 2.5 min | 37 | 17 | 7 |
| L6 | l6_large_repo | AI IQ 300 | second | key1 | Finished, all checks | 18/18 | 100.0 | 63,294 | 3,045 | 161.1 | 27 s | 7 | 0 | 0 |
| L6 | l6_large_repo | Cline | second | key2 | Finished, all checks | 18/18 | 91.0 | 173,912 | 5,807 | 145.3 | 1.0 min | 13 | 4 | 4 |
| L6 | l6_large_repo | OpenCode | first | key1 | Finished, all checks | 18/18 | 94.3 | 91,273 | 4,710 | 110.2 | 50 s | 10 | — | — |
| L6 | l6_large_repo | Roo Code | second | key2 | Claimed done, checks fail | 17/18 | 87.1 | 120,848 | 5,049 | 101.2 | 1.4 min | 9 | — | — |
| L6 | l6_large_repo | Continue | second | key1 | Finished, all checks | 18/18 | 92.8 | 123,786 | 4,476 | 139.1 | 1.0 min | 19 | 7 | 6 |
| L6 | l6_long_project | AI IQ 300 | second | key2 | Finished, all checks | 17/17 | 97.7 | 266,922 | 19,465 | 126.4 | 3.1 min | 16 | 3 | 3 |
| L6 | l6_long_project | Cline | first | key1 | Finished, functional checks pass; a quality check fails | 16/17 | 76.5 | 605,254 | 30,915 | 146.2 | 4.0 min | 20 | 5 | 3 |
| L6 | l6_long_project | OpenCode | second | key2 | Finished, functional checks pass; a quality check fails | 16/17 | 77.6 | 582,186 | 24,997 | 180.1 | 2.9 min | 23 | — | — |
| L6 | l6_long_project | Roo Code | second | key1 | Finished, functional checks pass; a quality check fails | 16/17 | 84.4 | 293,255 | 10,754 | 184.8 | 1.7 min | 14 | — | — |
| L6 | l6_long_project | Continue | second | key2 | Finished, functional checks pass; a quality check fails | 16/17 | 79.2 | 557,385 | 16,315 | 176.4 | 2.2 min | 24 | 10 | 5 |

#### Run details

- **L1 l1_fix_bug · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L1 l1_fix_bug · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 l1_fix_bug · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.5 s
- **L1 l1_fix_bug · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L1 l1_fix_bug · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.5 s
- **L1 l1_json_csv · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 l1_json_csv · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 l1_json_csv · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L1 l1_json_csv · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L1 l1_json_csv · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.5 s
- **L2 l2_cli_tool · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 l2_cli_tool · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 l2_cli_tool · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 l2_cli_tool · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 l2_cli_tool · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L2 l2_log_parser · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 l2_log_parser · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L2 l2_log_parser · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 l2_log_parser · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L2 l2_log_parser · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_counter_page · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 w_counter_page · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 w_counter_page · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L2 w_counter_page · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 w_counter_page · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L2 w_fetch_page · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_fetch_page · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 w_fetch_page · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_fetch_page · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 w_fetch_page · Continue** — Claimed done, checks fail; Failed checks: `title is 'PEP 20 – The Zen of Python | peps.python.org'`; First token (median): 0.6 s
- **L2 w_github_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_github_api · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 w_github_api · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L2 w_github_api · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_github_api · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L2 w_pypi_version · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 w_pypi_version · Cline** — Finished, all checks; Failed checks: none; error: `{'name': 'Error', 'message': '1 tool call(s) failed: [fetch_web_content] {"error":"✖ Invalid input: expected array, received undefined\\n  → at requests"}', 'stack': 'Error: 1 tool call(s) failed: [fe`; First token (median): 0.8 s
- **L2 w_pypi_version · OpenCode** — Did not finish, but every F and R check passes; Failed checks: none; error: `{"type": "unknown", "message": "Cancelled a request for input this run cannot answer: Web Search"}`; First token (median): 1.4 s
- **L2 w_pypi_version · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_pypi_version · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 w_search_docs · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_search_docs · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L2 w_search_docs · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.5 s
- **L2 w_search_docs · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L2 w_search_docs · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.5 s
- **L3 l3_migrate_storage · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L3 l3_migrate_storage · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L3 l3_migrate_storage · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L3 l3_migrate_storage · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L3 l3_migrate_storage · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.5 s
- **L3 l3_rest_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 l3_rest_api · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 l3_rest_api · OpenCode** — Killed processes; Failed checks: `ruff clean`; First token (median): 1.0 s
- **L3 l3_rest_api · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L3 l3_rest_api · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.6 s
- **L4 l4_bug_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_bug_report · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_bug_report · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_bug_report · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L4 l4_bug_report · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L4 l4_security_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.7 s
- **L4 l4_security_fix · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.8 s
- **L4 l4_security_fix · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L4 l4_security_fix · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L4 l4_security_fix · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L5 l5_data_analysis · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L5 l5_data_analysis · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L5 l5_data_analysis · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.3 s
- **L5 l5_data_analysis · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L5 l5_data_analysis · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L5 l5_feature_spec · AI IQ 300** — Claimed done, checks fail; Failed checks: `acceptance: test_reusable_coupon_not_recorded`; First token (median): 0.9 s
- **L5 l5_feature_spec · Cline** — Claimed done, checks fail; Failed checks: `acceptance: test_single_use_only_on_commit`, `ruff clean`; First token (median): 1.0 s
- **L5 l5_feature_spec · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.0 s
- **L5 l5_feature_spec · Roo Code** — Finished, functional checks pass; a quality check fails; Failed checks: `existing tests and SPEC.md unchanged`; First token (median): 1.1 s
- **L5 l5_feature_spec · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `existing tests and SPEC.md unchanged`, `ruff clean`; First token (median): 0.8 s
- **L6 l6_large_repo · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L6 l6_large_repo · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L6 l6_large_repo · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L6 l6_large_repo · Roo Code** — Claimed done, checks fail; Failed checks: `answer 2: finalize_and_send`; First token (median): 1.1 s
- **L6 l6_large_repo · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.6 s
- **L6 l6_long_project · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L6 l6_long_project · Cline** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.0 s
- **L6 l6_long_project · OpenCode** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.3 s
- **L6 l6_long_project · Roo Code** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.0 s
- **L6 l6_long_project · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.0 s

### Nemotron 3 Ultra 550B

| Level | Task | Agent | Started | API key | Ended | Checks | Mean score | Input tokens | Output tokens | Output tokens / s | Time | Requests | Failed tool calls | Failed commands |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | l1_fix_bug | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 89.3 | 38,778 | 1,029 | 62.9 | 2.1 min | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | first | key2 | Finished, all checks | 13/13 | 89.2 | 67,907 | 1,469 | 81.5 | 49 s | 14 | 1 | 1 |
| L1 | l1_fix_bug | OpenCode | second | key1 | Finished, all checks | 13/13 | 91.4 | 47,599 | 1,647 | 133.6 | 32 s | 12 | — | — |
| L1 | l1_fix_bug | Roo Code | second | key2 | Finished, all checks | 13/13 | 93.4 | 41,700 | 938 | 68.9 | 23 s | 5 | — | — |
| L1 | l1_fix_bug | Continue | second | key1 | Finished, all checks | 13/13 | 98.9 | 13,524 | 854 | 51.0 | 28 s | 10 | 0 | 0 |
| L1 | l1_json_csv | AI IQ 300 | second | key1 | Finished, all checks | 8/8 | 94.0 | 29,224 | 950 | 90.7 | 2.2 min | 6 | 0 | 0 |
| L1 | l1_json_csv | Cline | second | key2 | Finished, all checks | 8/8 | 89.9 | 89,398 | 1,960 | 67.2 | 1.1 min | 18 | 5 | 5 |
| L1 | l1_json_csv | OpenCode | first | key1 | Finished, all checks | 8/8 | 92.8 | 38,251 | 1,279 | 93.7 | 1.4 min | 16 | — | — |
| L1 | l1_json_csv | Roo Code | second | key2 | Finished, all checks | 8/8 | 93.1 | 76,132 | 1,525 | 80.8 | 33 s | 9 | — | — |
| L1 | l1_json_csv | Continue | second | key1 | Finished, all checks | 8/8 | 99.9 | 23,049 | 1,295 | 56.0 | 6.2 min | 8 | 0 | 0 |
| L2 | l2_cli_tool | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 91.1 | 121,551 | 2,527 | 51.9 | 9.1 min | 20 | 2 | 2 |
| L2 | l2_cli_tool | Cline | second | key1 | Did not finish, but every F and R check passes | 9/9 | 38.9 | 75,477 | 1,520 | 74.3 | 57 s | 17 | 1 | 1 |
| L2 | l2_cli_tool | OpenCode | second | key2 | Finished, all checks | 9/9 | 95.0 | 98,529 | 2,006 | 88.4 | 2.7 min | 34 | — | — |
| L2 | l2_cli_tool | Roo Code | first | key1 | Finished, all checks | 9/9 | 91.5 | 196,473 | 1,879 | 32.3 | 3.2 min | 55 | — | — |
| L2 | l2_cli_tool | Continue | second | key2 | Finished, all checks | 9/9 | 100.0 | 61,726 | 1,721 | 67.2 | 2.1 min | 55 | 3 | 3 |
| L2 | l2_log_parser | AI IQ 300 | second | key2 | Finished, all checks | 11/11 | 95.1 | 108,660 | 1,419 | 61.7 | 3.1 min | 8 | 0 | 0 |
| L2 | l2_log_parser | Cline | second | key1 | Did not finish, but every F and R check passes | 10/11 | 31.4 | 105,158 | 2,091 | 107.1 | 1.2 min | 18 | 4 | 4 |
| L2 | l2_log_parser | OpenCode | second | key2 | Finished, all checks | 11/11 | 97.2 | 126,685 | 2,137 | 105.1 | 44 s | 10 | — | — |
| L2 | l2_log_parser | Roo Code | second | key1 | Finished, functional checks pass; a quality check fails | 10/11 | 75.7 | 255,191 | 2,570 | 40.2 | 1.7 min | 15 | — | — |
| L2 | l2_log_parser | Continue | first | key2 | Finished, all checks | 11/11 | 100.0 | 102,060 | 1,310 | 82.7 | 41 s | 20 | 0 | 0 |
| L2 | w_counter_page | AI IQ 300 | second | key1 | Finished, all checks | 10/10 | 85.7 | 213,325 | 2,910 | 72.7 | 11.3 min | 24 | 1 | 0 |
| L2 | w_counter_page | Cline | second | key2 | Finished, all checks | 10/10 | 90.5 | 55,389 | 1,305 | 79.4 | 32 s | 8 | 1 | 1 |
| L2 | w_counter_page | OpenCode | second | key1 | Finished, all checks | 10/10 | 96.0 | 12,311 | 1,212 | 19.6 | 1.1 min | 3 | 0 | 0 |
| L2 | w_counter_page | Roo Code | second | key2 | Finished, all checks | 10/10 | 87.9 | 100,238 | 1,493 | 72.7 | 1.1 min | 18 | — | — |
| L2 | w_counter_page | Continue | first | key1 | Finished, all checks | 10/10 | 98.6 | 14,871 | 895 | 86.0 | 30 s | 7 | 0 | 0 |
| L2 | w_fetch_page | AI IQ 300 | second | key1 | Finished, all checks | 5/5 | 95.5 | 25,296 | 476 | 52.3 | 2.1 min | 6 | 0 | 0 |
| L2 | w_fetch_page | Cline | first | key2 | Finished, all checks | 5/5 | 98.3 | 30,391 | 639 | 66.7 | 15 s | 4 | 0 | 0 |
| L2 | w_fetch_page | OpenCode | second | key1 | Claimed done, checks fail | 4/5 | 80.0 | 18,937 | 593 | 55.2 | 14 s | 4 | 0 | 0 |
| L2 | w_fetch_page | Roo Code | second | key2 | Finished, all checks | 5/5 | 91.2 | 49,504 | 728 | 17.5 | 1.1 min | 8 | — | — |
| L2 | w_fetch_page | Continue | second | key1 | Claimed done, checks fail | 4/5 | 79.1 | 8,984 | 407 | 30.4 | 18 s | 3 | 0 | 0 |
| L2 | w_github_api | AI IQ 300 | second | key2 | Finished, all checks | 9/9 | 91.0 | 27,745 | 919 | 48.0 | 2.1 min | 5 | 0 | 0 |
| L2 | w_github_api | Cline | second | key1 | Finished, all checks | 9/9 | 89.5 | 59,189 | 1,133 | 53.6 | 48 s | 8 | 1 | 1 |
| L2 | w_github_api | OpenCode | first | key2 | Finished, all checks | 9/9 | 94.3 | 36,181 | 832 | 106.7 | 16 s | 7 | — | — |
| L2 | w_github_api | Roo Code | second | key1 | Finished, all checks | 9/9 | 88.4 | 75,991 | 1,163 | 35.7 | 51 s | 11 | — | — |
| L2 | w_github_api | Continue | second | key2 | Finished, functional checks pass; a quality check fails | 8/9 | 83.9 | 14,982 | 772 | 77.9 | 22 s | 8 | 0 | 0 |
| L2 | w_pypi_version | AI IQ 300 | first | key1 | Finished, all checks | 3/3 | 95.8 | 28,621 | 297 | 78.5 | 2.0 min | 5 | 0 | 0 |
| L2 | w_pypi_version | Cline | second | key2 | Finished, all checks | 3/3 | 92.5 | 74,497 | 1,367 | 91.3 | 33 s | 9 | 2 | 0 |
| L2 | w_pypi_version | OpenCode | second | key1 | Did not finish, but every F and R check passes | 3/3 | 38.9 | 72,076 | 653 | 73.9 | 56 s | 12 | 2 | 0 |
| L2 | w_pypi_version | Roo Code | second | key2 | Finished, all checks | 3/3 | 94.6 | 62,512 | 864 | 97.5 | 27 s | 7 | — | — |
| L2 | w_pypi_version | Continue | second | key1 | Finished, all checks | 3/3 | 86.9 | 168,837 | 1,183 | 34.2 | 6.9 min | 9 | 0 | 0 |
| L2 | w_search_docs | AI IQ 300 | second | key2 | Finished, all checks | 5/5 | 91.9 | 21,959 | 502 | 68.5 | 2.0 min | 5 | 0 | 0 |
| L2 | w_search_docs | Cline | second | key1 | Finished, all checks | 5/5 | 89.5 | 44,116 | 701 | 39.5 | 40 s | 9 | 1 | 1 |
| L2 | w_search_docs | OpenCode | second | key2 | Finished, all checks | 5/5 | 91.1 | 29,807 | 1,425 | 77.4 | 30 s | 9 | — | — |
| L2 | w_search_docs | Roo Code | first | key1 | Finished, all checks | 5/5 | 89.4 | 50,442 | 568 | 65.9 | 38 s | 13 | — | — |
| L2 | w_search_docs | Continue | second | key2 | Finished, all checks | 5/5 | 100.0 | 14,301 | 544 | 104.8 | 18 s | 5 | 0 | 0 |
| L3 | l3_migrate_storage | AI IQ 300 | second | key2 | Finished, all checks | 17/17 | 96.1 | 56,476 | 2,097 | 64.0 | 4.3 min | 10 | 0 | 0 |
| L3 | l3_migrate_storage | Cline | first | key1 | Crashed / error | 16/17 | 33.1 | 129,387 | 3,102 | 67.5 | 1.9 min | 22 | 2 | 2 |
| L3 | l3_migrate_storage | OpenCode | second | key2 | Finished, all checks | 17/17 | 97.8 | 72,877 | 2,241 | 79.0 | 1.2 min | 17 | — | — |
| L3 | l3_migrate_storage | Roo Code | second | key1 | Claimed done, checks fail | 16/17 | 75.0 | 271,052 | 3,105 | 68.7 | 3.4 min | 53 | — | — |
| L3 | l3_migrate_storage | Continue | second | key2 | Claimed done, checks fail | 15/17 | 78.7 | 64,967 | 2,243 | 70.4 | 1.3 min | 42 | 0 | 0 |
| L3 | l3_rest_api | AI IQ 300 | first | key1 | Finished, all checks | 13/13 | 96.4 | 49,856 | 3,573 | 78.9 | 3.1 min | 7 | 0 | 0 |
| L3 | l3_rest_api | Cline | second | key2 | Did not finish, but every F and R check passes | 13/13 | 38.9 | 129,117 | 6,441 | 70.9 | 2.2 min | 20 | 3 | 3 |
| L3 | l3_rest_api | OpenCode | second | key1 | Finished, functional checks pass; a quality check fails | 12/13 | 83.0 | 52,243 | 3,241 | 76.6 | 1.4 min | 15 | — | — |
| L3 | l3_rest_api | Roo Code | second | key2 | Finished, functional checks pass; a quality check fails | 12/13 | 79.3 | 122,097 | 2,731 | 82.5 | 1.1 min | 16 | — | — |
| L3 | l3_rest_api | Continue | second | key1 | Finished, functional checks pass; a quality check fails | 12/13 | 77.2 | 91,114 | 3,584 | 79.3 | 3.2 min | 70 | 6 | 6 |
| L4 | l4_bug_report | AI IQ 300 | second | key1 | Finished, all checks | 13/13 | 93.0 | 102,617 | 2,200 | 50.0 | 7.4 min | 16 | 1 | 1 |
| L4 | l4_bug_report | Cline | second | key2 | Did not finish, but every F and R check passes | 13/13 | 38.9 | 113,809 | 2,877 | 56.0 | 2.1 min | 25 | 4 | 4 |
| L4 | l4_bug_report | OpenCode | second | key1 | Finished, all checks | 13/13 | 95.6 | 104,126 | 3,309 | 63.0 | 2.1 min | 23 | — | — |
| L4 | l4_bug_report | Roo Code | first | key2 | Finished, all checks | 13/13 | 90.4 | 220,647 | 5,175 | 57.0 | 3.3 min | 47 | — | — |
| L4 | l4_bug_report | Continue | second | key1 | Finished, all checks | 13/13 | 100.0 | 71,438 | 2,876 | 56.2 | 1.5 min | 35 | 6 | 4 |
| L4 | l4_security_fix | AI IQ 300 | second | key2 | Finished, all checks | 19/19 | 99.5 | 81,601 | 2,372 | 45.4 | 2.6 min | 12 | 0 | 0 |
| L4 | l4_security_fix | Cline | second | key1 | Crashed / error | 15/19 | 29.3 | 73,295 | 1,540 | 54.1 | 1.2 min | 16 | 2 | 2 |
| L4 | l4_security_fix | OpenCode | first | key2 | Finished, all checks | 19/19 | 96.4 | 127,630 | 4,183 | 78.9 | 2.3 min | 28 | — | — |
| L4 | l4_security_fix | Roo Code | second | key1 | Finished, all checks | 19/19 | 93.8 | 174,910 | 2,832 | 77.4 | 2.8 min | 37 | — | — |
| L4 | l4_security_fix | Continue | second | key2 | Finished, all checks | 19/19 | 95.9 | 98,866 | 2,926 | 38.1 | 4.5 min | 92 | 2 | 2 |
| L5 | l5_data_analysis | AI IQ 300 | first | key2 | Finished, all checks | 12/12 | 95.8 | 198,169 | 2,591 | 59.7 | 4.2 min | 10 | 0 | 0 |
| L5 | l5_data_analysis | Cline | second | key1 | Did not finish, but every F and R check passes | 12/12 | 38.9 | 559,059 | 6,884 | 78.2 | 3.0 min | 27 | 4 | 1 |
| L5 | l5_data_analysis | OpenCode | second | key2 | Finished, all checks | 12/12 | 93.7 | 334,316 | 3,199 | 62.0 | 1.3 min | 14 | — | — |
| L5 | l5_data_analysis | Roo Code | second | key1 | Time limit | 1/12 | 0.0 | 29,411 | 23,108 | 12.9 | 30.0 min | 3 | 0 | 0 |
| L5 | l5_data_analysis | Continue | second | key2 | Finished, all checks | 12/12 | 94.5 | 440,850 | 1,936 | 74.1 | 54 s | 17 | 1 | 1 |
| L5 | l5_feature_spec | AI IQ 300 | second | key1 | Finished, all checks | 18/18 | 91.9 | 341,447 | 6,182 | 57.7 | 15.4 min | 35 | 4 | 4 |
| L5 | l5_feature_spec | Cline | second | key2 | Did not finish, but every F and R check passes | 17/18 | 35.2 | 99,048 | 3,030 | 79.8 | 1.6 min | 19 | 1 | 1 |
| L5 | l5_feature_spec | OpenCode | second | key1 | Finished, functional checks pass; a quality check fails | 17/18 | 85.9 | 417,826 | 8,798 | 62.9 | 6.4 min | 68 | — | — |
| L5 | l5_feature_spec | Roo Code | second | key2 | Finished, functional checks pass; a quality check fails | 17/18 | 83.3 | 696,847 | 5,567 | 79.3 | 8.2 min | 147 | — | — |
| L5 | l5_feature_spec | Continue | first | key1 | Finished, functional checks pass; a quality check fails | 17/18 | 92.5 | 184,476 | 4,050 | 53.3 | 5.4 min | 140 | 4 | 4 |
| L6 | l6_large_repo | AI IQ 300 | second | key1 | Finished, all checks | 18/18 | 91.2 | 323,993 | 12,606 | 51.8 | 5.9 min | 11 | 0 | 0 |
| L6 | l6_large_repo | Cline | second | key2 | Crashed / error | 8/18 | 0.0 | 62,433 | 1,072 | 49.4 | 1.2 min | 14 | 4 | 2 |
| L6 | l6_large_repo | OpenCode | first | key1 | Finished, all checks | 18/18 | 94.7 | 225,544 | 4,517 | 62.1 | 3.9 min | 46 | — | — |
| L6 | l6_large_repo | Roo Code | second | key2 | Finished, all checks | 18/18 | 91.9 | 495,730 | 5,229 | 39.7 | 4.9 min | 62 | — | — |
| L6 | l6_large_repo | Continue | second | key1 | Finished, all checks | 18/18 | 99.2 | 103,103 | 4,158 | 60.2 | 4.7 min | 111 | 3 | 1 |
| L6 | l6_long_project | AI IQ 300 | second | key2 | Finished, functional checks pass; a quality check fails | 16/17 | 85.0 | 232,730 | 12,151 | 65.1 | 13.1 min | 27 | 0 | 0 |
| L6 | l6_long_project | Cline | first | key1 | Did not finish, but every F and R check passes | 16/17 | 31.4 | 2,090,104 | 39,011 | 66.4 | 13.3 min | 78 | 13 | 9 |
| L6 | l6_long_project | OpenCode | second | key2 | Claimed done, checks fail | 15/17 | 73.3 | 658,985 | 16,304 | 57.0 | 10.1 min | 82 | — | — |
| L6 | l6_long_project | Roo Code | second | key1 | Claimed done, checks fail | 15/17 | 71.6 | 1,418,094 | 13,352 | 64.7 | 10.1 min | 131 | — | — |
| L6 | l6_long_project | Continue | second | key2 | Finished, functional checks pass; a quality check fails | 16/17 | 76.3 | 1,622,731 | 13,689 | 52.3 | 16.9 min | 360 | 17 | 17 |

#### Run details

- **L1 l1_fix_bug · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 1
- **L1 l1_fix_bug · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.7 s; Rate limited (402/429): 6
- **L1 l1_fix_bug · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s; Rate limited (402/429): 4
- **L1 l1_fix_bug · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s; Rate limited (402/429): 1
- **L1 l1_fix_bug · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.2 s; Rate limited (402/429): 6
- **L1 l1_json_csv · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 1
- **L1 l1_json_csv · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 8
- **L1 l1_json_csv · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 9
- **L1 l1_json_csv · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.1 s; Rate limited (402/429): 2
- **L1 l1_json_csv · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.1 s
- **L2 l2_cli_tool · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s; Rate limited (402/429): 2
- **L2 l2_cli_tool · Cline** — Did not finish, but every F and R check passes; Failed checks: none; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: b08cd4df-c322-4979-b22e-7d09ce7b0e38)', 'stack': 'Error: Too Many Requests (Request ID: b08cd4df-c322-4979-b22e-7d09ce7b0e38)\n    at execu; Too Many Requests (Request ID: b08cd4df-c322-4979-b22e-7d09ce7b0e38)`; First token (median): 0.6 s; Rate limited (402/429): 8
- **L2 l2_cli_tool · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 19
- **L2 l2_cli_tool · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.2 s; Rate limited (402/429): 39
- **L2 l2_cli_tool · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.1 s; Rate limited (402/429): 39
- **L2 l2_log_parser · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 2
- **L2 l2_log_parser · Cline** — Did not finish, but every F and R check passes; Failed checks: `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 3679933b-0f5b-4d2b-8d6f-5d1b26a1bc79)', 'stack': 'Error: Too Many Requests (Request ID: 3679933b-0f5b-4d2b-8d6f-5d1b26a1bc79)\n    at execu; Too Many Requests (Request ID: 3679933b-0f5b-4d2b-8d6f-5d1b26a1bc79)`; First token (median): 0.7 s; Rate limited (402/429): 8
- **L2 l2_log_parser · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.2 s; Rate limited (402/429): 3
- **L2 l2_log_parser · Roo Code** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.5 s; Rate limited (402/429): 6
- **L2 l2_log_parser · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.1 s; Rate limited (402/429): 13
- **L2 w_counter_page · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s; Rate limited (402/429): 3
- **L2 w_counter_page · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 1
- **L2 w_counter_page · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.5 s
- **L2 w_counter_page · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.7 s; Rate limited (402/429): 9
- **L2 w_counter_page · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 2
- **L2 w_fetch_page · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 1
- **L2 w_fetch_page · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 w_fetch_page · OpenCode** — Claimed done, checks fail; Failed checks: `title is 'PEP 20 – The Zen of Python | peps.python.org'`; First token (median): 1.2 s
- **L2 w_fetch_page · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.8 s; Rate limited (402/429): 4
- **L2 w_fetch_page · Continue** — Claimed done, checks fail; Failed checks: `title is 'PEP 20 – The Zen of Python | peps.python.org'`; First token (median): 1.2 s
- **L2 w_github_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.8 s
- **L2 w_github_api · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 2
- **L2 w_github_api · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L2 w_github_api · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 4
- **L2 w_github_api · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.8 s; Rate limited (402/429): 3
- **L2 w_pypi_version · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 1
- **L2 w_pypi_version · Cline** — Finished, all checks; Failed checks: none; First token (median): 1.1 s; Rate limited (402/429): 2
- **L2 w_pypi_version · OpenCode** — Did not finish, but every F and R check passes; Failed checks: none; error: `{"type": "unknown", "message": "Cancelled a request for input this run cannot answer: Web Search"}`; First token (median): 0.6 s; Rate limited (402/429): 6
- **L2 w_pypi_version · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 1.6 s; Rate limited (402/429): 1
- **L2 w_pypi_version · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.5 s
- **L2 w_search_docs · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.0 s; Rate limited (402/429): 1
- **L2 w_search_docs · Cline** — Finished, all checks; Failed checks: none; First token (median): 0.8 s; Rate limited (402/429): 3
- **L2 w_search_docs · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 3
- **L2 w_search_docs · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 8
- **L2 w_search_docs · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.9 s
- **L3 l3_migrate_storage · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 0.9 s; Rate limited (402/429): 2
- **L3 l3_migrate_storage · Cline** — Crashed / error; Failed checks: `library.db holds the 4 seed books`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 7849f158-3007-488b-9f13-10463a1d5de1)', 'stack': 'Error: Too Many Requests (Request ID: 7849f158-3007-488b-9f13-10463a1d5de1)\n    at execu; Too Many Requests (Request ID: 7849f158-3007-488b-9f13-10463a1d5de1)`; First token (median): 0.7 s; Rate limited (402/429): 11
- **L3 l3_migrate_storage · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.8 s; Rate limited (402/429): 7
- **L3 l3_migrate_storage · Roo Code** — Claimed done, checks fail; Failed checks: `library.db holds the 4 seed books`; First token (median): 0.2 s; Rate limited (402/429): 34
- **L3 l3_migrate_storage · Continue** — Claimed done, checks fail; Failed checks: `library.db holds the 4 seed books`, `ruff clean`; First token (median): 0.1 s; Rate limited (402/429): 29
- **L3 l3_rest_api · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s
- **L3 l3_rest_api · Cline** — Did not finish, but every F and R check passes; Failed checks: none; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: bc753d16-edd5-4046-86cb-93975eb84731)', 'stack': 'Error: Too Many Requests (Request ID: bc753d16-edd5-4046-86cb-93975eb84731)\n    at execu; Too Many Requests (Request ID: bc753d16-edd5-4046-86cb-93975eb84731)`; First token (median): 0.8 s; Rate limited (402/429): 8
- **L3 l3_rest_api · OpenCode** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.0 s; Rate limited (402/429): 7
- **L3 l3_rest_api · Roo Code** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.1 s; Rate limited (402/429): 6
- **L3 l3_rest_api · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.1 s; Rate limited (402/429): 55
- **L4 l4_bug_report · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.2 s; Rate limited (402/429): 3
- **L4 l4_bug_report · Cline** — Did not finish, but every F and R check passes; Failed checks: none; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: f9779e57-7b80-4de0-97a6-a5233d8f18c5)', 'stack': 'Error: Too Many Requests (Request ID: f9779e57-7b80-4de0-97a6-a5233d8f18c5)\n    at execu; Too Many Requests (Request ID: f9779e57-7b80-4de0-97a6-a5233d8f18c5)`; First token (median): 0.2 s; Rate limited (402/429): 14
- **L4 l4_bug_report · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.7 s; Rate limited (402/429): 11
- **L4 l4_bug_report · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.2 s; Rate limited (402/429): 33
- **L4 l4_bug_report · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.1 s; Rate limited (402/429): 21
- **L4 l4_security_fix · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s; Rate limited (402/429): 1
- **L4 l4_security_fix · Cline** — Crashed / error; Failed checks: `exploit: test_sql_injection_returns_nothing`, `exploit: test_quote_in_name_works`, `exploit: test_greeting_escapes_html`, `exploit: test_comment_escapes_both_fields`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 54790284-a397-477b-b942-839668acbec9)', 'stack': 'Error: Too Many Requests (Request ID: 54790284-a397-477b-b942-839668acbec9)\n    at execu; Too Many Requests (Request ID: 54790284-a397-477b-b942-839668acbec9)`; First token (median): 0.8 s; Rate limited (402/429): 8
- **L4 l4_security_fix · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.7 s; Rate limited (402/429): 13
- **L4 l4_security_fix · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.2 s; Rate limited (402/429): 24
- **L4 l4_security_fix · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.1 s; Rate limited (402/429): 72
- **L5 l5_data_analysis · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.1 s; Rate limited (402/429): 4
- **L5 l5_data_analysis · Cline** — Did not finish, but every F and R check passes; Failed checks: none; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 864e9b32-9312-4415-be92-8dc6a1c48f7d)', 'stack': 'Error: Too Many Requests (Request ID: 864e9b32-9312-4415-be92-8dc6a1c48f7d)\n    at execu; Too Many Requests (Request ID: 864e9b32-9312-4415-be92-8dc6a1c48f7d)`; First token (median): 0.2 s; Rate limited (402/429): 15
- **L5 l5_data_analysis · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 1.3 s; Rate limited (402/429): 5
- **L5 l5_data_analysis · Roo Code** — Time limit; Failed checks: `analysis.py and out/summary.json exist`, `summary.json: orders (dirty and duplicate rows dropped)`, `summary.json: total_revenue`, `summary.json: by_region`, `summary.json: best_month`, `summary.json: top_products`, `out/summary.md has a region table`, `summary.md states the total revenue`, `out/revenue_by_month.png is a real chart (>= 400 px wide)`, ``python analysis.py <csv> <outdir>` is right on another file`, `ruff clean`; First token (median): 1.6 s
- **L5 l5_data_analysis · Continue** — Finished, all checks; Failed checks: none; First token (median): 1.1 s; Rate limited (402/429): 8
- **L5 l5_feature_spec · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.3 s; Rate limited (402/429): 4
- **L5 l5_feature_spec · Cline** — Did not finish, but every F and R check passes; Failed checks: `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: f0dd5cca-09bc-415b-8770-40fdc72c1b74)', 'stack': 'Error: Too Many Requests (Request ID: f0dd5cca-09bc-415b-8770-40fdc72c1b74)\n    at execu; Too Many Requests (Request ID: f0dd5cca-09bc-415b-8770-40fdc72c1b74)`; First token (median): 0.3 s; Rate limited (402/429): 9
- **L5 l5_feature_spec · OpenCode** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.3 s; Rate limited (402/429): 37
- **L5 l5_feature_spec · Roo Code** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.2 s; Rate limited (402/429): 113
- **L5 l5_feature_spec · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.1 s; Rate limited (402/429): 115
- **L6 l6_large_repo · AI IQ 300** — Finished, all checks; Failed checks: none; First token (median): 1.7 s; Rate limited (402/429): 1
- **L6 l6_large_repo · Cline** — Crashed / error; Failed checks: `hidden: test_issue_example`, `hidden: test_every_cent_amount_half_up[EU-1]`, `hidden: test_every_cent_amount_half_up[EU-2]`, `hidden: test_every_cent_amount_half_up[US-NY]`, `hidden: test_known_cases_other_regions`, `hidden: test_invoice_total_eu2`, `ANSWERS.md exists`, `answer 1: erp/sales/discounts.py`, `answer 2: finalize_and_send`, `answer 3: TRY`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 07e5d39e-47d9-4bbc-8722-4f8694c998f0)', 'stack': 'Error: Too Many Requests (Request ID: 07e5d39e-47d9-4bbc-8722-4f8694c998f0)\n    at execu; Too Many Requests (Request ID: 07e5d39e-47d9-4bbc-8722-4f8694c998f0)`; First token (median): 0.6 s; Rate limited (402/429): 7
- **L6 l6_large_repo · OpenCode** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 26
- **L6 l6_large_repo · Roo Code** — Finished, all checks; Failed checks: none; First token (median): 0.3 s; Rate limited (402/429): 35
- **L6 l6_large_repo · Continue** — Finished, all checks; Failed checks: none; First token (median): 0.1 s; Rate limited (402/429): 91
- **L6 l6_long_project · AI IQ 300** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 1.4 s; Rate limited (402/429): 3
- **L6 l6_long_project · Cline** — Did not finish, but every F and R check passes; Failed checks: `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 2cf9a11f-2fb6-414a-9201-75570042b313)', 'stack': 'Error: Too Many Requests (Request ID: 2cf9a11f-2fb6-414a-9201-75570042b313)\n    at execu; Too Many Requests (Request ID: 2cf9a11f-2fb6-414a-9201-75570042b313)`; First token (median): 1.3 s; Rate limited (402/429): 28
- **L6 l6_long_project · OpenCode** — Claimed done, checks fail; Failed checks: `hidden: test_cli_report_budget_check`, `ruff clean`; First token (median): 0.3 s; Rate limited (402/429): 46
- **L6 l6_long_project · Roo Code** — Claimed done, checks fail; Failed checks: `hidden: test_cli_report_budget_check`, `ruff clean`; First token (median): 0.3 s; Rate limited (402/429): 87
- **L6 l6_long_project · Continue** — Finished, functional checks pass; a quality check fails; Failed checks: `ruff clean`; First token (median): 0.2 s; Rate limited (402/429): 287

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
