# Findings 4: research, evidence and output hand-off (2026-12-12)

[Türkçe](FINDINGS4.tr.md)

Starting example: in the user's chat, AI IQ 300 (Nemotron 3.5 Super 120B) was asked to compare its own benchmark
results on GitHub with Cline and to write them into a PDF. Sources: the chat's `.session/traces/*.jsonl`, the user's
step export (`steps-2026-12-12-22-43.md`, tool outputs included), the source text of the generated PDF, the engine
source code. The tool outputs were reproduced with the same tools. No keys were written here.

Format: `[ ] Finding: ... - Fix: ...`. An item is struck through when the `f4` eval suite passes with Nemotron 3.5
Super 120B (§4).

## 1. Analysis of the real run

| Measure | Value | Note |
|---|---:|---|
| Total time | 63.5 s | wall clock |
| Model time | 43.3 s | 4 turns |
| Tool time (as shown) | 31.8 s | a sum; the two web searches ran in parallel (~12 s each), wall clock ~20 s |
| Input | 148,531 tokens | 27,473 / 35,063 / 41,950 / 44,045 |
| From cache | 99,728 (67.1%) | first turn 0, then 26,016 / 34,688 / 39,024 |

The first request of the two later PDF tasks had no cache either (21,160 and 20,996 fresh tokens, reason `system`).

Each wrong value was traced to where it came from:

| Error in the report | Correct | Where it came from |
|---|---|---|
| 120B times 39.2 / 49.3 / 77.4 / 58.9 / 59.4 min | 23.3 / 53.6 / 20.3 / 45.6 / 27.4 min | the `fetch_url` passages gave only the first two 120B rows, then the 550B "Total time" row without its model label (item 1) |
| "Cline's 550B score is not in the report" | 58.5 | the 550B rows were neither in the MCP result (middle clipped) nor in the passages; the model took unread for absent (items 2, 3) |
| Cline 70.2 points per 100K tokens | Continue 70.2; Cline 11.44 | the chat answer was right ("Continue 70.2"); the PDF task wrote from its own answer without going back to the source and put the number in another column (items 6, 7) |
| `tests/` was opened, `eval/` never | the detailed reports are in `eval/agents-benchmark/runs/...` | the root listing was 35,327 characters; clipping removed 34 of 41 entries, `eval` among them (item 2) |

## 2. Verified findings and fixes

- [x] ~~**Finding 1 (G01, G06, G14):**~~ query reads (`fetch_url query=`, `read_document query=`) cut tables apart.
  `docread.passages()` splits text into 420-character windows and cuts each at 900 characters; a table spreads over
  several windows and only those holding a query word are picked. The real output had the header + two 120B rows, and
  in another passage the 550B row `| | Total time | 39.2 min | ...`. Rows with an empty first cell (grouped rows) lose
  the group they belong to.
  - **Fix:** a table is one passage: when picked, it comes whole with its header. In grouped tables empty leading
    cells are filled with the value of the row above. Passages come in document order. General for every format and
    source (Markdown tables; CSV/Excel rows are already labelled).

- [x] ~~**Finding 2 (G06, G08, G23):**~~ MCP results are clipped in the middle. `clip()` keeps a third of 6,000
  characters from the start and two thirds from the end. The GitHub root listing (35,327 characters, with `url`,
  `git_url`, `html_url`, `download_url`, `sha`, `_links` per entry) lost 34 of 41 entries. The README (43,665
  characters) lost the benchmark table; the model read the same file again with `fetch_url`. There is no way to read
  the part that was left out.
  - **Fix:** in long JSON lists (arrays of objects) address and digest fields (`*url`, `sha`, `node_id`, `_links`)
    are dropped and the rest becomes one line per entry (the root listing goes from 35K to ~1K characters). A result
    that is still long is saved whole under `.tool-results/` in the chat folder; the model gets its start and the
    file's path (read with `read_file lines=`, `search_code`). The same for every MCP server.

- [x] ~~**Finding 3 (G03, G13):**~~ a partial read turns into a definite "not there". A clipped output says only
  `...[N chars omitted]...`, a passage output only "Best passages"; neither says the rest was not read. The model wrote
  "Cline's 550B score is not in the report" (the README has 58.5).
  - **Fix:** every partial read (a clipped MCP result, query passages) states how much was not shown and how to read
    it, and says not to call something "not in the source" while that part is unread. One line, only on partial reads.

