# How AI IQ 300 works

> [Türkçe](WORKFLOW.tr.md) · [README](../README.md) · [Project state](PROJECT_STATE.md)

From the first word to finished, checked work: who asks, who works, with what, and what happens when something goes wrong.

| If you want to know … | Section |
|---|---|
| what belongs to the system | [1. The whole system](#1-the-whole-system) |
| what happens to a message | [2. The path of a message](#2-the-path-of-a-message) |
| who does the work | [3. Who does the work](#3-who-does-the-work) |
| how a team shares a job | [4. A team at work](#4-a-team-at-work) |
| how the result is checked | [5. Checks and delivery](#5-checks-and-delivery) |
| what happens after a stop, a used-up quota or an error | [6. When things do not go to plan](#6-when-things-do-not-go-to-plan) |
| how the context stays small and fast | [7. Context and speed](#7-context-and-speed) |
| where all this is in the code | [8. Where it lives in the code](#8-where-it-lives-in-the-code) |

## 1. The whole system

<p align="center"><img src="../screenshots/diagrams/system-en.svg" alt="Who asks, who works and with what" width="100%"></p>

<details>
<summary><b>The same diagram as Mermaid code</b></summary>

```mermaid
flowchart TB
  YOU["💬 <b>You</b><br/>chat · office · Video Studio · phone"]
  PROG["🔌 <b>Your AI programs</b><br/>Claude · Codex · Cursor · VS Code · Gemini CLI"]
  AUTO["⏰ <b>Automations</b><br/>at a time, or with a message"]
  HUB["🧠 <b>AI IQ 300</b><br/>reads the request · picks who works · checks the result · remembers"]
  YOU --> HUB
  PROG -- MCP --> HUB
  AUTO --> HUB
  subgraph WHO["Who works: alone, as a team or in the office"]
    direction LR
    LOCAL["💻 <b>Local models</b><br/>Ollama · LM Studio<br/>llama.cpp · Colibri"]
    CLOUD["☁️ <b>Cloud models</b><br/>29 providers<br/>one pool"]
    AGENTS["⌨️ <b>Coding agents</b><br/>Codex · Claude Code<br/>Antigravity"]
    LOCAL ~~~ CLOUD ~~~ AGENTS
  end
  HUB --> WHO
  subgraph WITH["What they all work with"]
    direction LR
    TOOLS["🛠️ <b>71 tools</b><br/>files · commands · web<br/>browser · documents"]
    SKILLS["📚 <b>27 skills · 10 roles</b><br/>101 ready tools<br/>of their own"]
    VIDEO["🎬 <b>Video Studio</b><br/>19 templates · 54 sounds<br/>HyperFrames · Remotion"]
    CONN["🔗 <b>Your connectors</b><br/>GitHub · Google · Notion<br/>social accounts"]
    PLACE["📍 <b>Where commands run</b><br/>this computer · WSL · SSH<br/>Codespaces · Dev Tunnel"]
    PHONE["📱 <b>Phone apps</b><br/>Android Studio<br/>Xcode (Mac)"]
    TOOLS ~~~ SKILLS ~~~ VIDEO
    CONN ~~~ PLACE ~~~ PHONE
  end
  WHO --> WITH
  WITH --> DONE(["✅ Sites, apps, documents and films, opened and checked first"])
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef prog fill:#ede9fe,stroke:#7c3aed,color:#3b0764,stroke-width:1.5px
  classDef auto fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef hub fill:#4f46e5,stroke:#312e81,color:#ffffff,stroke-width:2px
  classDef work fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  classDef tool fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:1.5px
  class YOU you
  class PROG prog
  class AUTO auto
  class HUB hub
  class LOCAL,CLOUD,AGENTS,DONE work
  class TOOLS,SKILLS,VIDEO,CONN,PLACE,PHONE tool
  style WHO fill:#16a34a1a,stroke:#16a34a,stroke-width:1.5px
  style WITH fill:#0284c71a,stroke:#0284c7,stroke-width:1.5px
```

</details>

The app runs on your computer. Whoever asks (you, another AI program or an automation), the same models, tools and checks
do the work.

## 2. The path of a message

<p align="center"><img src="../screenshots/diagrams/message-en.svg" alt="The path of a message" width="100%"></p>

<details>
<summary><b>The same diagram as Mermaid code</b></summary>

```mermaid
flowchart TB
  READ["📖 <b>1 · Read the request</b><br/>@agent, /skill, #MCP, mode and place count at once"]
  PICK["👥 <b>2 · Pick who works</b><br/>memory, quota, team or coding agent"]
  READ --> PICK
  subgraph LOOP["3 · The work loop, until the work is done"]
    direction LR
    THINK["🧠 <b>Think and write</b><br/>live in the chat"]
    USE["🛠️ <b>Use the tools</b><br/>several at the same time"]
    CHECK["🛡️ <b>Check what happened</b><br/>file, exit code, tests"]
    THINK --> USE --> CHECK
    CHECK -- "result or exact error" --> THINK
  end
  PICK --> LOOP
  WRITE["💬 <b>You write while it works</b>"] -. "next step" .-> LOOP
  ASK["✋ <b>Your approval</b>"] -. "before risky steps" .-> LOOP
  LOOK{"👁️ <b>4 · Open it and look</b><br/>a sure fault?"}
  LOOP --> LOOK
  LOOK -- "Yes, with its line" --> LOOP
  LOOK -- "No" --> SAVE["💾 <b>5 · Save and answer</b><br/>checkpoint · chat record · memory"]
  SAVE --> DONE(["✅ The answer, its steps and the files"])
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef prog fill:#ede9fe,stroke:#7c3aed,color:#3b0764,stroke-width:1.5px
  classDef auto fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef hub fill:#4f46e5,stroke:#312e81,color:#ffffff,stroke-width:2px
  classDef work fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  classDef tool fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:1.5px
  class READ you
  class PICK prog
  class THINK,USE,CHECK tool
  class WRITE,ASK auto
  class LOOK,SAVE,DONE work
  style LOOP fill:#0284c71a,stroke:#0284c7,stroke-width:1.5px
```

</details>

- **Read the request.** Only the language of the answer is read from your words. No word opens a tool or adds a rule. The model
  sees a short line for each skill and tool group and opens what the work needs (`use_skill`, `need_tools`), so small and local
  models get a short prompt. Every MCP server you switched on reaches the model with its own description.
- **Pick who works.** A local model is loaded only when the memory is enough. A cloud model is checked against its quota.
- **The work loop.** The model thinks, writes and calls tools; what really happened goes back to it. Call syntax never shows in
  the chat. Guards stop endless repeats, babble and rewrites that would lose content.
- **Open it and look.** An answer that only promises work, names files that do not exist or leaves a failed check goes back
  with the real error. This happens a few times at most, so a task always comes to an end.
- **Save and answer.** The chat's record (files, commands, failures) and the memory are written, so the next task starts knowing
  what was done.

## 3. Who does the work

| Way | When | How it works |
|---|---|---|
| **One model** | questions, single files, small changes | one model, local or cloud, runs the whole loop |
| **Coding agent** | larger code work on your own plan | Codex, Claude Code or Antigravity works in its own program; the app's browser, documents, pictures and skills reach it over a bridge, with your approvals |
| **Team (Multi-agent)** | work with several parts | a lead plans, members work at the same time, each on its own model |
| **Virtual office** | the same team, with names and a task board | give jobs, see who does what in 3D, talk to anyone, plan by calendar |
| **Web Factory / App Factory** | a whole site or phone app from one request | eight fixed stages from the plan to the package; with a team, stages 2 to 4 are written at the same time |
| **Automation** | work that repeats | starts at a time or with a message; steps are prompts, tools, conditions, Google, notifications and teams |

## 4. A team at work

<p align="center"><img src="../screenshots/diagrams/team-en.svg" alt="A team at work" width="100%"></p>

<details>
<summary><b>The same diagram as Mermaid code</b></summary>

```mermaid
flowchart TB
  LEAD["🧭 <b>The lead plans</b><br/>whose file it is, what it gives, what it uses"]
  subgraph TEAM["Members work, each with a model, role and tools of their own"]
    direction TB
    BACK["⚙️ <b>Backend</b><br/>a cloud model"]
    PAGES["🖥️ <b>Pages</b><br/>Claude Code"]
    TEXTS["📝 <b>Texts</b><br/>another cloud model"]
    AFTER["🔗 <b>A part that needs the others</b><br/>starts the moment they are done"]
    BACK --> AFTER
    PAGES --> AFTER
    TEXTS --> AFTER
  end
  LEAD --> TEAM
  TEAM --> FINAL["🛡️ <b>The lead goes over it all</b><br/>runs, tests and repairs it"]
  FINAL --> DONE(["✅ One finished project"])
  TALK["💬 <b>You can talk to anyone</b><br/>the work goes on"] -.-> TEAM
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef prog fill:#ede9fe,stroke:#7c3aed,color:#3b0764,stroke-width:1.5px
  classDef auto fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef hub fill:#4f46e5,stroke:#312e81,color:#ffffff,stroke-width:2px
  classDef work fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  classDef tool fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:1.5px
  class LEAD prog
  class BACK,PAGES,TEXTS tool
  class AFTER you
  class FINAL,DONE work
  class TALK auto
  style TEAM fill:#0284c71a,stroke:#0284c7,stroke-width:1.5px
```

</details>

- **The file plan** says whose each file is, what it gives to the others and what it uses of theirs. So parts that belong
  together can be written at the same time.
- **Members see each other's files** as they are written, and can ask each other.
- **The lead repairs, it does not send back.** At the end it runs and tests the whole project and puts right itself what is wrong.
- **What was learned stays.** Each part is measured by its kind of work, and each role keeps short lessons for the project.

## 5. Checks and delivery

```mermaid
flowchart TD
  T["A tool ran"] --> V{"The verifier of its kind"}
  V --> F["File: is the content on disk what was written, does it parse"]
  V --> D["Document: read back, headings, tables, counts, template"]
  V --> R["Command: exit code, an error in the output, a test report"]
  V --> G["Git, pictures, audio / video, browser, workflows"]
  F --> S{"Result"}
  D --> S
  R --> S
  G --> S
  S -->|"PASS"| OK(["The to-do item closes in the same step"])
  S -->|"PARTIAL / FAILED"| FIX["Findings go to the model<br/>repairable or not, what is missing"]
  S -->|"UNVERIFIED"| UN["Could not be checked: never counts as PASS<br/>kept in the chat's record"]
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class T start
  class V,S ask
  class FIX,UN warn
  class OK ok
  class F,D,R,G step
```

- **Documents (make_doc).** The request first becomes a document spec: title, sections and their order, page, word and
  table counts. The document is built into a temp file, read back and checked, then put in place with one rename. A
  broken build never replaces a good file.
  - A full HTML page with no style of its own goes through the template. A page with its own design is left as it is.
  - Tables of the source that are lost in Word / PowerPoint give `TABLES_LOST`. A PDF in the browser's default font gives
    `TEMPLATE_NOT_APPLIED`.
- **Tests.** A test run counts as passed only when its output reports tests that really ran. Results are kept per command
  and scope. A failure is cleared only by a passing run that covers it. Files changed after a pass make the result STALE.
- **To-do list.** Three states: pending, in progress, done. An item closes in the same step as the work that delivers
  it. When the work is on disk and no check failed, forgotten ticks are closed silently.
- **Status block.** A reply that ends with a failed check, a syntax error, or a missing or half-written file gets the
  app's own "not finished" block.
- **Code that uses what was changed.** After a file is written, language servers and compilers look at the code that calls it:
  PHP, Python, JavaScript, TypeScript, Java, Kotlin, C# and Dart. A renamed method or a missing import is named with its line.
- **Pages and screens.** Before the answer the app opens the finished pages itself, tries the forms on a copy and signs in
  where it must. What is wrong for certain goes back to the model; the answer is shown after that, not before.

<a id="4-edge-cases"></a>

## 6. When things do not go to plan

Each diagram follows the code as it is. Blue is where it starts, violet a question, yellow a safeguard, green the result.

### 6.1 You write while the task runs

```mermaid
flowchart TD
  M(["💬 You write while the task runs"]) --> Q["The message waits in the queue, in sight"]
  Q --> T{"Who is working?"}
  T -->|"One model"| O["It reads the message at once while it thinks,<br/>or after the file or answer it is writing"]
  T -->|"A team"| L["The lead answers beside the members<br/>the team's work goes on"]
  T -->|"Codex, Claude Code"| C["It gets the message with the result<br/>of its next step"]
  O --> G(["The task goes on with your message<br/>what is finished stays"])
  L --> G
  C --> G
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class M start
  class T ask
  class G ok
  class Q,O,L,C step
```

- **Claude Code and Codex** get a message, pictures too, after the step they are on, within the same task: nothing is cut, so there is no "Read now" button. The model answers first, under that message, and then works on. For Antigravity **"Read now"** waits up to 20 seconds for its next app tool; only then is the turn cut. While a team works it
  is never cut: the lead answers beside it.
- A message that was not read when you press Stop goes back to the message box.

### 6.2 Stop in the middle of a task

```mermaid
flowchart TD
  S(["⏹ User presses Stop"]) --> C["The model stream is cancelled"]
  C --> K["Cleaned up at once:<br/>pending approvals · visible browser ·<br/>running commands · this task's servers"]
  K --> R["Running steps are marked stopped<br/>the steps done are kept for Continue"]
  R --> L["Chat ledger records the task as cancelled"]
  L --> M(["Message: Stopped<br/>buttons: Continue · Undo this task's file changes"])
  M -->|"Continue"| RES["Resume: the record of done steps<br/>goes to the model, nothing is redone"]
  M -->|"Undo"| U{"Is the file still exactly<br/>as the task left it?"}
  U -->|"Yes"| B["Put back: old content restored,<br/>new files removed, deleted files back"]
  U -->|"No, changed since"| KEEP["Left as it is and listed"]
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class S start
  class U ask
  class KEEP warn
  class M,RES,B ok
  class C,K,R,L step
```

- **Undone:** files changed by `write_file`, `edit_file` and `delete_file`. The state before the task's first change to
  each file is kept for the last 5 tasks of the chat.
- **Not undone:** changes made by shell commands (a build, `npm install`, a script). In a project, the git time machine
  under Files covers those.
- A file the user (or a later task) changed after the task is never overwritten by an undo.

### 6.3 Two agents change the same file

```mermaid
flowchart TD
  A["Agent A writes app.js"] --> V["The app notes app.js version 2, written by A"]
  B["Agent B (read version 1) rewrites the whole app.js"] --> CHK{"Did B see version 2?"}
  V --> CHK
  CHK -->|"No"| REF["Refused: changed by A after you read it<br/>read it again, change only your part"]
  REF --> RD["B: read_file, then edit_file"]
  RD --> LOCK
  CHK -->|"Yes"| LOCK["Per-file lock: one writer at a time"]
  LOCK --> AT["Atomic replace: temp file, then swap<br/>bytes on disk checked; old content back on a mismatch"]
  AT --> OK(["Both changes are kept"])
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class A start
  class CHK ask
  class REF warn
  class OK ok
  class V,B,RD,LOCK,AT step
```

- `edit_file` and `write_file append` always apply to the file as it is under the lock, so they never lose another
  agent's change.
- A full rewrite is refused only when another agent **of the same task** changed the file after this agent last read
  it. A later task of the chat is not a parallel writer.
- The rewrite goes through on the third try, so a file too big to read whole is never a dead end. Its earlier version
  is in `.aiiq/backups`.

### 6.4 The model changes in the middle of a task

```mermaid
flowchart TD
  E{"Quota out, provider busy<br/>or connection dropped"} -->|"Multi-model on, auto switch"| P["Pick the most available pool model<br/>(at most 3 switches per task)"]
  E -->|"Off"| W["Wait and retry the same model<br/>or stop with a resumable error"]
  P --> H["Same conversation + handover note:<br/>exact to-do list, items marked [x] are done"]
  H --> D["Record of calls already made<br/>+ files written (they exist on disk)"]
  D --> G["Repeat guards: the same call with the same result<br/>is not run again"]
  G --> CUT{"Was a file being written?"}
  CUT -->|"Yes"| SV["The written part is saved<br/>the new model continues with append"]
  CUT -->|"No"| GO(["The new model continues from the current item"])
  SV --> GO
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class E,CUT ask
  class GO ok
  class P,W,H,D,G,SV step
```

- **The backup model** (Settings > Models) can take a whole chat over, also when Codex, Claude Code or Antigravity cannot go on,
  or when one of them is the backup. It reads the chat, the files and the to-do list.
- In a team another model gets the part, together with what the first one did and agreed with the others.

### 6.5 A fix that does not work

**There is no circuit breaker.** Errors are part of coding, so a number of failures never stops a task or switches off
the file and command tools. What the app prevents is the *same* thing happening again and again.

```mermaid
flowchart TD
  F["A tool call fails"] --> S1{"The exact same command failed twice<br/>just now and no file was changed since?"}
  S1 -->|"Yes"| NR["Not run a third time:<br/>change the route, not the flags"]
  S1 -->|"No"| S2{"The same calls, on the same files, with<br/>the same result for the 6th time?"}
  S2 -->|"Yes"| CL["A real loop: tools are closed, the model writes<br/>what was done and what blocks the rest"]
  S2 -->|"No"| ON(["The model sees the exact error and keeps working"])
  NR --> ON
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class F start
  class S1,S2 ask
  class NR,CL warn
  class ON ok
```

- **Test, fix, test again is not a loop:** the content of the files counts. The same call on changed files runs normally.
- **A tool that is not needed for the work itself** and fails three times with the same error on the same files waits until
  something changes. File, command and read tools are never closed for that.
- **A command waiting for a key press** (`Ok to proceed?`) is recognised, and the model is told how to run it without a question.
- **The step limit** (Settings > Agent and security, 60 by default, unlimited possible) ends the task; "Continue" resumes it
  with the record of what already ran.

### 6.6 A file write is cut off

```mermaid
flowchart TD
  W["The model is writing a big file"] --> CUT{"Was the stream cut off?<br/>connection · output limit · stop"}
  CUT -->|"No"| OK(["The file is written in one go and verified"])
  CUT -->|"Yes"| ST["The written part goes to a staging file<br/>.aiiq/partial · with its hash"]
  ST --> KEEP["The working file is left alone"]
  KEEP --> CONT["The model writes the rest"]
  CONT --> JOIN["Both parts are joined and syntax-checked<br/>then written to the file in one atomic write"]
  JOIN --> OK
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class W start
  class CUT ask
  class OK ok
  class ST,KEEP,CONT,JOIN step
```

A partial write never replaces the working file. A `git add .` in the same reply cannot commit a half-written file.

### 6.7 The model calls a tool it was not offered

```mermaid
flowchart TD
  C["The model calls a tool whose group is closed<br/>(e.g. make_doc while docs is closed)"] --> K{"Does the app have such a tool?"}
  K -->|"Yes"| O["Its group opens and the turn is asked again once<br/>(once per tool)"]
  K -->|"No"| N["The model is told the list of tool names"]
  O --> GO(["The model can call the same tool this time"])
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class C start
  class K ask
  class GO ok
  class O,N step
```

A provider's "tool not in request.tools" refusal is handled the same way; native tool calling is not switched off.

### 6.8 The computer or the app shuts down

The record of the task is on the disk. "Continue" goes on from there: finished team parts are not run again, written files
stay. If you switch it on (Settings > Agent and security), the task goes on by itself at the next start, with at most two tries
and only within a day.

## 7. Context and speed

- **One threshold for every model:** Settings > Context says at how much of the window a long chat is shortened (80 % at first).
  Before that, only old tool results get shorter. Files the model has read or written stay whole as long as there is room.
- **Local models:** the window set in the model picker is the limit. Old steps are shortened together and rarely, because the
  computer has to read everything after a change again.
- **Cache:** the system prompt and the tool list stay byte for byte the same for the whole task. What changes goes at the end of
  the request, so local servers and cloud caches do not read the prompt again.
- **Coding agents** go on in their own session; earlier messages are not sent again.
- **Task budget:** a limit on tokens, tool calls and minutes (Settings > Agent and security). When it runs out, the model
  writes what is done and what is left, and "Continue" goes on.

## 8. Where it lives in the code

| Step | Module |
|---|---|
| Messages while the work goes on | `agents/steering.py`, `backend/app/office_talk.py` |
| Codex, Claude Code and Antigravity as the main model | `agents/external_main.py`, `backend/app/cli_agents/`, `backend/app/agent_bridge.py` |
| The backup model, going on after a shutdown | `agents/backup.py`, `agents/auto_resume.py` |
| The lead's rule, the file plan, what a role learned | `agents/lead_rule.py`, `agents/fileplan.py`, `agents/experience.py` |
| Virtual office | `backend/app/office.py`, `office_team.py`, `frontend/src/office/` |
| Web Factory, App Factory | `agents/factory.py` |
| Automations | `backend/app/workflows/` |
| Skills, roles and their ready tools | `skills/`, `agents/`, `skills/kit.py` |
| Code that uses what was changed | `tools/langserver.py`, `tools/code_links.py` |
| Opening the finished pages and screens | `agents/handover.py`, `tools/pagewalk.py`, `tools/appwalk.py` |
| Video Studio, sound, local image models | `backend/app/video_studio.py`, `tools/sfx.py`, `backend/app/image_models.py` |
| The app as an MCP server | `backend/app/mcp_server.py` |
| The pictures of this page | `docs/make_diagrams.py` |
| Reply language, answer checks | `backend/app/agents/checks.py` |
| Groups a skill opens, an unoffered tool | `agents/tooling.py`, `agents/orchestrator.py` |
| MCP servers and the MCP section sent to the model | `backend/app/mcp_client.py` |
| Tool verifiers (PASS / PARTIAL / FAILED / UNVERIFIED) | `backend/app/verification/` |
| Building documents and checking them by read-back | `tools/docs_gen.py`, `tools/doc_check.py`, `tools/doc_tools.py` |
| Test evidence, status block | `agents/evidence.py` |
| Working memory | `agents/workmem.py` |
| Writes that were cut off | `tools/staging.py` |
| System prompt (identity, rules, capability map) | `agents/prompts.py`, `agents/prompting.py` |
| Run loop, final checks | `agents/orchestrator.py` |
| One streamed turn, stalls, loops | `agents/streaming.py`, `agents/stream_parser.py` |
| Running tools, to-do list, repeat guard | `agents/tooling.py` |
| Output guards (repeat, babble, word salad) | `agents/guards.py` |
| Checkpoints, resume, cut files | `agents/continuity.py` |
| Chat ledger (what earlier tasks did; `recall`) | `agents/ledger.py` |
| File locks, atomic writes, parallel-change check | `tools/safe_io.py` |
| Undo of a task's file changes | `tools/undo.py` |
| Recurring-error notes, repeat guards | `agents/tooling.py` |
| Handover after a model switch | `agents/continuity.py` (`_handover`), `agents/orchestrator.py` |
| Agent teams | `agents/team.py` |
| Providers, routing, quotas, model families | `llm/providers.py`, `llm/router.py`, `llm/usage.py`, `llm/families.py` |
| Call form, thinking and sampling from the model's own template | `llm/template_facts.py` |
| Only the changed context is sent | `agents/context_delta.py` |
| Memory notes at the end of a task | `agents/memory_keeper.py` |
| Where commands run (WSL, SSH, Codespaces, Dev Tunnel) | `backend/app/places.py` |
| Local programs, shared model pool, reading ahead | `llm/localservers.py`, `llm/localpool.py`, `llm/warm.py` |
| RAM / VRAM guard for local models | `llm/memguard.py` |
| Colibri engine (experimental) | `llm/colibri.py` |
| Tools (files, shell, web, browser, docs, media, diagrams, system) | `backend/app/tools/` |
| Chat, diagrams, previews | `frontend/src/components/` |