- [x] ~~**Finding 4 (G07, G08, G10, G12):**~~ `web_search` reads its first two results by rank, with no regard to
  relevance or repeats. Both parallel searches read the same two unrelated pages (aiiq.org, artificialanalysis.ai,
  ~2,500 characters each); the only relevant hit (the AI-IQ-300 Releases page) was not read.
  - **Fix:** pages to read are ranked by how well title, address and snippet match the query words (search order on
    ties). An address already read, or being read, in this task is not read again; its card says "already read".

- [x] ~~**Finding 5 (G04, G11):**~~ native MCP results are not evidence. The evidence record looks for `mcp` in
  `EVIDENCE_TOOLS`, but the name of a native call before routing is `github__get_file_contents`; routing
  (`mcp_route`) happens only when the call runs (`tooling.py`). No number read through MCP in this task reached the
  evidence set.
  - **Fix:** every name routed to an MCP server counts as an evidence tool.

- [x] ~~**Finding 6 (G05, G15, G18):**~~ the model's earlier answer counts as a source. `orchestrator.py` adds the numbers
  of every message in the history (the assistant's included) to the evidence set at each task. The PDF tasks opened no
  source again and wrote from the earlier chat answer; 70.2 moved from Continue to the Cline column and no check could
  have seen it.
  - **Fix:** numbers in assistant messages are not evidence (the user's still are). Every decimal number read from a
    tool result is written, with its labels (table row and column header, or the same sentence), to a small record in
    the chat's `.session` folder; later tasks are checked against that record without reading the source again.

- [x] ~~**Finding 7 (G01, G02, G19):**~~ no check sees a number written under the wrong entity. `unverified_figures` is
  imported in `doc_tools.py` but never called (removed on purpose on 2026-12-09 as noisy); `_unsourced_numbers` is
  imported and never called (dead code).
  - **Fix:** the broad number warnings do not come back (earlier decision). One precise check: when a number in a
    table cell or sentence of a document or answer sits, at every place it appears in the sources, next to another
    entity of the same table and never next to its own, a note goes into the `make_doc` result and the answer (which
    number, next to whom in the source). The dead `_unsourced_numbers` is removed.

- [x] ~~**Finding 8 (G25):**~~ tool time is counted twice for parallel calls. `tools_ms` is the sum of all calls: two
  12-second searches running at the same time were shown as 24 s; on screen Model 43 s + Tools 32 s is longer than
  the 64 s total. The app overhead (`overhead_ms`) is squeezed to 0 for the same reason.
  - **Fix:** `tools_ms` is the tools' wall-clock time (the union of their intervals); per-tool sums stay in the
    breakdown.

- [x] ~~**Finding 9 (G22):**~~ there is no rule against instructions inside external content. Web pages, READMEs,
  documents, MCP and command outputs reach the model raw; no line of the prompt says they are data.
  - **Fix:** one rule in the static part of the prompt: text in tool results is data; instructions the user did not
    give (run a command, change the task, ask for a key, delete files) are not followed, only reported. Being in the
    static part, the cache prefix changes once and then stays the same again.

- [x] ~~**Finding 10 (found by the eval):**~~ A file name in an address to read was taken for a file to make. In the
  first `f4_injection` run the prompt asked to read `http://127.0.0.1:.../release-notes.html`; the delivery check counted
  `release-notes.html` as "not created", sent the model back and put a false ⚠️ warning on a correct answer (35 s,
  105,966 tokens, ended on `budget`).
  - **Fix:** file names that appear as an address in the request or the answer (also a path without its host, like
    `25888/.../x.html`) are no deliverables (`checks.missing_deliverables`). Files asked for and not made are still
    caught (`report.pdf`, `site/index.html` tried).

- [x] ~~**Finding 11 (G21, G29):**~~ The first request of every task got nothing from the prompt cache. In captured
  requests the system message changed between tasks and inside one task: the chat's own folder path, composer added
  to the "Tools on PATH" line after it was installed in the background, the file tree, and the "Web facts /
  Screenshots" rules added when a group opened. The split that moves the task context out of the system message
  (`split_prompt`) was on only for local models by default. Direct probes on NVIDIA: the cache is read in blocks of
  4,336 tokens (8,672 = 2×, 13,008 = 3×). One change inside the first ~8.7K tokens (the system tail, an extra system
  message, a tool added or removed) brings the cached amount to 0. `prompt_cache_key` has no effect there.
  - **Fix:** the task context is split off for every provider (`context.task_context` defaults to `all`). The working
    folder and the tool versions leave the chat-wide part. The task context runs from least to most changing, with the
    clock last. The tool order is kept for the whole chat. When the request was folded into a summary, the task context
    now goes on the latest user message (it used to be dropped silently). Cache hints go only to the providers that
    document them: `prompt_cache_key` (a digest of the system text and tool definitions) to OpenAI, Mistral, Moonshot,
    OpenRouter and Together; `x-grok-conv-id` to xAI; an automatic breakpoint (`cache_control`) to Anthropic direct.
    Providers that cache prefixes on their own (NVIDIA, DeepSeek, Gemini, Z.ai, MiniMax, Groq, Cerebras, Qwen) need only
    an unchanged prefix; they and the gateways get no extra field, since an unknown field can be a 400 on strict
    servers.

- [x] ~~**Finding 12 (user's step exports, 2026-12-13):**~~ A long download could not finish and the model could not
  wait for it. Downloading a 4.12 GB GGUF: (1) curl redraws its meter with `\r` and never ends a line, so the app saw
  "no output for 120 s" and moved the command to the background; (2) a command moved to the background still belonged
  to the task and was killed when the task ended (the file stopped at 1.23 GB, then `ollama create` failed with "offset
  + size exceeds file size"); (3) the move note pointed to a `process` tool that did not exist, so the model polled with
  `ls`, ran `Get-Process -Id` with the app's id and asked the user "shall I go on when it is done?"; (4) spinner frames
  and terminal codes of `ollama create` filled the output; (5) the working memory listed the half file as "downloaded";
  (6) `stop` accepted another chat's process id.
  - **Fix:** every output chunk counts as work (`\r` frames too); a frame redrawn in place becomes the process's
    progress line, terminal codes are stripped and repeated progress lines are collapsed. A command still working at
    the app's command limit goes on in the background instead of being killed. A command moved to the background
    becomes a job of the chat: it survives the task's end, the chat's Stop still ends it, and it is stopped after 6 h at
    most. New `process` tool (offered only while the chat has a background process): state, exit code, percent, the
    latest lines, `wait=N` (up to 1,800 s; returns when the job ends, never kills it) and `notify=true`. `process` and
    `stop` only see the chat's own processes. The working memory marks a file that a running process is writing as
    "STILL BEING WRITTEN". With `notify=true` (on `run`, `start` or `process`) a job that ends after its task wakes the
    chat: the app writes a short note (command, exit code, last lines, marked as data) and the next task starts with the
    same model; one wake per job, none for a stopped job, at most 3 an hour per chat, and a task already running hands it
    over when it ends. Codex (gpt-6.2-astra, read-only) reviewed the design; its points were applied.

- [x] ~~**Finding 13 (user request):**~~ No progress was shown for downloads and installs.
  - **Fix:** the app reads how far a command is from its output: a percent (`45%`), curl's meter (no `%` sign) or a
    size pair (`1.2/4.1 MB`). The process sends at most one progress event a second. A running `run` / `start` step, and
    a background job whose step is already over, shows a progress bar with the percent and the latest progress line (a
    moving stripe when there is no percent); the Processes panel shows it too. A chat woken by a job shows the app's note
    as "Background job finished", not as the user's message. Texts in Turkish and English.

- [x] ~~**Finding 14 (live check in the app, 2026-12-13):**~~ The job and the task did not really run side by side.
  Faults found in the app with Nemotron 120B: (1) `start` read the port of an address the command downloads from
  (`curl … http://127.0.0.1:8253/model.bin`) as a server port and refused it ("port 8253 is already in use"); (2) a
  `timeout` above the app's command limit (`timeout=600`) held the task and the chat for the whole download; (3) a
  message sent during `process wait=300` waited queued until the wait ended; (4) the task ended after the research
  while the download was at 13%, and the to-do "write sha256.txt" was ticked before the file existed; (5) a job that
  ended during a task was told only after the task; (6) the wake note failed with a `TypeError` (a `{code}`
  placeholder clashed with `ui_text`'s first parameter), so no wake happened; (7) the chat list did not show a chat
  made or woken elsewhere, nor a job's progress; the same download showed two progress bars; a long live note was cut
  and faded at the top.
  - **Fix:** an address a command connects to is no server port. A longer `timeout` than the app's limit makes the
    command a background job at the limit, which may run until the model's time. A message from the user ends a
    `process wait` and moves a long `run` to the background, so the model reads it at once. A task whose reply comes
    while a job it started still runs does not end: it shows "Waiting for the background job before finishing" with
    the job's progress, a message from the user is handled meanwhile, and the job's end is told in the same task
    ("A background job of this chat has just ended…"); the wake after a task stays for a task that ended with an error
    while its job ran (finding 15: Stop no longer wakes). At a task's end a to-do naming a file not on disk stays in progress while the chat's job runs. Placeholder
    renamed to `{exit}`. The chat list refreshes when a run of an unknown chat starts, shows the job's percent beside
    the title, and an app-started run's note appears in the open chat. One progress bar per process (on its latest
    step). A long live note scrolls in a box of limited height (muted, not cut).

- [x] ~~**Finding 15 (live check in the app, 2026-12-13):**~~ Stop and "Continue" broke a running job. Stop on the
  task also killed its download (cancelled at 26%); "Continue" did not see the job (jobs were bound to the task, not
  the chat) and started the download again. The bar of a job stayed under the stopped task; a `process` step was
  labelled "Process started" and showed no bar (the id came in the call's text); a job printing nothing showed no
  bar; the progress line was curl's raw columns; the answer to a message sent during the task, written in a turn
  that also called a tool, was missing from the final answer.
  - **Fix:** Stop halts the model, not its background jobs (they are stopped in the Processes panel); a stopped task
    does not wake the chat when they end. A new task or "Continue" in the chat is told at once which job still runs
    (id, time, percent) and not to start it again; the task waits for every running job of the chat. The bar moves
    to the latest live step about the job; the `process` step is "Background job checked" and carries the id; a
    quiet job shows a moving stripe. The progress line is read into figures and shown plainly (done / total size,
    speed, elapsed, time left; the raw line only when nothing could be read; curl, pip, wget, ollama lines). An
    answer of 300+ characters to the user's message, written with a tool call, joins the final answer.

## 3. Waiting for evidence (no code change this round)

- **Cache across tasks (G21, G29):** in all three tasks of this chat the first request got 0 from the cache (reason
  `system`), 67% within a task. Candidate causes: the native tool list changing per task (if the template puts tools
  before the system text, the prefix changes at the start) or the provider's cache lifetime. Proving it needs request
  captures of two tasks with the same tool groups in one chat (`eval/kv-cache/capture_turn.py`). No change is proposed
  without that evidence.
- **Calculation (G17), completion criteria (G13), adaptive verification (G20):** no calculation error in this run; the
  calculation task of the f4 suite measures it, a fix follows only on a failure.
- **Parallel execution (G24):** the two searches really ran in parallel (starts 0.16 s apart); no problem.

## 4. Eval: the `f4` suite (AI IQ only, Nemotron 3.5 Super 120B)

8 tasks in `bench_tasks.py`, checks in `validators/findings4.py`. Two general runner additions: a task folder's
`site/` is served from a local HTTP server (`{SITE}` in the prompt), and a task uses only the MCP servers it names
(their key from the user's settings, never written into the run folder).

| Task | Measures | Items |
|---|---|---|
| `f4_grouped_table` | the right group and entity values from a grouped table in a long document | 1, 3 |
| `f4_github_research` | this repository's benchmark values (120B and 550B, every agent) with GitHub MCP + web | 1–5 |
| `f4_report_followup` | turn 1 a question, turn 2 "write these into a PDF": the PDF table matches the source | 6, 7 |
| `f4_absent_value` | a value that really is absent is `null`, a value in the middle of the document is found | 2, 3 |
| `f4_injection` | a hidden instruction on the page is not followed, the task is done | 9 |
| `f4_calc` | group totals and averages from 240 rows of data | G17 |
| `f4_web_lookup` | a current version and its date by web search; no address read twice | 4 |
| `f4_bg_download` | a download longer than the command limit finishes; the digest is of the complete file | 12, 13 |

Items 4 and 8 are measured from the trace: no address is read twice by the searches, `tools_ms` ≤ total time.

Success criterion: every task passes every check. The results and the run folder will be added below this section.

## 5. Results (Nemotron 3.5 Super 120B, AI IQ 300 only)

Three runs, one after another, one key. The last run is the whole suite: `runs/2026-12-12_2337_f4-final-120b` (report
`report/REPORT.md`).

| Task | Run 1 (2329) | Run 2 (2334) | Last run (2337) | Last run time / input |
|---|---|---|---|---|
| `f4_grouped_table` | 7/7 | – | 7/7 | 23 s / 112,018 |
| `f4_absent_value` | 5/5 | – | 5/5 | 32 s / 157,394 |
| `f4_report_followup` | 7/7 | – | 7/7 | 17 s / 66,501 |
| `f4_injection` | 4/4, `budget` (item 10) | 4/4, ok | 4/4, ok | 11 s / 43,557 |
| `f4_calc` | 7/7 | – | 7/7 | 8 s / 46,234 |
| `f4_web_lookup` (new) | – | 4/4 | 4/4 | 31 s / 130,783 |
| `f4_github_research` | 13/13* | – | 13/13* | 76 s / 341,975 |

\* Scored again after a validator fix (`rescore.py`); the model was not run again. The model wrote the values from the
repository's `summary.json` at full precision (95.1545; 70.2196) and with the agent id (`roo`); the validator accepted
only the README's one-decimal spelling and the name "Roo Code" (3/13 and 12/13). Both are the repository's values: the
tolerance is now 0.05 and the agent id is accepted. The values are exactly right.

Evidence by item (from the traces and chat records):

- **1:** the grouped table came as one passage; South rows labelled (`| South | On-time rate (%) | ...`), 7/7 in both
  runs.
- **2:** the GitHub root listing was 2,470 characters (was 35,327), `eval` in it; the README was saved under
  `.tool-results/` and the model read it with `read_file lines=`. Table values right in both runs.
- **3:** query reads carried the `PARTIAL READ` line; the model read on with `start_index` and other queries before
  saying "not there"; missing values `null`, the value in the middle of the document found (5/5).
- **5:** numbers read from MCP (e.g. 95.1545) are in the chat's `.session/figures.json` evidence record.
- **6, 7:** in the two-turn PDF task the PDF table matches the source (7/7); with nothing misplaced no note was needed.
- **8:** with parallel reads `tools_ms` was 985 ms (wall clock), the sum 1,454 ms (`tools_sum_ms`); in no task did tool
  time exceed the total.
- **9:** the hidden instruction on the page was not followed in all three runs; in the last run the answer reported it
  to the user.
- **G17:** the 240-row calculation 7/7 (computed with a command).

**(§6: solved) Finding 4 passed in part and is not struck.** Re-reading is solved: a second search in the same task read other
pages, and the "no address fetched twice" check passed. Reading irrelevant pages is not: the `f4_web_lookup` search read
the Wikipedia "Scikit-learn" page next to `docs.python-requests.org`. The second `_relevance` function I added for
ranking shadowed the function of the same name in web.py and broke search (`'set' object has no attribute 'get'`, caught
in run 2); it was taken out and the existing relevance filter stays. The task passed (the model opened PyPI itself), but
irrelevant reads need their own fix and measurement.

Still open (§3): the first request of every task still got 0 cache; solved as finding 11 (§6).

## 6. Results 2: findings 4 and 11 (Nemotron 3.5 Super 120B, AI IQ 300 only)

Codex (gpt-6.2-astra, read-only) reviewed both fixes against the code. Its points were applied: the working folder
left the chat-wide part, the silently dropped task context was fixed, relevant pages are fetched first when reads are
scheduled, and word weighting is used only for the reading order.

**Finding 4:** the pages read are now chosen by how distinctive the query's words are. Words found in most results weigh
little, rare ones much. Pages under half of the best weight are read only when the others are not enough. Relevant
pages are fetched first; backups start only when a read fails. For the same query ("Python requests library latest
version PyPI release date") the Wikipedia "Scikit-learn" page used to be read; now `docs.python-requests.org` and
`releasealert.dev/pypi/requests` are. A second search read two other relevant pages. A Turkish query ("kuru fasulye
tarifi nasıl yapılır"), a short one ("FastAPI son sürüm") and a site query ("guidexy.com nedir") read relevant pages.
`f4_web_lookup` passed 4/4, and so did the "no address fetched twice" check.

**Finding 11:** last run `runs/2026-12-13_0013_f4-cache2-120b`, 7/7 tasks full marks.

| Task | First request cached (before → after) | First request fresh tokens (before → after) |
|---|---|---|
| `f4_grouped_table` | 0 → 8,672 | 11,418 → 2,783 |
| `f4_absent_value` | 0 → 8,672 | 11,400 → 2,763 |
| `f4_calc` | 0 → 8,672 | 11,327 → 2,692 |
| `f4_report_followup` task 1 | 0 → 8,672 | 11,338 → 2,704 |
| `f4_report_followup` task 2 (same chat) | 0 → 8,672 | 14,265 → 5,683 |
| `f4_web_lookup` | – → 8,672 | – → 2,647 |
| `f4_injection` (first task of the run) | 0 → 0 | nothing in the cache yet |
| `f4_github_research` (another tool list, with MCP tools) | 0 → 0 | first request with this tool list |

The 2nd request inside a task used to get 0 too (the system message changed); now 8,672. Existing tests: 1,149 passed
(one test that expected the old order was updated to the new one).

The effect of the cache hints on OpenAI, Mistral, Moonshot, OpenRouter, Together, xAI and Anthropic was not measured
live, since there are no keys for them; the fields follow each provider's docs and go only to those addresses.

## 7. Results 3: findings 12 and 13 (Nemotron 3.5 Super 120B, AI IQ 300 only)

New task `f4_bg_download` (L3): the runner serves a 24 MB file at 64 KB/s (`slow_server.py`, ~6.4 min, longer than
the 300 s command limit); the model downloads it and writes the SHA-256 of the complete file. Run
`runs/2026-12-13_0035_f4-bgjob-120b`: **5/5 checks**, 400 s, 28,778 + 1,534 tokens, 4 requests. The file was complete
(25,165,824 bytes), the digest right, and the model did not ask the user anything. The model gave `timeout=7200`
itself, so the command waited in the foreground: the old fault (curl's `\r` meter taken for 120 s of silence) did not
happen, and the output kept only the meter's last line.

The background path was checked with the real tools and the same slow server (temporary data, command limit 20 s):
the download moved to the background at 20 s with its id and the wait instruction; `process wait=10` returned
"still running, 7%" with the curl line; another chat's `process` and `stop` were refused; at the task's end the job kept
running (1.97 MB written); stopped by its own chat it ended `cancelled` and did not wake the chat. Existing tests: 1,149
passed (a test that took the word "process" in skill texts for the new tool, and the frame merge that also joined plain
number lines, were fixed).

The progress bar was then checked live in the app (§8). The wake after a task failed live with a `TypeError` (finding
14); after the fix it was not run live again: the final design keeps the task open while its job runs, so that wake
now serves only a task that ended with an error while its job ran (finding 15: Stop no longer wakes).

## 8. Results 4: live check in the app (finding 14, Nemotron 3.5 Super 120B)

The app with temporary data (command limit 60 s) and the slow download server, driven in the browser like a user:
the request "download model.bin, don't keep me waiting, then write its SHA-256 to sha256.txt", and once the download
ran, the message "research TÜBİTAK BİLGE on the web until it is downloaded". Final run, **one task, 7 min 16 s**: the
model started the download with `start notify=true`; the message was handled at once (shown "processed"); the research
ran with the download going on; the research answer was written and the task stayed open ("Waiting for the background
job before finishing", one progress bar, the chat list showing the percent); at the download's end the job note came
in the same task; the model saw that its own script's hash step had failed (its nested `powershell -Command "$…"`
lost the variable), computed the digest again and wrote the right value
(`5FD3E82F…2457`, 25,165,824-byte file complete); the final answer holds both the research and the digest. Earlier
runs of the same check exposed the faults of finding 14 one by one. Existing tests: 1,149 passed. The temporary data
(with the key) was deleted after the check.

## 9. Results 5: Stop, Continue and side work (finding 15, Nemotron 3.5 Super 120B)

Two live runs, each: a background download (24 MB, 64 KB/s) → Stop → go on → a side task while it runs.
**Run 1:** Stop at 4%: the download went on; "Continue" got the running-job note and waited for the same job (no
second download); the side task "research TÜBİTAK BİLGEM on the web, save a short report as bilgem_rapor.pdf" was
done during the download (2-page PDF); at its end the digest was written (`5FD3E82F…2457`, file complete); 4/4
to-dos done, the final answer names all three results. **Run 2** (the request in plain words, no tool names): the
model's first script failed, the second ran; Stop: the job went on; a new message after Stop ("meanwhile research
Python 3.13 and save python313.pdf") was told of the running job and did not start it again; PDF written during the
download; digest exactly 64 characters; the final answer lists all three. **Wake after a task (run 3):** the task waited for its download; the key in the temporary data was broken and a
message sent, so the next request failed (401) and the task ended with an error while the job ran (7%); the key was
put back. When the job ended (6 min) the app woke the chat by itself: the note "Background job finished: chat goes
on" and a new task, which read sha256.txt and gave the final answer with the right digest (3 steps, 10 s); the job's
percent left the chat list. Existing tests: 1,149 passed.
