# Release notes

**English** · [Türkçe](CHANGELOG.tr.md) · [README](README.md)

What each AI IQ 300 version brought, newest first. The full state of the project is in [PROJECT_STATE.md](docs/PROJECT_STATE.md).

## New in v1.8.4 (clearer MCP tool texts)

- **Similar tools are told apart:** other AI programs now read at each of 11 tools when to take it and which neighbour is meant for the rest: web search, research and reading a page; the computer's overview, its hardware and its phone tools; one model, several models, a team, a coding agent and the list of models.
- **Nothing else changes:** the 71 tools work as before, with the same names, parameters and permissions. The app's own models keep their texts.

## New in v1.8.3 (security fixes)

Update if you add MCP servers that others run, or open projects and files that come from others.

- **Signing in to an MCP server (critical):** a hostile server could answer "Sign in" with an address that ran code with the rights of the app. Only http and https pages are opened now.
- **MCP servers cannot send the app to your own computer:** a server on the internet could make the app call addresses on this computer while connecting or signing in. That is refused, also after a redirect. A server you add by its network address (192.168…) that announces its sign-in as `localhost` is refused too: add it as `localhost`.
- **Network paths of other computers** outside the working folder are refused before they are opened, also when they are written as a picture in a message to a coding agent.
- **A downloaded video project** could write a file outside its folder through a text colour; colours are checked now.
- **Seven text patterns** could freeze the app on a specially made text; they answer in milliseconds now.
- **Small:** a font whose path has an apostrophe no longer breaks the video, and the security skill also sees `<SCRIPT>` in capitals.
- **MCP tools described more clearly:** each says when to use it and what it returns; tools that can delete say so.

## New in v1.8.2 (video studio preview)

- **Ready parts play in the Video Studio preview:** videos on a layer, among them the titles, price tags and captions of the 19 templates, stood still at their first frame, so the texts were not to be seen before the render. They now run with the timeline, stop with it and follow when you move it; past their own end they are gone, as in the finished video.
- **The Run button of an automation has its name on phones:** only the picture was there, so screen readers had nothing to say.
- **The About page** shows the right number of MCP tools (71).

## New in v1.8.1 (social media, start to finish)

- **Every model knows your accounts:** the YouTube, TikTok, Instagram, X and LinkedIn accounts you are signed in to stand in the list of every model, like MCP tools, with the account's name. Sign in, sign out or change the account and running work learns it at once. The same for cloud and local models, Codex, Claude Code, teams, the office, automations and connected MCP programs.
- **The model starts the sign-in:** when a job needs an account that is not connected, it opens the site's sign-in window; you sign in and it goes on.
- **New tool `social`:** posts and uploads videos with your OK, reads followers, views, likes and how often an account posts, compares competitors in one table, searches a topic, and reads your own statistics, comments and messages. On LinkedIn also people, companies and jobs. Tables are saved as CSV or JSON.
- **Ready tasks in the office:** content plan, competitor report, account review, publish a video, write a post, answer comments, LinkedIn, weekly statistics; the team and the time are set.
- **Two new automations:** a weekly look at competitors, and a daily post draft that waits for your OK.
- **The About page** no longer squeezes the developer's text in a narrower window.

## New in v1.8.0 (messages to a working coding agent)

- **Write to Claude Code and Codex while they work:** your message, pictures too, is read after the step they are on, within the same task. A message with a picture used to wait until the task was over, and "Read now" cut the task after 20 seconds; nothing is cut for these two any more.
- **The answer stands under your message:** the model answers first and then works on. The answer stays there; before, the next thought took its place.
- **Live thoughts in the chat:** what a coding agent thinks flows in the chat as it does in the office. The box used to stand still at the first sentence.
- **Right numbers:** the speed of Claude Code no longer jumps to thousands of tokens per second, and the totals of the MCP tool `ask_models` tell input and output of coding agents apart.
- **Your own pictures** sent during a task are no longer listed as files the task made.

## New in v1.7.9 (social accounts open in a real browser window)

- **Social accounts open in a real browser window:** robot checks and two-step codes stopped in the picture of the page inside the app. The sign-in page now opens in a normal window of the app's browser; it closes by itself when you are in. Where no window can be shown, the page still opens inside the app.
- **Your own Chrome or Edge** can be the browser too (Settings > Web and media); that window you close yourself.
- **WORKFLOW and the README picture redrawn** for the present version.

## New in v1.7.8 (skills with strong tools, video templates and sounds, Android Studio and Xcode, setup fixes)

### Skills and roles

- **All 27 skills and 10 roles are rewritten and bring 101 tools of their own:** one command (`python skills/kit.py`) runs every one of them. Single models, teams, the office, Codex / Claude Code / Antigravity, cloud and local models and connected MCP programs get the same tools.
- **web-design:** 22 ready sites (bakery, restaurant, shop, florist, clinic, hotel, estate agent, law office, software, wedding ...), 6 admin panels, 9 looks and 21 single parts (dialog, upload, date range, carousel ...), with checks for access, forms and speed.
- **New: app-design** (app screens you can tap through) and **sound**. seo, security, code-review, docs, git, marketing and the others have real checks and makers in place of advice.
- **The skill packs of others are gone from the setup:** what was worth learning was written anew for this app; sources in [SKILLS.md](docs/SKILLS.md).
- **A lighter list:** a model sees one short line per skill, picks by itself, and gets the full text and the tool list only then; skills name the ones they work with.

### Video, sound and pictures

- **19 video templates** (upright and wide): app promo, product launch, sale, travel, news, testimonial, before / after, top list, numbers, how-to, chat story, YouTube intro and end, a stick-figure story. Fill in a short form and the studio makes a project you can edit.
- **HyperFrames, Remotion and OpenMontage** work inside the video studio when they are installed.
- **54 sound effects** made on your computer, search for free recordings with the maker's name kept, and ElevenLabs sound effects with your key.
- **26 voice effects** (telephone, robot, monster, stadium ...) and **13 moods** for voices that cannot act themselves. Cues like `[sighs]` and `[whispers]` now also work with Piper, Kokoro and the other local voices.
- **Local image models:** Settings > Web and media > Images and video shows the installed models, searches Hugging Face for others that fit, installs and removes them, and tries them with picture, time and details.

- **A chat inside the Video Studio:** beside the timeline, with the model, its effort and thinking as in the main chat. What the model changes shows on the timeline while it works.
- **The media box** has a right-click menu: preview, mark several, delete (it says where a file is in use). A chat can hold several video projects.
- **HyperFrames effects** have a right preview picture; building pieces that show nothing alone say so.
- **Several sounds under an answer are one list** with play, seek, download and voice change, instead of a tall player for each; several videos stand side by side.
- **Pollinations can be switched off;** while it is off nothing is sent there.
- **A video that stands still is started again:** when ffmpeg makes no progress for 150 seconds it is ended and run once more. HyperFrames films with several videos no longer stop with a missing frame.

### Teams and connections

- **Several office teams:** save named teams from your people and choose one in every chat and every office job. People and teams can be deleted; a deleted person no longer comes back.
- **Social accounts (Settings > Connections):** sign in to Instagram, TikTok, YouTube, LinkedIn and X on the site's own page in the app's browser. The models know the connected accounts and ask before they post. No password is stored. Google may refuse the sign-in inside an app's browser.
- **MCP servers** show the name and text of what is already installed when you add tools to a person.

### Phones

- **Android Studio works along:** its SDK, JDK, Gradle, Flutter and virtual phones are taken over, Settings > Modules names the version it found, and a project opens in Studio.
- **iPhone apps with Xcode (on a Mac):** simulator, build, tests, install, start and screenshot through the same tool. Not tried on a real Mac yet.

### Coding agents

- **Codex, Claude Code and Antigravity can be image and fallback models,** and their cards show the signed-in account and the plan.
- **The quota is read fresh** when you press Sync.
- **They write live:** thinking, steps and the answer of Codex and Claude Code appear as they come, in the chat, in teams and in the office.
- **Codex goes on when its own app holds the session:** the work continues in a copy of the conversation.
- **A task you stopped no longer lowers a model's grade** on the Model performance page.

### Setup and modules

- **PHPStan is installed on a first setup:** the PHP step ran before the Python environment it uses. When it is missing, running the setup again now installs it too.
- **The .NET SDK and the local image engine have their name and text** in the setup wizard in 8 languages (it showed `m.dotnet` and `m.imagegen`). .NET joined the Developer and Everything presets.
- **Settings > Modules** also shows and installs updates of PHPStan, the .NET SDK and stable-diffusion.cpp.
- **SearXNG** set up over an old container refused every search with 403; its settings file is now repaired by itself.
- **Fetch, ElevenLabs and the other `uvx` MCP servers** also start when the app was opened from the setup program (`os error 448`).
- **Seda TTS** installs again (it did not work with `tokenizers` 1.0).
- **One calculation for the setup's progress:** the percentage, the step's bar, the bytes and the time left move together. SD-Turbo no longer downloads under a step at 100 % and a total at 77 %. A short dip in speed does not lengthen the time left; when the speed stays low, the time is corrected once.
- **The Android parts have their own rows:** SDK, JDK, Gradle, Kotlin, cmdline-tools, emulator and virtual phone (AVD) are each found and ticked; the ones that depend on each other are chosen and removed together. What was on the computer before shows its path, and the app does not delete it.
- **cmdline-tools are found in any version folder** (only `latest` was looked at). New variables: `AIQ_CMDLINE_TOOLS`, `AIQ_AVD_HOME`.
- **No Gradle nobody needs:** because of an `android-37` in the SDK the automatic update fetched Gradle 9.6.0 and used it in place of your 8.13. Now only the Gradle of the level new projects use, or of one you switched on, is fetched; it goes into your own Gradle folder when you have one, else into `data/mobile/gradle`.
- **The models see every Android level:** `paths.json` lists every installed Gradle and every level in the SDK (35, 36, 37) with its target SDK, build tools and Gradle. A tried version set for Android 35 was added.
- **The Windows uninstaller leaves nothing of its own:** `backend`, `setup_kit`, cache folders and the skill packs it installed are removed, and programs the app left running are closed. Files you added stay; chats and settings go only when you say yes.

## New in v1.7.7 (messages while the work goes on, documents with their own design, talking to the app)

v1.7.6 was not published on its own: this release brings both, the section below included. Findings 809–1442 of the check: three are left, one needs an emulator and two a signed-in ElevenLabs account. 1,060 tests pass. Factories and the office were tried with real models; the last changes to messages and to Stop were tried end to end with a stand-in for the Claude Code program.

### Messages and Stop

- **A message reaches the manager while it works:** also when Claude Code leads. It arrives at the next step; with Codex and Antigravity when they next use one of the app's tools.
- **"Read now" no longer cuts the team:** while members work, the manager answers beside them and the work you asked for goes on with the team's result. Without a team the turn is cut only when no step comes within 20 seconds, and the work goes on from where it was.
- **Answered messages leave the queue,** in the chat and in the office.
- **Stopped means stopped:** members of a stopped task no longer look as if they were working, in old chats too.
- **Closed in the middle:** when the app ends during a turn of Codex, Claude Code or Antigravity, their session is kept and "continue" goes on in it.

### Android tools that are already there

- **Android Studio is found by itself, on any drive:** the app and the setup wizard read Studio's own settings and find its SDK, virtual devices, JDK, Gradle, Flutter, Kotlin compiler and Maestro. What is there is used, only what is missing gets installed.
- **The right Java:** new Android Studio versions bring Java 25, which Gradle 8.13 cannot run on. A JDK 21 or 17 is preferred, and JDK 21 is installed when there is none.
- **The AIQ_ variables mend themselves:** a path that is gone is replaced at the next start, a valid one you set yourself stays.

### Teams, office and factories

- **The manager hands out, tests and repairs:** in a factory it writes only a short plan, the shared files belong to the members. In a real run the team started after 57 seconds instead of three minutes. At the end the manager tries the result on computer and phone and puts right what it finds itself; parts no longer travel back and forth.
- **Nobody waits for a report:** a waiting member starts as soon as the file it needs exists.
- **A busy or silent provider** no longer holds the team up: the member goes on with another model and its card says so. A coding agent that thinks for long is no longer cut off.
- **Tokens told apart:** every card shows cached, new and output tokens.
- **One job at a time:** jobs planned in the office wait for the running one, also after a restart or while a plan's quota is used up.
- **Office cards redesigned:** the cards over the heads, a person's page, the lead's file plan and the results.

### Documents

- **A design of its own:** Word, PDF and PowerPoint take the brand's colours and a layout without a cover, so an invitation no longer looks like a report. Alignment, boxes, nested tables and SVG drawings arrive in Word as they were written.
- **Length as you asked:** say how many pages you want; the model is told how many are there and adds only the missing part.
- **You see the text while it is written,** and the model can look at the slides it made.

### Talking, video and ready tools

- **Voice conversation:** the headphone button in the message box. Speak; the answer is read aloud and then the app listens again.
- **Video programs:** HyperFrames, Remotion and OpenMontage install completely in Settings > Modules and work together with the app's own video editor through one guide.
- **Ready tools:** skills and roles bring small tested programs: page skeletons, icons, fonts, page checks, project checks. Every model, team and coding agent gets them.

### Editor, browser and MCP

- **Editor or browser on the left, chat on the right:** the open file is a chip in the message box; command output, recent chats and bookmarks are in the chat.
- **Built-in browser:** signing in to sites works, with computer, tablet and phone sizes; Jinja templates open as a page.
- **Adding an MCP server:** the window finds out by itself what an address needs (sign-in, key, OAuth client). Search results can be sorted and filtered.
- **Search boxes** in the cloud API list and in your MCP servers.
- **Antigravity sign-in:** when Google asks for a verification the page opens with one button.
- **Task records** are cards: files, errors with their reason and what is left.

### Checks

- **Only certain faults are reported:** syntax errors, missing files, measured overflow and contrast, 404s and script errors. Opinions about the look no longer start by themselves; the model looks with `look_over` when it wants to.
- **Each error on the step that made it:** C# and Dart joined PHP, Python, JavaScript, TypeScript, Java and Kotlin. Columns that do not exist, files that are never loaded and calls to removed functions are found at once.
- **Pages behind a sign-in are opened too,** and forms are sent on a copy.
- **About 30 refusals and wrong hints are gone:** correct commands, searches, edits and Git steps are no longer turned away or called failed.
- **Faster:** a screenshot takes under a second, files are searched beside the chat instead of stopping it, and code is read again only when it changed.
- **Security:** a link inside a model's thoughts could run code in the app's window; closed. The axios package is updated.

## New in v1.7.6 (the virtual office, pages checked by picture, nothing forgotten)

Findings 460–808 of the check are closed. Tried with real models: the last team built a three-page site in 710 seconds without a failed tool call.

### The virtual office

- **Office page:** the running team works in a 3D office below Automations. Every person is a real agent; work, finished parts and faults that go back fly from desk to desk as paper planes (its colour says what it carries), screens show the real steps.
- **Your own team:** people with a name, a face, a role, a model and a note. Roles have duties you write yourself; choosing the kind of job puts the right team together.
- **Opening meeting:** when you give a job, the team goes to the meeting room. The manager plans it and hands out the parts there, then everybody returns to their desk. The meeting does not hold the job up.
- **The opening meeting is alive:** the manager explains at the table, the screen and the whiteboard; the team speaks, takes notes and nods.
- **Meetings and questions:** the manager calls the team into the meeting room, they answer each other, the decision goes into the team's memory. Members ask each other while they work and wait for the answer.
- **Calendar:** the board is a real calendar (month and week). Press a day for its jobs, people, times, files and results. Give a new job a date and an hour and it starts by itself; without one it is saved with the present moment. Nothing can be planned into the past.
- **Regular follow-up belongs to a job:** on duty, morning meeting, evening summary and weekly report work for the job you choose only (off by default). Automations have the step "Give the team a task".
- **Changes on a person's card count at once:** name, model, thinking level, role and note also apply to work that is running, the whole team learns of them, and the voice says the new name.
- **New team chat:** talk, meetings, handed-over files and results in one readable thread, with a recording of a real job to watch.
- **Answers at once:** write to the manager, one member or everybody; they answer within seconds and the work goes on. A change you ask for joins the next step, and your message says so. Something separate asked of a member (research, for example) is done beside its part.
- **After the end too:** "Go on with the task" continues in the same chat with the same team; the earlier talk stays, also after the app was started again.
- **Every step open:** press a person for all steps; each one opens: what it thought, did and got. They stay after the task is over.
- **The manager checks the work:** it looks at the report and the files of every part that ends and writes the finding into the chat. What is missing goes back to its maker, and the next person starts after that. Whoever is stuck is asked why. The to-do list is ticked as the parts end.
- **A fault goes back to its maker:** whoever tests does not repair the work of others. It goes back with a report, the maker puts it right and the tester looks again. After three rounds the manager decides.
- **Everybody asks everybody:** members ask each other and the manager, the manager asks the working team; answers take seconds and the work goes on. Say "ask the team" and the manager asks and sums up for you.
- **Reports in full:** a long report of a member keeps its end; you and the manager see all of it. The report window is new: who wrote it, clean tables, the files and a copy button.
- **Live thoughts:** what a thinking model thinks runs along as it is written, in the person's work flow and on the task board.
- **The look of the main chat:** texts, thoughts and steps in the office show Markdown, formulas and coloured code blocks.
- **The manager's model:** chosen on the Team page; it is the main chat's model, so changing one changes the other.
- **Team memory grouped by task:** the jobs on the left, the decisions and lessons of the chosen one on the right, or by kind, with a search. The team's project is chosen from a list you can search.
- **New task board card:** the team's messages are a readable chat, members open to their steps and reports.
- **Run the team from there:** new task, team, message to one member, approval, stop one member or all. Every window and the phone stay in step.
- **Members:** every active cloud model, coding agent and single model of a coding agent (Claude Haiku, for example) can be chosen. When your choice cannot be used, the office says which model works instead. A model of this computer only leads.
- **Short job names:** a job given without a name gets a short, clear one.
- **Jobs in the office:** the newest stand at the top, the full list opens from the chat's title, on the phone too. Older jobs are in the History window: search them and bring any back to the office.
- **Sounds in the office:** short sounds for a job that starts, the meeting, paper planes, a finished part, a question, an approval and the end. They can be turned off and set louder or softer.
- **Voices in the office:** choose a voice for every person and the manager. When you switch it on, they say a short sentence when work starts, is handed over and ends.
- **Office camera:** after focusing on somebody, "Show the whole office" brings the view back. Every finished part goes to the lead by paper plane.
- **One name and one face:** a team member looks the same in the chat and in the office. New faces and figures, and people without work read, talk, drink coffee or take a walk.
- **New office:** new people and movements, centred on every screen; the person's card shows what the model can do and only the thinking levels it has.
- **Light:** draws only when something changes, nothing when the page is closed. List view, dark theme, eight languages.

### Checked by picture

- **Every page and screen is checked by picture:** before the work ends each page is opened on a computer, a tablet and a phone, and each screen of an app on the emulator; a model that sees names the faults with the fix. Works with a single model, several agents, a team, the office, the factories and the coding agents; over MCP the tool is `look_over`.
- **Every fault reaches whoever made it:** the picture check's list goes to the maker of the page whole and in your language. The browser shows a PHP error as its full sentence; sending an empty form and style names that do not match are checked too.
- **Pictures are checked:** a model that sees looks at every generated picture and every screenshot, on its own, and says what is wrong and how to put it right. In the chat, in teams, with coding agents, local and cloud models.
- **Pictures:** a model that cannot see gets a full description from one that can, in the chat, in the middle of a task and for screenshots.

### Code and faults

- **Every written file is checked, in every language:** PHP, Java, Kotlin, JavaScript, TypeScript and Python, also what Codex or Claude Code wrote. 31 of 31 planted faults are found (14 before), with no false alarm in three large open-source projects.
- **The site is opened before the task ends:** the app follows every link in a real browser on a copy of the project and gives the model each error with file, line and code: server errors behind a 200 page, script errors, missing pictures, pages without a style sheet.
- **Forms are tried too:** before a task ends the app sends every form of the site once, on a copy, and gives the model each error with its line.
- **A database that fills itself is found:** when opening a page adds the same rows again, the model is told which tables grew. A PHP query that is prepared but never run is reported with its line.
- **Errors with their place:** the failing line and its code come with every failed command, build or page, in all languages, also for Gradle and PowerShell.
- **Servers and devices are known at every moment:** the model sees which server and emulator is up. A server the app closed starts again by itself when it is needed. An Android app that crashes when it opens is reported with its cause and line.

### Models, memory and speed

- **Long projects without forgetting:** a model keeps every file it wrote whole in view until its window is really full; a changed model in the same chat sees them too. Holds for the chat, the team, the office, coding agents and local models.
- **A thinking level everywhere:** chosen for the manager, each member and an automation's AI step, or switched off. What you choose in the chat holds wherever that model works: team, automation, MCP, coding agents.
- **Shorter thinking:** when you chose no level, Nemotron models work at medium and GLM 5.3 at high (both used their highest before). Nemotron wrote the same file in half the time, GLM in a sixth.
- **A model's family decides everywhere:** the call form comes from the model's own template, whatever its name is, in the chat, the team, the office and over MCP.
- **Models of this computer are faster:** on processors whose cores all run two threads, every thread works now (measured on a 6-core i5 with gpt-oss 20B: reading 52 to 65, writing 15.8 to 18.1 tokens per second). A model that cannot stop thinking keeps one level for the whole chat, so its prompt is not read again.
- **gpt-oss on this computer works in its own format:** the app writes and reads it itself. Files appear while they are written, a call with one odd character is no longer lost, and earlier files take less than half the room.
- **Local models remember the last task's files:** they answer about them without opening them again.
- **No second model before the first one's memory is back:** the next one waits until the memory is free.
- **Everybody knows the computer:** team and office members are told the system, the shell and the installed programs too.
- **Teams outside the office:** the models you tick really get work, the part everybody builds on runs first, and a small slip in the manager's call no longer costs the team. A ten-page site took 315 instead of 930 seconds.
- **Skills reach the team:** the manager picks the skill with the part, and its steps go to the member at once.
- **Pictures, voices and videos by the team:** members open these tools by themselves.
- **Up-to-date searches:** years and product names a model remembers from its training no longer steer a search, and every result carries its date.
- **Browser steps in one go:** the model plans first; opening a page, filling its form and sending it is one step.
- **The browser no longer waits for nothing:** when nothing on the page loads or changes, waiting for a text ends after 5 seconds instead of 15. A batch no longer sends the model the same page twice.
- **Long tasks:** no sleep while a task runs, a longer wait for approvals (2 hours, a setting), and a task cut off by a restart can go on by itself (off by default).

### Skills, video and Android

- **Skill packs:** eight collections by others, added, updated and removed in the setup manager and on Settings > Modules: Modern Web Guidance, Strix, Marketing Skills, AIQ Claude SEO, GEO SEO, Context7 Skill, AIQ Claude-Mem and AIQ Claude Code Setup. Every model uses them, in the chat, in teams, in coding agents and over MCP; only the part that is needed is read.
- **Video programs:** HyperFrames, Remotion and OpenMontage as modules; ffmpeg comes with them. The video skill picks the right way for the job.
- **Our own skills renewed:** those that did the same work were joined (31 to 22, agents 12 to 10); old names still work. The design skill for websites, admin panels, member pages and apps was written anew.
- **Tests first, the answer last:** pages, screens and design are checked and repaired before the closing text.
- **The factory list moves by itself:** a stage is ticked when its work is really there: files written, tests passed, app file made, app on the device, flow passed. It stood at 1/8 until the end before.
- **Android tools are found:** the installed SDK, JDK, Gradle and Flutter are on every command's path and have names of their own (`AIQ_ANDROID_HOME`, `AIQ_JAVA_HOME` and others). Flutter's NDK comes with the Flutter module, so the first build no longer waits for it.
- **The file plan:** when work is split, the lead first writes whose each file is, what it gives to the others and what it uses. The app names what is missing, nobody can write somebody else's file, and nobody waits for common files: all start at once. A single model and MCP programs use the same plan.
- **The lead works while the team works:** it checks a finished part at once and gives a fault back to whoever made that file. An account and password named in the request are tried before the work counts as done.
- **No message stays unanswered:** members and the lead answer within seconds without leaving their work; under each message stands sent, read or answered.
- **Pages behind a sign-in are checked too:** the app signs in on a copy of the site and opens and photographs pages such as the profile and the panel.
- **One model can do several parts:** the lead chooses the number of parts by the work, not by the number of models.
- **The lead's rule:** a fault goes back to its maker once; what is still wrong the lead repairs. A new request is handed out again.

### The app

- **Steady clocks:** the seconds no longer jump and the speed badge no longer vanishes; decimals are written as your language does.
- **Links and pictures in the chat:** a link shows the site's icon and a short name, a pasted picture is a small picture; right-click to copy or save it.
- **Chats and projects in two tabs,** and long lists everywhere come a page at a time.
- **Settings redesigned:** one clear column on every page; model performance, context, several models and connections are new.
- **New About page:** what the app does, what this version brings and the links, in the app's eight languages.
- **SQLite window:** tables and columns can be added, renamed and removed; new look on the phone.
- **Clear errors in eight languages:** 55 error codes had no translation. Selected and hovered rows no longer touch each other.
- **Deleted means deleted everywhere:** a job removed in the chat list, the office, the calendar or an automation goes from all of them at once.
- **Free photos and pictures:** the photo search works again without a key, and pictures from the free service are made one after the other instead of failing.
- **Android builds:** Expo 58 projects build in ordinary folders (the C++ files had paths Windows cannot open), and a long build shows its output while it runs.

### Fixes

- **Fix:** when the app ended in the middle of a team, finished parts were run again. Now only the open ones run.
- **Fix:** messages between team members written by some cloud models were lost as "empty message". They arrive now.
- **Fix:** "thinking off" and some levels never reached Z.ai, Kimi, DeepSeek, Mistral, xAI, Groq and OpenAI, and Gemini 3 and Claude Opus/Sonnet 5.6 got a request they do not accept. Each provider now gets its own field, and a level a model lacks becomes its nearest one.
- **Fix:** no model could choose who joins a meeting or when a job runs; the call was refused. It works now.
- **Fix:** PHP variables in a message were shown as formulas, and a typo in a one-line command made a finished task start with "Not finished".
- **Model performance:** faults of the app itself no longer count against a model.

## New in v1.7.5 (switches that work, wide settings, a live card with thoughts)

- **Modules tell the truth:** Settings > Modules shows what really runs. The switches for Docker, SearXNG and the local model programs now start and stop the program itself; automatic updates are a choice of their own.
- **Updates you can follow:** a program's download shows percent, speed and time left, can be cancelled and goes on where it stopped. If you say No to Windows, the file stays and is not downloaded again.
- **Ollama and LM Studio open when needed:** they start with the first message to one of their models, not with the app. The models of a closed Ollama are still listed.
- **Settings use the whole screen:** two columns and larger text on wide screens, checked in eight languages and on the phone.
- **The live card is back in the chat** of the programs connected over MCP, and shows what each running model thinks. Keys are hidden and no thought is saved. "Watch in a small window" also works from the browsers inside those programs.
- **Formulas:** matrices and equation systems show in the chat, and KaTeX is updated with its security fix.
- **Nothing gets lost:** the editor keeps a file's own encoding and asks before an unsaved tab closes. A damaged settings file is backed up instead of being replaced by an empty one. A message waits for the file that is still uploading, and a message that was not accepted returns to the box.
- **Stop really stops:** workflow steps, the video encoder and the turns of Codex, Claude Code and Antigravity. A Codex turn that broke off counts as failed.
- **Teams:** an unexpected error in one member no longer ends the whole team, and a failed part says why. A fallback model no longer writes into a half-finished answer.
- **Tools:** two PDFs read at once no longer close the app, new Excel files show their formulas, and the browser summary shows single characters such as a cart's "0".
- **Phone, keyboard and Arabic:** hidden buttons show on touch screens, chats can be reached with the keyboard, Copy works over the local network, and formulas and code stand the right way round in Arabic.
- **Linux without a desktop:** setup looks for the system libraries the browser needs. If they are missing, the app names them and the command to run.

## New in v1.7.4 (teams wait less, pictures never stop a task)

- **Teams wait less:** a member that marks its part done starts the parts that wait for it at once; its report no longer holds them up. The task list shows who waits, works, is done or failed.
- **Codex, Claude Code and Antigravity write to the team:** they can send team messages and use the shared task list, like the pool models. A member that sent nothing leaves its result as a message.
- **Model performance has its own page** (Settings > Model performance): who is good at what, then every model with its grades, speed, reliability, tokens and recent work, apart for chats, teams and consultations.
- **Every model knows the grades:** local, cloud and subscription models see them beside the pool, and so do programs connected over MCP. New MCP tool: `model_performance` (66 tools now).
- **Quotas:** every provider stands in its own box, with its limits and models at the bottom.
- **The live card over MCP** shows each member's kind of work, tokens, what it waits for, team messages and shared tasks. A part that never started no longer looks like an error. The coding agents' steps read in your language.
- **Helper models work by themselves:** with no vision model chosen, a pool model that sees looks at pictures for a cloud model that cannot. With no fallback chosen, the pool takes over. A local model's pictures still go only to a vision model you chose.
- **Pictures never stop a task:** when the vision service is down or a model takes no pictures, the app reads the picture itself and the task goes on. It now reads small print and numbers in screenshots, row by row.

## New in v1.7.3 (agent teams that learn and are measured)

- **A grade per kind of work:** every model and coding agent gets a grade from 0 to 100 for code, tests, review, research, analysis, writing and more, from its last 30 pieces of work on your computer. A part goes to the model with the best grade; a model with little work gets a try now and then. See Settings > Models > Model performance.
- **Work that broke later counts less:** when the task's checks pass, a member's work counts in full. When the lead had to repair its file, it counts little.
- **Agent experience:** agents keep short lessons per project, and the next agent with such work gets the ones that fit. Outdated ones are taken out. Read and delete them under Environment > Memory > Agent experience.
- **No waiting for strangers:** a part starts as soon as the parts it needs are done, not when the whole stage is. If one it needs fails, it does not start and says why.
- **Members see each other's files:** when a member writes a file, the others get its function names at once, so the parts fit together.
- **Codex, Claude Code and Antigravity as members** now get the team plan, the project's rules, their role and the lessons. Claude Code can run its own tests, through the app's own approval rules.
- **Multi-agent window:** grades beside every member, and "Suggested team" picks the best one for each kind of work. The task board shows the kind of work, tokens, time, what a member waits for and what it is doing now.
- **No endless thinking:** a member that only thinks is sent on, then its part goes to another model. Before, it could hold up the whole team.
- **A local model as the lead:** it can now hand parts to the cloud models and coding agents you chose, after your consent. Local models themselves stay out of the pool, because two of them do not fit in the memory of most computers.
- **New:** the `@reviewer` agent checks finished work and changes nothing; the `teamwork` skill helps the lead split a job. The other agents and skills were checked against today's app.
- **Hostile text:** 13 more places no longer slow down on very long runs of spaces or lines.

## New in v1.7.2 (security fixes: please update)

The first code scan on GitHub (CodeQL and Dependabot) and a review of the app's own addresses found these. We know of no case where they were used.

- **Files opened in a new tab:** an HTML or SVG file in a chat's folder, for example one downloaded from the internet, could give the app orders when it was opened on the app's own address. It is now shown shut off from the app. Pictures and the preview look the same as before.
- **Foreign sites:** the app answers only under this computer's own names (127.0.0.1, localhost) and to the addresses you allowed. Before, a site that pointed its own name at your computer could read the app's data, and another site's page could send requests in the background.
- **Hostile text:** a crafted README, repository address, model reply or memory file could freeze the app. The same texts now take a few milliseconds.
- **Interface packages:** six unused packages with known problems are gone, `sharp` and `dompurify` are up to date.
- **On GitHub:** every change is scanned from now on, and the test workflow has read access only.

## New in v1.7.1 (deleted chats go at once, one download name for good)

- **Deleting a chat or project:** its folder goes at once. The app's own JavaScript, TypeScript and Python code check kept working in the folder and locked it on Windows for up to five minutes; now it closes with the chat (a real task: still there after 40 s before, gone in 1.0 s now).
- **No more empty warning:** "0 files could not be deleted" no longer appears when only an empty folder is left; the app tries again without a word. A file another program really holds open is still reported, with the right number.
- **Downloads:** the release files carry no version in their name, so a shared link keeps working after the next release.
- **One MCP command:** `python backend/mcp_start.py` starts AI IQ 300 without its window as an MCP server over stdio, with a data folder of its own, for containers and directories such as [Glama](https://glama.ai/mcp/servers/AppsTRDesign/AI-IQ-300).
- **Documents:** a new README that shows a real task first, and every document except the README, the release notes and the license is now in `docs/`.

## New in v1.7.0 (messages while a task runs, new automations, far less RAM)

- **Messages while a task runs:** they wait in a queue above the message box, where you can edit, delete or press "Read now". The message becomes a step at the point where the model really reads it, and it is read between two files of one reply instead of after the last. A message not read when you stop the task returns to the box.
- **Finished files survive a cut:** when a reply is cut (a dropped connection, "Read now", the output limit), the files written to their end are saved and only the unfinished one is continued. Before, the finished ones could be lost.
- **Steps:** code no longer gets into their titles, empty steps have no arrow, and a list longer than 60 steps is no longer redrawn at every new step.
- **Much less RAM at start:** MCP servers that are local programs start at their first use and close when idle; Docker Desktop opens with the first local search. Six servers took 1,085 MB in 34 processes at start, now none run. The switch is in Settings > General > Performance.
- **Automations redesigned:** one "New" window, three tabs (Steps, Runs, Settings) and a history that shows the result first. New: research with several questions, Google steps (upload to Drive, send an e-mail, add a row to a sheet), files with a notification, conditions with several rules or a question for the model, "once" and "monthly" schedules, wait until a time, try one step, continue a failed run where it stopped.
- **Automation fixes:** downloaded files keep their name, a notification opens its run, a run that cannot start is recorded without stopping the others, numbers such as 1.250,50 are read correctly, and a wait may be longer than 10 minutes.
- **Show in the file manager:** every file menu opens the file's folder in Explorer, Finder or the Linux file manager.
- **Faster code check:** Java 1.27 to 0.66 s, PHP 6.9 to 2.3–3.1 s, Kotlin 7.1 to about 1.0 s per change.
- **Local models:** the thinking limit follows the room left in the window, and older steps are shortened together, so less is read again (19% less in a long task with a stand-in model).
- **Context and ledger:** the ring follows a new context size at once, the meter falls only when something was shortened, and the ledger shows the running task as running.

## New in v1.6.0 (a memory that stays, commands on any machine, faster models)

- **Memory rebuilt:** every chat without a project has a memory of its own, every project one that all its chats share. Notes are `.md` files with an index that is read at the start of every task. Decisions are kept with their reasons, by a small call when a task ends.
- **Nothing is lost when a provider is slow:** an exchange no memory model could be asked about is tried again later.
- **Import:** the `.md` memory and rule files of Claude Code, Codex, Gemini CLI, Cursor and other agents, with a preview; keys are hidden.
- **Only edit, save and delete:** the options that moved a note to all chats are gone.
- **Where commands run:** this computer, WSL, a machine over SSH, GitHub Codespaces or a Dev Tunnel, chosen on the chat screen. A server with a password asks for it once and does not store it; creating or stopping a codespace and signing in to Dev Tunnels happen in the same windows; the files there are shown once connected and a new folder can be made there. A Dev Tunnel needs no sign-in on the other computer: the app gives one line that works for 24 hours. A remote Windows machine works too, in PowerShell. Files are kept equal, servers open at `localhost`. Every model, team member, coding agent and MCP program knows the place.
- **Small windows:** after older steps were shortened, the app forgot that files still in view had been read and refused the next write. Now only what is really gone counts as unread.
- **The model decides, not a word list:** about 60 word patterns that opened tools or added rules when a message held a certain word are gone. The model sees which tool groups exist and opens the ones it needs; what you choose yourself (`/skill`, `@agent`, `#MCP`, the + menu) still counts at once. Typing "continue" is an ordinary message: the record of unfinished work goes along with every request anyway.
- **Each model in its own form:** the form of tool calls, the thinking switch and its levels, and the sampling come from the model's own chat template: from its file for a local model, from the publisher's public repository on Hugging Face for an open cloud model (only the public name is sent). GLM 5.2 and 5.3, Nemotron, Qwen 3.5–3.8, DeepSeek V4.1, MiniMax M3, Kimi K2.5 and K3 and MiMo were corrected, families that were missing were added, and a setting a server refuses is left out from then on. DeepSeek V4.1 really stops thinking when thinking is off.
- **Fewer tokens:** context that has not changed is not sent again; the fourth message of a local GLM chat went from 4,213 to 2,531 tokens. Test output is shortened for the model (4,273 to 579 characters in one run) while you still see all of it. The head of a request stays the same, so provider caches hold: 94% of the input of a long EVREN task came from the cache. Team members start with four browser tools instead of all of them (194,041 to 138,349 tokens for one team job).
- **Faster local models:** the system prompt went from 3,476 to about 1,640 tokens, and it is read while you choose the model or type. The same five-message chat: GLM 4.7 Flash 692 to 399 s, Gemma 4 543 to 467 s. The context meter and compression use the numbers the program itself reports (at most 1.9% off).
- **Local programs from the app:** the switch of Ollama, LM Studio, llama.cpp and Colibri starts and stops the program, and there is a restart button. The four share one model pool: a model downloaded in one of them is listed in the others without a copy. Switching models or switching a program off frees the RAM. LM Studio and the experimental Colibri engine can be installed in Settings > Modules, and Colibri reads GGUF files.
- **App Factory and Web Factory are two things now:** App Factory makes only Android and iPhone apps, in eight stages from plan to release, tried on an emulator, with an installable APK. Web Factory makes websites and web apps. A build for iPhone still needs a Mac.
- **Updates in Settings > Modules:** 17 installed parts are checked against their official source (Codex, Claude Code, Antigravity, JDK, Gradle, Kotlin, Flutter, Maestro, llama.cpp, Colibri, LM Studio, Ollama, Docker and others) and updated with a button or by themselves once a day; what needs an administrator or stops running work is manual at first. Android SDK levels are switched on and off one by one, and new models of the coding agents appear without an app update.
- **The same time left in both setups:** the console setup and the wizard count from the speed measured on your computer.
- **The multi-agent team is steadier:** a model that did not answer is remembered and passed over, also after a restart, and the pool's debugger steps in when the main model's own fix did not work.
- **Clearer messages:** a connection the provider cut is called that, approval cards say in plain words what will happen, and the live steps are tidier.
- **Code tools:** edits that weak models send in odd forms are accepted, lines that begin with `%` stay as they are, and Gradle and Kotlin background processes close when the work is done.
- **Voices and Settings redesigned:** one page for the default voice, local and cloud voices, your own voice and the backup order; the other 14 pages are shorter, and button groups never break into a second line.
- **Notifications only through what is on:** the page no longer shows browser notifications of its own. Everything goes through the channels switched on in Settings > Notifications, and nothing goes out when all are off. "A chat finishes" and "Your approval is needed" have switches of their own.
- **Every switch, every window:** a change made anywhere is seen in the other windows within half a second. A subscription agent, a search server or a local program that is switched off really stops, SearXNG in Docker included.
- **True connection states:** Microsoft 365 says so when the sign-in has ended, instead of "connected".
- **Translations reviewed:** all texts in German, French, Portuguese, Japanese, Chinese and Arabic were read again and about 11,800 corrected.

## New in v1.5.6 (models no longer forget their own code)

- **A code check after every write:** a real language server or compiler looks at the file before and after the change. When the change breaks a file that uses it, the model gets the exact lines at once: a method that no longer exists, a missing argument, a removed field, `Cart::total` after a rename, a Kotlin type that does not fit. Only new and certain errors are said: a class from a library that is not installed, or a name only a framework knows, is never reported. Real projects with every file judged as new: Spring Petclinic, Sunflower, Now in Android and four WordPress projects, 0 false alarms.
- **Five languages:** Python (pyright), JavaScript and TypeScript (TypeScript), PHP (PHPStan 2.4), Java (the JDK's own javac) and Kotlin (Kotlin compiler 2.5). Java takes 0.4–1.2 s per edit, Kotlin 2.5–5 s, PHP about 3 s.
- **An exact map of the project in every message:** functions with their parameters, classes with their methods, the ids of every page and which file uses which, made by the app from the files. Cloud models with a large window get more of it, files cut from an older message keep an outline, and the tool work of the last task goes along whole.
- **The same for everyone:** team members get the map, Codex and Claude Code get the map and their changes are checked the same way, and what broke is told to them in the next message.
- **Measured with real models:** the same rename (9 files that use the changed code) without and with the check: Nemotron 30B and 120B from 0–3/9 to 9/9 in Python, PHP, Java and Kotlin, 2/7 to 7/7 in JavaScript; a team of 120B and Qwen4 5/9 to 9/9 in Java and 0/9 to 9/9 in Kotlin. Codex, Claude Code and Qwen4 were already right and stayed right, no slower. A florist site in three messages with Qwen4: 10/10 both times, 624 s and 99 steps instead of 1361 s and 204.
- **The code map works again:** `impact` and `symbols` were silently off, and so was the syntax check of PHP and TypeScript; Kotlin's names were not found at all.
- **Setup wizard and Settings > Modules:** the PHP module now installs on Linux (apt, dnf, pacman, zypper) and macOS (brew) too and brings PHPStan; the Android SDK brings the Kotlin compiler; the base install brings pyright and TypeScript. A module counts as installed only with its check. New mobile module: **Flutter SDK** (stable, for this system and processor, SHA-256 checked, set up with the app's Android SDK and JDK, with the packages Linux needs). Both screens show the same names and descriptions in all eight languages.
- **"Register the JDK" tells the truth:** an older Java first in the system path (Oracle's java8path) made `java` start Java 8 while the step was shown as done. Now it is done only when JDK 21 comes first; running it puts JDK 21 at the front of the system path with your admin approval, and removes nothing.
- **No false "done":** when a model only wrote what it was going to change and stopped, the app ticked its list itself. Items whose files were never written stay open and go back to the model once.
- **No false "not finished":** a listing command given expected files that already existed marked a finished task as not finished.
- **MCP > Activity:** Codex and VS Code no longer show "just now" when nobody used them.
- **The setup wizard counts the real download:** the total stood at the step's estimate (1.9 GB while Flutter was at 410 MB) and the speed showed a dash, because steps without numbers of their own counted the whole computer's traffic. Every download now reports its own bytes: the mobile parts, llama.cpp, the voices, PHPStan and the Kotlin compiler (now with a live bar instead of a silent wait) and Playwright. The total shrinks to the real size as soon as it is known, and the speed is shown in every step that downloads.
- **One time left, a clearer progress card:** the time left is shown once, at the top, beside the percentage; below it the downloaded size, the speed and the elapsed time, then what is being done now with its bytes, instead of the tool's command line. A last step that runs past its prediction says "Finishing up" instead of a clock standing at 0:04.
- **VS Code Insiders only when it is there:** a settings folder this app had made was taken as an installed VS Code Insiders, so it showed as installed next to VS Code. Only the program's own traces count now, and no settings file is written for a program that is not on the computer.
- **A clean end with a page open:** when the app was closed or started again while its page was open, the console showed a long error (`CancelledError`, "timeout graceful shutdown exceeded") and the end took 4 seconds. The page's connection now notices the end at once: measured 1.3 s, no error.
- **Steps in groups:** the chat's steps are no longer one long list. Each turn of the model is one card that opens and closes: its heading is what the model said it was doing (or what its tools did), with an icon and a count for each kind of work, errors and time; the turn at work stays open, finished ones close. The live card does the same: equal kinds of work in a row are one row with a count and its time, opened it shows every step. The task's numbers under the step count are tidy too: first answer, model, output and token budget as tiles, where the time went as one coloured bar, the rest as label / value rows; on a phone it falls into two columns.
- **Translations:** the Modules page showed raw names for ngrok, Core and the system packages (`mod_ngrok`, `mod_g_core` ...); they are now written in all 8 languages.

## New in v1.5.5 (the live card is the same in every view)

- **The same time everywhere:** the card in the chat, beside it, in the small window and in the browser run on one clock. Before, the time jumped back to the last answer whenever the card was drawn again, for example beside the chat. A break after a finished task is no longer counted as working time.
- **Show all and Show less:** one button opens the older steps or files and folds them again, in every view. The view beside the chat and the browser page start short as well; a long open list keeps the button in sight.
- **The same look everywhere:** equal steps in a row are joined (×2, ×3) by the app itself, so every program shows them alike, and every step has its sign. Up to 100 lines can be opened instead of 40.
- **The card updates itself:** Claude kept the old card after an update of the app, so the chat showed an older design than the browser. From this version on a card that is out of date fetches the new one and goes on with the same task. Claude still has the older card until its tool list is read again: refresh the tools of the connector in Claude's Settings > Connectors once, or remove it and add it again.
- **Each step on its own card:** when the next task read a file in the folder of the finished one, its steps also appeared on the finished card, which then was "thinking" again.
- **Finished means finished:** a task that made no files stood at "Thinking" for ten minutes after the answer. The card no longer waits for the program to say so: one that came with a call ends with the models' answer, any other seconds after it (30 seconds after other steps), the same for every program. When the app or the connection is gone, the card says that it shows an earlier state and its clock stops.
- **A card opened late is not empty:** when a program worked first and opened the card afterwards (VS Code), it stood at "0 steps, finished". It now begins with the steps already done.
- **The card always opens:** it is no longer left to the program's model. In VS Code and Cursor the tools that put models to work bring the card themselves; everywhere else, here and over the internet, AI IQ 300 starts no such work, nothing that makes or changes something and no second step, until a card is open.
- **"Show me the steps" runs nothing again:** the finished card is shown once more. A new task after it gets a card of its own.
- **Buttons only where they work:** "Keep in a small window" is shown in a real browser only, not in the browsers inside ChatGPT, Codex, Claude or VS Code, where nothing opened. A button whose window does not open goes away.
- **The card's links open in Codex too:** Codex drops links to pages on this computer without a word, so "Watch in the browser" and the Open and Download buttons of files did nothing there over the local connection. AI IQ 300 now opens its own page in your browser itself, and does the same in every program that refuses the link.
- **A task that goes on later:** a finished card in the chat notices it for hours, not only for ten minutes.

- **Read through from end to end, here and over the internet:** closing the internet address no longer removes the cards and file links of the programs on this computer; files written at the same moment land in one folder; a folder sent as a zip gets its link in a workspace of your own choice too, and two folders of one name no longer share a zip; `health_check` tells the access level of the connection that asks; a malformed request gets an answer.

## New in v1.5.4 (a live card in the chat, files in the chat, one internet address, running in the background)

- **Files are delivered:** every file a tool makes over MCP (documents, pictures, audio, video, code, what a command writes) is listed at the end of the answer with its size and full path. Over the internet address each one also has its own download link, which works for 24 hours and is cancelled when the connection closes or the secret address is renewed. Pictures also come as images. A new tool, `send_file`, does the same for files that were there before. Files that hold keys and the app's own data never get a link.
- **File cards in the chat and file pages, redesigned:** a file arrives with a large preview of its first page, picture or text, and its own Open and Download buttons; several files share one tidy card. The page behind the link shows the pages of a PDF, Word text, Excel and CSV tables and what is inside a zip.
- **A file opens inside the chat:** a click on the card shows the whole file there, page by page, also on a phone, in programs that let a card do so; the others open the page in the browser. The card always comes in its newest form, and a large preview no longer keeps it from appearing.
- **Documents look like documents:** PDF, Word and PowerPoint open in the card and behind the link as their real pages, drawn sharp at every size, with text to select and copy, links to click, page buttons and zoom. Excel and CSV are real tables with row numbers, columns of a readable width, the file's colours, merged cells, number formats and sheet tabs, and they scroll instead of being squeezed. The card in the chat already shows the first page or rows.
- **Newest first:** the live card lists the latest step, page and file at the top. Code no longer slides out of view.
- **The live card beside the chat:** Claude opens the card in its side panel, other programs that offer a full view get a "Follow beside the chat" button for it. The live page in the browser can be watched in a small window that stays on top of every other one. The card at the side goes on with the next task of the same conversation by itself.
- **The live card survives a restart:** its steps are kept on the disk for 24 hours, so the card in the chat and its link show the work again after the app restarts. A chat that was just opened again asks a few times more until its program has connected.
- **The card fits every width:** the live card and the file card rearrange themselves in a narrow window and on a phone, fit the height the program gives, and files no longer vanish at the card's lower end. Finished steps say so, equal steps are joined, each model has its own box. With several files open, tabs at the top lead from one to the next, and a Markdown file shows in the preview as it reads.
- **Programs go by your settings:** the language and your standing rules reach every connected program with the first answer; the new `app_settings` tool gives the models, agents, services and limits. Keys, passwords and private addresses are never shown. Asked models and team members follow your rules too.
- **Parallel work is faster:** more commands run at once on strong computers, batched calls run together, answers over the internet address are compressed, each program stays in its own browser tab, and web search waits less for engines that hang. Documents made at the same moment no longer break each other.
- **An old key shows:** a program that tries to connect to AI IQ 300 with its old key appears on the Settings > MCP screen instead of silently missing its tools.
- **Setup wizard:** the first page is complete from the start and shows the computer check line by line. Progress bars move smoothly, groups you close stay closed, questions come in the wizard's own window, and a stopped installation has a Try again button.
- **VS Code's move to Copilot:** when VS Code moves AI IQ 300 to Copilot's own MCP list, Settings > MCP still sees it there, keeps its key up to date and can remove it. Connecting VS Code also repairs an empty Copilot list, which stops that move with an error.
- **See what is being done, live:** the new `show_progress` tool opens a card that moves with the work: each step, the models at work and what they do, the files made. The same view has a link for the browser and the phone, and Activity lists the calls that are running now.
- **Asked models work with the same tools:** pool models, models installed on the computer, Codex, Claude Code and Antigravity now use the tools of the connection that asks them (web, files, commands, browser, documents), with its access level; the coding agents keep their own tools beside them. Over a read-only connection all of them only read. `team` is open to MCP programs too, and every connected program is told so. Before, a pool model could only answer with text.
- **Whole answers, long tasks:** the answer of an asked model is no longer cut in the middle. A call that takes longer than a program waits goes on, and `task_result` brings its answer. Cancelling in the program really stops the work.
- **Templates over MCP:** programs now see the IDs of the ready document templates in `make_doc` and can choose the one that fits.
- **The app can open after Claude:** if AI IQ 300 was closed when Claude Desktop started, the tools stayed missing until Claude was restarted. Now the program connects anyway and is told to read the tools when the app opens.
- **One card for the Claude account:** Settings > MCP > Activity shows what Claude sends over the internet address as one card, with Claude's parts under it. When Claude Desktop's local entry is there too, the page explains why the tools are listed twice.
- **Internet address (ngrok):** the Claude Duet tab has a general name, because every MCP program can use the address: Claude, Claude Desktop, Claude Duet, Codex, Cursor and others. The test step is gone; a short guide says how to add the address. The path of the address is `/connect/` now instead of `/duet/`: add the new address to your programs once; the app reminds you.
- **The address stays:** ngrok's temporary address changed at each start. Paste your account's fixed address once, the app takes it from ngrok's whole command too and saves it at once. A leftover ngrok of an earlier start is closed.
- **A folder for every conversation:** MCP programs work in `<program>/<conversation>` inside the MCP folder, with the new `open_folder` tool. What was made before stays where it is.
- **Files, rebuilt for phone and desktop:** select several, download as zip, sort, list or grid, a menu and a full-screen preview made for touch, and a new section with the folders of the AI programs.
- **Processes, rebuilt for phone and desktop:** state, time and exit code of each command, search and copy in the output, stop or run again, open the page of a local server, command history.
- **Run in the background:** turn on the switch on the MCP screen and the app goes on without a window when you close its terminal, so MCP and remote control stay reachable. Nothing changes while the terminal is open. The app also starts at sign-in and comes back after a crash. With the switch off, closing the terminal closes the app. Off until you turn it on.
- **Notification tools are part of the setup on Linux and macOS:** `install.sh`, the setup wizard and the `.deb` package install `notify-send` and `xdg-open` (Linux) or `terminal-notifier` (macOS), so a click on a notification opens the finished chat.
- **Notifications lead to the work:** a click opens the chat that finished, with a frame around the result. On Windows they come under the name AI IQ 300 instead of PowerShell. On macOS a click needs `terminal-notifier`.
- **Each model under its own name:** when several models work at once, the live card shows for each what it does now, its steps, the pages it found and the files it wrote. Text and code files open in the card with Preview and Code views, line numbers, search and, where the connection may write, editing.
- **The same over the local connection:** VS Code, Cursor and Claude Desktop connected on this computer get the same live card, file cards and links as over the internet address, with the app's logo. In VS Code the card no longer stays at "waiting for the first step". The Internet address tab also has ready connection settings for VS Code, Cursor, Claude Code, Codex, Antigravity, Windsurf and Gemini CLI.
- **A model whose server is down or slow:** NVIDIA's "DEGRADED" answer is now explained as a fault of the model's server, and the task goes on with another model of the pool. The model list marks models that are down or slow, and a long wait offers a faster model with one click; what you wrote stays. Models that cannot chat are no longer listed.
- **A deleted chat leaves nothing:** its notes, photo and music copies, command records, variables and the sessions Codex, Claude Code and Antigravity kept for it go too. Settings > General lists what earlier versions left and deletes it with one button.
- **Files: bulk selection for AI programs, and always in step:** conversations can be selected, downloaded and deleted together. When the open folder is deleted, here, in another window or in Windows, the view moves up to the folder that is left. Chats, projects, files and MCP servers changed in one window show in the others at once.
- **Skills and agents open their tools:** a chosen skill or agent role has the tools its text names from the first step, and an MCP call written with `args` is understood.
- **"Look it up on the internet" is looked up:** such a request has the web tools from the first step, and an answer given without looking is sent back once. Inkling models use the provider's own tool calls, and a finished file with spaces in its name is no longer reported as missing.
- **MCP tools in eight languages:** Settings > MCP > Tools describes every tool in the app's language. Activity shows why a call failed.

## New in v1.5.3 (Claude Duet uses AI IQ 300, checked results, safer long tasks)

- **Claude Duet connection:** Claude Duet can now use this computer through AI IQ 300: files, commands, web, browser, documents, the model pool and the coding agents, 59 tools at full access. Settings > MCP > AI IQ 300 MCP > Claude Duet sets it up in five steps. The app starts ngrok in the background, reconnects each time it opens and gives a secret https address to add to Claude as a custom connector. Only that address is reachable from the internet, not the app's pages. It is off by default, the access level is read-only, standard or full, and the secret address is renewed with one click.
- **It notices changes:** the address is checked every 10 minutes under Claude's name. A blocked address, a changed address or a request of Claude this version cannot answer is shown on the Claude Duet page and as a notification, with what to do.
- **ngrok in the setup wizard (Windows):** a module of its own, part of the Everything preset, that can be added or removed later in Settings > Modules.
- **MCP sign-in for every service:** a service without automatic registration now accepts an access token or your own client ID in a window of its own. The browser's sign-in page only says whether it worked and can be closed, and the app shows the result itself.
- **No false success:** each step of a combined command keeps its own result, a file counts as made only when it is there and fresh, tests keep the behaviour they were written to check, and an answer is marked unverified while its last check fails.
- **Task budget you can see:** near the limit the task closes with an answer instead of stopping in the middle. You then choose to raise the budget and continue, or to finish as it is. Continuing carries the earlier use over, and a message sent meanwhile no longer locks the chat.
- **Background jobs:** jobs, servers and watchers are told apart, a job that only repeats itself is marked stuck, a stopped job ends with its child processes, and repeated checks add only the new lines to the context.
- **Fewer repeated attempts and tokens:** the same failing step is not repeated unchanged, an edit returns the changed lines instead of asking for the whole file again, and the app knows its own ports, the folders outside the task and the tools already installed.
- **Android:** newer matching versions of Gradle, the Android plugin and Kotlin for new projects, a complete Gradle wrapper, icons made and checked in one step, and separate time limits for the emulator, tests and install.
- **Context meter and compression:** the side panel and the chat show the same number, and compression no longer runs twice or cuts the latest tool results.
- **Deleting a chat:** the dialog says what will be deleted and what stays. Files held open by another program are tried again later instead of being left behind unnoticed.
- **Web search over MCP:** when SearXNG fails or is off, the search moves to the next engine and the answer names the one that replied.
- **Secrets in exports:** known key formats are masked in step exports, traces and logs.

## New in v1.5.2 (field selection and compact MCP responses)

- `system_info`, `hardware_info`, `software_info`, `mobile_info` and `health_check` now accept optional `fields` and `compact` arguments in the app and over MCP. For example, `software_info` with `{"fields":["git","node"],"compact":true}` looks up only Git and Node.js versions and returns one per line.
- Use `processor`, `memory` and `motherboard` as aliases for `cpu`, `ram` and `board`. Unknown names keep the valid results and append `valid_fields` with the supported names. Calls without arguments keep their previous format.

## New in v1.5.1 (the model pool over MCP, performance per kind of work, a new README)

- **Model pool over MCP:** three tools of the server's own. `list_models` lists the multi-model pool (capability tags, usable now or why not, context size, requests and tokens used in the last 5 hours and 7 days against the user's limits) and the installed coding agents, each with its performance as the app measured it (tasks, success, first token, turn time, tokens per second, last error), plus the local and cloud main models and the installed local models. It is a tool of the app too: its own local, cloud and CLI main models call it with the team and agent tools, so every model can choose by live quota and measured speed without the numbers changing its prompt. `ask_models` hands 1-6 parts to pool models at the same time, each on a different model when the pool has enough, and with `review` another model checks every answer and lists fixes; each answer shows the model that wrote it, its tokens and its time, then the totals. `health_check` tells what works now: providers (cooldowns, quota use), local model servers, the pool, connected MCP servers (not started yet is told apart from an error), coding agents and free disk space. `ask_model` answers also show their tokens and time, and every delegated answer now counts in the model's track record in Settings > Models (tasks, first token, time, tokens per second). `ask_model` has a `model` field: a pool model by its id or words of it ("nemotron 120b"); empty still picks by capability. A `team` member's agent takes the same names, and the pool is listed in both tools' descriptions. Settings > MCP > Activity shows the model that answered as the call's target.
- **Setup wizard:** Edge no longer offers to translate the wizard from English (the page is served in its own language and marked not to be translated), and the time left no longer grows during a long step whose counter stands still (`npm run build` at 1 / 12 packages); a step's time left is never more than the whole time left.
- **Performance per kind of work:** a model's record in Settings > Models is also kept per kind of work: code, tests, review, research, analysis, writing, translation, documents, browser, media, commands, team and chat. A main task's kind comes from the tools it used (files written, tests run, pages searched...), a delegated answer gives its own (`kind` in `ask_model` and in each `ask_models` part, `review` for the reviewer). `list_models` shows it as "by kind: tests 2x 100% ok 1.3 s ...", so a lead can pick the member that is best at the job.
- **Claude Desktop and Codex:** newer Claude Desktop builds read their configuration from `%LOCALAPPDATA%\Claude-Data\claude_<id>`; AI IQ 300 is added there and taken out of the copies the program no longer reads. Codex asked for resource templates when it started and got an error, so it marked the server's tools unusable; that list and the other start-up lists are now answered empty, and Activity shows whether each program received the tool list.
- **A new README:** a short page that says what AI IQ 300 is in one line, with the English and Turkish videos, download buttons, the six strongest features, a diagram, a real MCP team run and install in three steps. The screenshots moved to [SCREENSHOTS.md](docs/SCREENSHOTS.md), the full feature list, architecture and skill import to [FEATURES.md](docs/FEATURES.md), requirements, installation and usage to [INSTALL.md](docs/INSTALL.md).

## New in v1.5.0 (AI IQ 300 as an MCP server, subscription agents measured live, a Multi-agent team that shows its work)

- **AI IQ 300 as an MCP server:** Settings > MCP has a fourth tab, AI IQ 300 MCP, that serves the app's own tools to other AI programs at `http://127.0.0.1:<port>/mcp`: MCP Streamable HTTP (JSON-RPC 2.0, protocol 2025-06-18, 2025-03-26 and 2024-11-05, `Mcp-Session-Id`, batches), a Bearer token kept with the app's secrets, answers to this computer only (the tunnel, remote control and foreign web pages are refused) and off until you switch it on. Three access levels: read only (reading, code search, web search and research, system information), standard (every tool; files change in the working folder and commands the app counts as risky are refused) and full. Calls run with the app's own protection (partial writes, protected files, dangerous commands); nothing waits for an approval card nobody sees. Every tool carries its full description and the MCP read-only / destructive / open-world hints, and your location is never offered.
- **One click per program:** the Programs tab finds Claude Desktop, Claude Code, Codex (app and CLI), Antigravity CLI, Cursor, VS Code, VS Code Insiders, Windsurf and Gemini CLI on this computer and adds or removes AI IQ 300 in each program's own configuration (Claude Code through `claude mcp add`). Every other entry stays, the file is backed up once (`.aiiq-backup`), a file that is not valid JSON is never overwritten, and renewing the token updates every program it was added to. Claude Desktop's configuration is found where the installed version reads it: newer versions keep it in `%LOCALAPPDATA%\Claude-Data\claude_<id>` (the Store package's id picks the folder), older ones in the Store package's `LocalCache\Roaming\Claude` or `%APPDATA%\Claude`, and AI IQ 300 is taken out of the copies it no longer reads; the Codex app from the Store shares `~/.codex/config.toml` with Codex CLI; Antigravity CLI gets the entry in its own list (`~/.gemini/config/mcp_config.json`) and it stays silent inside this app's own Antigravity tasks, which already have the app's tools. Gemini CLI is Google's separate open-source `gemini` command. Each program shows one line on what it is and its configuration to copy by hand (the token masked on screen). Claude Desktop starts a bundled stdio bridge that reads and writes UTF-8 and answers every request even when the app is closed or the token is wrong. When the app starts Codex itself, its copy of AI IQ 300 is switched off, because the task's own bridge already gives Codex the app's tools.
- **Overview, Tools and Activity:** a connection test that sends the same initialize and tools/list a program sends, the address and token with copy, show and renew, the access level and working folder (with a folder picker); the offered tools in groups with search and read / change filters; the programs connected in the last 24 hours (one row per program, whether it received the tool list, its calls and last use) and the latest calls with target, program and duration.
- **Live speed per request:** Codex CLI streams no timing, so its requests are read from its own session log (`~/.codex/sessions`, the time and tokens of each response) while the turn runs; Claude Code's come from each message's start and end with the tokens it reports; Antigravity CLI's from each answer's usage. Each request moves the steps header's speed, which stays shown for 45 seconds between requests instead of 3. Before, a CLI turn showed nothing live and one average at the end.
- **Read / 1K for Codex CLI and Antigravity CLI:** the wait for the program's first event over the request's new tokens, as Claude Code's message_start was already read; a turn with enough requests fits reading and writing time apart.
- **Honest averages:** Antigravity CLI's speed was its output over the few moments its text arrived in bursts (1145 and 4048 tokens/s in Settings > Models and the steps header). The whole request is model time now, and figures above 400 tokens/s for a subscription agent are dropped from the stored stats instead of being averaged in.
- **Multi-agent tag on the message:** a message sent in Multi-agent mode showed no sign of it in the chat. It now carries a Multi-agent chip with the number of members (their names on hover), and App Factory, Goal and Plan mode get chips too. A message keeps up to ten chips.
- **Live steps for subscription agents in a team:** Codex CLI, Claude Code and Antigravity CLI members said "0 steps" while working and after finishing. Claude Code and Antigravity CLI sub-agents now stream their events, every tool call counts as a step of the card with the last one shown, and their context and token totals appear on the card.
- **Members at the same time:** the one-writer-per-folder rule for sub-agents also held team members, so a second subscription agent in a team failed or waited for the first. Team members share the task folder on purpose and are no longer held. Stage detection no longer reads words like "written" or "created" alone as "this part needs another part", which ran independent parts one after another.
- **Step limit:** a pool member that used all its turns reported only "Stopped after the step limit." It now gets one last call without tools to write its report from what it found (or the app lists its steps and files), the card shows a step-limit label, and the limit is 24 turns instead of 16.
- **Closed steps and tasks:** steps that Antigravity CLI opened without closing (reading its MCP tool files) kept spinning after the task and were saved that way; a finished CLI turn now closes every open step, and Antigravity CLI reading its own copies of MCP tool schemas is not shown as a step at all. Shared tasks close when their member finishes, also for subscription agents and at the step limit.
- **Web for Claude Code sub-agents:** research parts given to Claude Code had no web access; WebSearch and WebFetch are now allowed.
- **Translations:** the step counter of the team card is fixed in German, Japanese, Arabic and Chinese, and the new texts are in all eight languages.

## New in v1.4.9 (every model knows the team, a clearer Multi-agent window)

- **One roster for every model:** every model of the app, local or cloud, and Codex CLI, Claude Code and Antigravity CLI as the chat's main model get the same section, "Models and agents you can work with": who they are (the lead of the chat), the multi-model pool models with their capability tags and roles (code, reasoning, images, long context, planner, coder, debugger, tester), the subscription agents that are switched on with their models, and how to reach them (team, ask_model, external_agent). Before, a local or cloud model saw the pool only when the request had opened the team tool, and a CLI main model only heard "the model pool and teams" without any names.
- **Multi-agent mode for CLI main models:** the + menu's Multi-agent mode and the members you chose were ignored when Codex CLI, Claude Code or Antigravity CLI was the main model. They now reach it on every turn, as the app's own models get them, and it splits the request over the members with the team tool of the app's MCP server.
- **The lead is never a member:** the window shows the chat's main model on top as the lead (it splits the work, hands it out and checks the result) and leaves it out of the members, also when the lead is a CLI agent. The note sent to the model leaves it out too.
- **A clearer Multi-agent window:** members are grouped as Model pool and Subscription agents, each group has select all / clear and a count, pool models show their tags and roles as chips next to their provider, a short "How it works" explains the four steps, and the footer shows how many members are chosen.
- **Follows Multi-model:** Multi-agent mode works on the multi-model pool, so it is ready when Multi-model is on. When Multi-model is off, the + menu item says "Off", explains why and opens Settings > Multi-model; a team chosen earlier is cleared, so the next message does not go to a team by surprise.
- **Team tool with agents only:** when Codex CLI, Claude Code or Antigravity CLI is switched on, the team tool is offered without a pool too, so the agents every model is told about can really be called.
- **Eight languages:** the new texts are in all eight app languages.
- **Setup wizard sees what is already here:** Docker Desktop installed by hand and a JDK registration made earlier (JAVA_HOME and the user's PATH) stayed "waiting" in the install list until their turn, because only the installer's own earlier run counted. Docker, the JDK registration, FFmpeg and PHP are now checked on this computer when the plan is made and shown as installed from the start. The install log now records every step's result, what was skipped and a closing summary, and tools' colour codes no longer show up in it or in the wizard's details.

## New in v1.4.8 (one-click connectors, MCP from a file, Google with one button)

- **Connector directory:** Settings > MCP opens on a directory of 73 services, each checked live: Google Workspace (Gmail, Calendar, Drive, Docs, Sheets, Slides, Chat, Contacts), productivity (Notion, Atlassian, Linear, monday.com, ClickUp, Todoist, Airtable, Dropbox, Miro…), design and media (Canva, Figma…), development (GitHub, Supabase, Sentry…), business (Stripe, PayPal…), documentation and search (Context7, DeepWiki…) and servers that run on this computer. Six featured services come first; each group says what it is for and how many connectors it has; the filters show their counts. Every row has the service's logo (fetched once and cached), who makes it, what it does in two lines and how it connects (your account, an API key, this computer, no account). Slack, Asana, Box and HubSpot are left out: their servers do not let an app register itself.
- **Details before connecting:** a connector's window says what Connect will do ("opens the service's own sign-in page; your password never reaches this app"). For a connected server it shows the server's own description, its version, its tools and a Try button. Servers you add yourself show their own description, or their tools when they have none.
- **MCP from a file:** "Add > Install from a file" installs `.zip`, `.mcpb` and `.dxt` packages: the manifest's settings (keys, folders) become a form and the server starts from the unpacked folder. A Blender add-on zip (such as Blender's own MCP) is copied with the steps to install it in Blender; "Find on this computer" then scans local ports and adds the server the add-on opened (`http://localhost:<port>`).
- **Google with one button:** the app ships with its own Google desktop client, so the Google card in Settings > Connections has only "Connect with Google" and the services to pick; no Cloud console setup. The sign-in comes back to `http://127.0.0.1:<port>` (desktop clients accept any loopback port) and never through the remote-control tunnel, so the callback list now holds only MCP sign-ins. Calendar and Contacts are picked by default; services that use scopes Google reviews separately (Gmail, Drive, Docs, Sheets, Slides, Chat and Workspace search, through `gmail.*`, `drive.readonly` and `chat.messages.readonly`) carry a lock and a note, because Google shows "unverified app" for them until its extra security review is done.
- **Sign-in and registry fixes:** closing a sign-in page no longer leaves the sign-in button disabled (the tab is opened in the click and followed until it ends); pressing + in the registry search shows a spinner, then a short glow and "connected, N tools"; a server stuck on "Starting" or one that exits at once shows the reason (its exit code and the setup guide it links, for example Google Drive's missing OAuth file).
- **Models and MCP errors:** when a server needs your sign-in, cannot start or misses a setting, the model gets a short note in the app's language naming the button to press (Settings > MCP > server > "Sign in" / "Add keys / settings") and is told not to call it again or look for another way in; a server that is not ready is marked in the prompt. Images, audio and files an MCP tool returns are saved and copied into the working folder's `mcp_media/` with their full path.
- **Keys and sign-ins encrypted:** `data/secrets.json` (API keys, Google, GitHub and MCP sign-in tokens) is no longer plain JSON. On Windows it is sealed with DPAPI, so only the same Windows account on the same computer can open it; on macOS and Linux it is encrypted with a key kept in Keychain or Secret Service (Linux with no key store: owner-only file). An older plain file is encrypted the first time the app reads it; a file this user cannot open is set aside as `secrets.unreadable-<time>.json`, never overwritten.
- **Disconnecting Google ends the access at Google:** Disconnect revokes the token at Google (`oauth2.googleapis.com/revoke`) before deleting it here, so AI IQ 300 leaves the account's third-party access list; when Google cannot be reached, the tokens are still deleted and the app says where to remove the access by hand.
- **Fix:** a full path with a space in it (`C:\Users\Name Surname\...`) is no longer cut in the answer.
- **Checked with a real cloud model:** 4 of 4 MCP tasks (a tool call, an image result, a signed-out server, a server with a missing setting), one call each, the full image path kept.

## New in v1.4.7 (steadier long tasks, App Factory with coding agents, servers that go away)

- **Long tasks on cloud models:** the working memory now follows Flask, Jinja and Express projects (templates, `{% extends %}`, static files, relative imports, `url_for()` names with no route) and reports views and templates that no other file uses; the database view counts the rows each seed file inserts. The loop guard no longer cuts a model that drafts code blocks; the same reasoning repeated from an earlier turn is stopped; reasoning that went in circles is no longer carried over as a plan; the task record no longer says "all of this is done" when only the to-do list exists. Measured on one Flask task with the same cloud model: before, still on stage 2 of 8 after 25 minutes; after, 8/8 stages in 15.7 minutes, 12 of 12 tests passing on an independent rerun.
- **Stage checks:** a started server's first page is requested; the Server stage counts as verified only when it answers without an error and is not empty, and the start result shows the HTTP code.
- **App Factory with coding agents:** Codex CLI, Claude Code and Antigravity CLI follow the eight factory stages; servers they leave running in the task folder appear under Servers and stop with the chat. When a plan's limit is reached, the task continues by itself when it resets. Live preview starts a stopped app; the Database button signs in to phpMyAdmin or opens SQLite in a new table editor (edit, add and delete rows, filter, sort); `.md` files open with Code, Preview and Split views.
- **Servers and windows:** deleting a chat or a project stops its servers, PHP sites and tunnels, and the Servers list drops what no chat owns any more; tunnels end with the app and leftovers are closed at the next start; a closed app no longer leaves its window process; Antigravity's automatic updater no longer flashes a console window (a hidden update runs once a day).
- **Fixes:** chat titles always come from your first message; preview addresses lose stray marks; Hugging Face images use the provider that still serves the model and no longer print warnings; app packages in the app's own Python environment are locked to their versions, so an agent's `pip install` cannot break the app.

## New in v1.4.6 (automations that answer messages, in every language)

- **Message received trigger:** a workflow can start when someone writes on **Telegram** (the bot of Settings > Notifications, read by long polling, no public address), **Discord** (a bot token, read over the gateway), **WhatsApp** (Cloud API web hook), **SMS** (the provider's incoming web hook: Twilio, Vonage, Netgsm...) or any **web hook** (JSON or a form; the reply comes back in the HTTP answer). Steps read `{{trigger.text}}`, `{{trigger.name}}`, `{{trigger.from}}` and `{{trigger.channel}}`. Per workflow: allowed senders, keywords and at most 30 runs in ten minutes. Telegram messages that waited while the app was closed are not answered later.
- **Reply step:** answers the sender on the same channel (Telegram reply, Discord message reference, WhatsApp Cloud API, the SMS provider, the web hook's answer, TwiML for Twilio). Pressing Run tries the trigger's sample message and shows the reply without sending it.
- **Web hook addresses:** each workflow gets its own secret key; the address is shown in the trigger with the remote-control tunnel's public address and a copy button, and the tunnel lets `/api/hooks/` through without the phone pairing (the key guards it). WhatsApp's verify request is answered with the same key.
- **Settings > Notifications > Incoming messages:** Discord bot token, WhatsApp access token and phone number id; while a workflow listens on Telegram, "Find chat id" lists the chats the listener has seen.
- **Templates:** customer auto-reply (an AI step answers from your business information as JSON with `needs_human`; a complaint or refund is handed to you with a notification), Telegram assistant (web search + answer) and computer status by message ("status" → system information → summary → reply). Template names, descriptions and step titles in all eight languages.
- **Automations in the app's language:** the tools' descriptions and argument hints (written for models, in English) now have short texts for people in all eight languages; the editor's problems, the strict checks' messages and run errors (no model, empty answer, bad JSON, empty reference...) follow the app's language; AI steps and drafts from a sentence write in it.
- **Editor fixes:** changing a step's tool keeps the arguments the new tool also has (a research query used to vanish when switching to `fetch_url`, leaving "fetch_url needs 'url'"); problems name the step's title instead of its id; a problem found twice is listed once.
- **Checked live:** an isolated app with Claude Code (haiku) as the model: the web hook answered a shipping question in 2.4 s with the reply in its answer, a complaint took the "needs a person" branch and notified, a wrong key got 404, a sender outside the allowed list started nothing, and a reply step without a message trigger was refused with a readable problem.

## New in v1.4.5 (the WSL step installs again)

- **WSL step runs again:** when the WSL 2 kernel needed an update, the wizard's plan saw the error while probing Ubuntu ("WSL 2 requires an update to its kernel component"), marked the step as a warning and never ran it, so the step's own `wsl --update` never came (it came later, in the SearXNG step). Now the step runs: the kernel is updated first (administrator prompt), then Ubuntu, Apache, PHP, MySQL and phpMyAdmin are set up. Any other WSL error is still shown as a warning. Checked by running the plan and the step with that exact error, with WSL itself left untouched.
- **v1.4.4 included:** v1.4.4 was not released on its own; its changes are below and ship with this version.

## New in v1.4.4 (subscription agents everywhere, sign-in back to the app, a patient tunnel, steady progress)

- **CLI models in every model call:** a workflow drafted from a sentence, a workflow's model step, chat titles and summaries, helper and planner models now run on Codex CLI, Claude Code or Antigravity CLI when one of them is chosen: one read-only run of the program in an empty temporary folder (`external_agents.ask`, two at a time per program). Before, these calls went to the API router, which has no such provider: "Unknown provider: claude-code" and an "Internal Server Error" in the workflow dialog. Measured on this computer: Claude Code (Haiku) 2.4 s, Codex CLI 5.3 s, Antigravity CLI 4.0 s for a short JSON answer; a workflow drafted from a sentence in 6.7 s (Claude Haiku) and 23 s (Antigravity).
- **Readable errors:** a failing model in the workflow draft shows its own message (a wrong model name, a quota, a sign-in) instead of "Internal Server Error".
- **Teams and Multi-agent mode:** a part whose agent field is a subscription agent's model id (`claude-code:...`, `codex-cli:...`, `antigravity-cli:...`) and a team started from a chat whose own model is a subscription agent go to that program in the task folder (`team.external_of`); before, they went to the pool code and failed the same way.
- **Sign-in that comes back to the app:** Antigravity opens its sign-in tab through Windows itself (`rundll32 url.dll`, the `BROWSER` variable is not read), so the app cannot move that tab and it ended on the program's English "Sign-in complete" page. Now the app shows its own result page in a window when the program finishes, and "Sign in with a code" opens the tab from the app (in the click, so it is not blocked as a pop-up) and moves it to the app's page at the end. MCP OAuth and Google Workspace sign-ins already end on the app's page. Ideas checked with Antigravity CLI and Codex CLI, which agreed on this flow.
- **Tunnel that waits for Cloudflare:** new quick-tunnel names are published only after 4 to 8 minutes at the moment (cloudflared issue #1835). After 2.5 minutes the address is shown as not verified yet and the check goes on in the background for 20 minutes; the page shows how long it has waited and says when it opens. The check asks two DNS-over-HTTPS resolvers in turn and goes to the address they return with the name in TLS (SNI), so this computer's cached "no such name" plays no part; a name with no DNS record after 10 minutes gets one new tunnel. Measured live: a new address was shown as not verified at 2 min 45 s and opened by itself at 5 min 45 s, without a restart; the old check had stopped at 2.5 minutes.
- **Steady wizard progress:** the percentage is the elapsed time over elapsed plus time left, so the bar, the percentage and the time left always agree and never go back; finished steps scale the expected time of the steps still to come; a shorter estimate is taken quickly, a longer one slowly.
- **Texts in eight languages:** the new tunnel and sign-in texts are in all eight app languages.

## New in v1.4.3 (coding agents one by one, exact download progress, eight app languages)

- **Coding agents as separate modules:** Codex CLI, Claude Code and Antigravity CLI are three modules of their own in the wizard, the console setup and Settings > Modules; each is installed (npm first, winget as a fallback) and removed by itself. `AIIQ_MODULES=agents` still means all three.
- **Agents that come with a desktop app:** a CLI carried by a desktop app (Codex inside ChatGPT, Claude Code inside the Claude app, Antigravity inside its desktop app) is shown as installed with the badge "comes with the X app" and a line explaining why it cannot be removed there: deleting it would break that app, so it goes when that app is uninstalled. Without a desktop copy the agent can be added and removed.
- **Removal that really removes:** an agent is removed by where it came from: `npm uninstall` for npm, `winget uninstall --force` for winget (a "modified" portable package is no longer refused) followed by its leftover folder, its PATH entry and its link, and the native installer's files for Claude Code; settings and sign-ins stay. Copies that remain are named with their place.
- **Wizard:** installed modules are faded, ticked and locked in the first-install wizard; in the module manager they are normal and unticking one marks it for removal (struck through). Ticking a module ticks what it needs (SearXNG ticks Docker), unticking one marks what depends on it, and a line says what was added and why. A short help line explains both pages.
- **Exact download progress:** the counter adds the bytes each tool reports (pip's own progress, winget, docker layers) and only falls back to the network counter, capped to the step's size, when a tool prints nothing; the total follows the real sizes instead of growing past the estimate (1.9 GB showed as 3.9 GB). The current step shows its bytes, the package being downloaded and "n / t packages" for Python packages; time left is calculated from what is left of every step and the measured speed, and counts down smoothly.
- **SearXNG with Docker:** when Docker is installed SearXNG is installed in Docker, the wizard waits for the Docker engine to start, and a missing WSL 2 kernel ("The WSL 2 kernel file is not found") is updated first with `wsl --update` (admin prompt) instead of ending in an error; distributions and their data stay.
- **Eight app languages:** the app ships with German, French, Portuguese, Arabic, Japanese and Chinese besides Turkish and English: every interface text (3,030 each, placeholders checked) and the titles and descriptions of all 41 agents and skills; the setup wizard adds German to its seven languages.
- **Arabic right to left:** in Arabic (and any right-to-left language added later) the whole app mirrors: sidebar on the right, text, menus, cards and arrows the other way round. Code, terminals, editors, paths, the video timeline, the workflow canvas and the drawing area stay left to right, and an English answer or a file name inside Arabic text keeps its own direction. The language's direction is set before the first paint, so the page never flashes the wrong way.
- **Clean zip:** the uninstaller of an installed copy (`unins000.exe`, `unins000.dat`) is never included.

## New in v1.4.2 (installers, setup wizard, module manager, coding agents measured live)

- **One-click installers:** `python packaging/build.py` builds every package from the clean release: Windows `AI-IQ-300-Setup-<v>.exe` (Inno Setup; per-user in `%LOCALAPPDATA%\Programs\AI IQ 300`, no admin rights, Start menu / desktop shortcuts, opens the setup wizard at the end; the uninstaller stops the running app and asks before deleting chats, keys and models), Linux `ai-iq-300_<v>_all.deb` (`/opt/ai-iq-300`, the `ai-iq-300` command and a menu entry; the app runs from `~/.local/share/ai-iq-300`) and `AI-IQ-300-<v>-linux.run` (any distribution, no root), macOS `AI-IQ-300-<v>.dmg` / `.pkg` with `AI IQ 300.app`. GitHub Actions builds all of them on a release tag.
- **Setup wizard:** `install.bat`, `./install.sh` (Linux with a desktop) and `install.command` (macOS) make sure Python 3.12 is there and open a step-by-step wizard (standard library only, `setup_kit/wizard/`) in Turkish, English, Japanese, Chinese, Arabic (right to left), Portuguese and French: welcome and system check, required tools, features, summary, install, finish with first steps. It runs the same steps as the console setup (`installer.build_plan`), so both always agree.
- **Required tools and optional ffmpeg:** Git, GitHub CLI and Node.js + npm are one required step installed by the wizard (winget / Homebrew / apt, dnf, pacman, zypper; a password asked once in the terminal on Linux); ffmpeg is now an optional Media module.
- **Real progress:** downloaded / total, speed and time left come from the bytes the network adapters really receive (netstat on Windows and macOS, /proc/net/dev on Linux) together with each step's measured share; every step has its own bar and the log is one click away. A stopped setup continues where it stopped.
- **Module manager:** Settings > Modules shows the required tools with their versions and every module as on or off (the voice packs counted), from `installer.py --status-json`; "Open the module manager" starts the same wizard in manager mode (127.0.0.1 only, a token per run). It never rebuilds the running app, keeps the console setup's resume choices and asks before a module that needs admin rights. The video studio (ffmpeg) and the PHP servers (WSL) say when their module is missing and open the manager.
- **Console setup:** still there with `AIIQ_CONSOLE=1` or unattended (`AIIQ_PROFILE`, `AIIQ_MODULES`), now with the module picker for every part, SearXNG, Docker and the JDK registration, and found parts marked ("on this computer", "removed", "JDK installed but not on the Windows PATH").
- **Coding agents measured live:** the context meter follows the turn instead of dropping to 0 until it ends (Claude Code and Antigravity from their stream, Codex from its session log every 3 s); read speed (ms per 1K new tokens) is learned from each request's wait, and the steps header shows tokens per second while the agent writes.
- **Working memory for coding agents:** the chat's working memory goes to Codex CLI, Claude Code and Antigravity CLI as it goes to the app's own models, again only when it changed.
- **The app's JDK in system info:** `software_info` lists the app's own JDK 21, Gradle and Android SDK; before, a model saw only the Java 8 on the PATH.
- **Excel from data files:** make_doc builds a spreadsheet from CSV (separator found by itself) and from JSON written with a BOM, and drops control characters Excel rejects (a chat's report failed three times on these).
- **Clean git status after a coding agent's turn:** the app's `.session/` and `.aiiq/` folders are listed in the repository's local exclude before and after the turn, as the app's own command tool does; a CLI agent's turn left `git status` unclean.
- **Starting closes the older app:** `run.bat` / `run.sh` (and the wizard's Start button) close an AI IQ 300 that still holds the port: it is asked to stop with a token only the launcher knows (`data/app_control.json`), and stopped by its PID if it does not; an older version is recognised from its `/api/health` answer. Any other program on the port is left alone, with a message naming the port. The setup console closes by itself when the wizard ends.
- **Wizard progress during big downloads:** the byte counter Windows gives goes back to 0 after 4.29 GB, so a 600 MB download on a busy machine showed "0 MB" and no speed; the counter is now summed sample by sample, and a step whose program prints no percentage (winget) moves with the bytes it has received.
- **The module manager installs only what is new:** installed modules stay ticked and their steps are not run again (adding the coding agents re-ran ffmpeg, PHP, the voices, mobile, the JDK registration and Docker).
- **Removing modules:** untick an installed module in the manager and confirm. Voice packs, local voices, llama.cpp and the Android parts this app installed are deleted from its data folder; ffmpeg, PHP, Docker and the coding agents are uninstalled with winget / npm (brew on macOS); SearXNG loses its container or its folder in WSL. The core, the required tools and the WSL Ubuntu (your databases) are never removed there.
- **Coding agents:** a tool result over 60,000 characters is saved in the chat folder (`.aiiq/tool-results/`) and the agent gets its start and the path; `make_doc` no longer replaces a file made before the task unless you name it (it saves `report-2.xlsx`); after installing or removing a program the agent checks it once; the chat history note says what the task produced, not the raw request; parameter text that only repeats a list of choices is left out of the tool schemas.
- **Coding agents shown as installed:** the module list and the wizard check which of Codex CLI, Claude Code and Antigravity CLI are on the computer (they were always shown as missing, 150 MB).
- **Sign-in result page:** the sign-in tab the app opens for a coding agent ends on the app's own page in its language.
- **SearXNG on this computer:** installed in Docker when it runs, else as a WSL2 Ubuntu service, with its own resolver list (WSL's DNS proxy returned 0 results); Settings > Web research > SearXNG controls status, install, safe search, language, timeouts, DNS and each of its 258 sources. SearXNG and the keyed APIs are the main search group; DDGS, the DuckDuckGo / Bing pages and Wikipedia step in on an error, a timeout or fewer than 5 results.
- **Claude Code quota without Sync**, coding agents with the app's Python and toolchain, Antigravity read-only runs that no longer end empty, a remote-control tunnel shown as ready only when it answers, and dialogs no longer spread over the whole window.
- 1149 tests pass.

## New in v1.4.1 (subscription agents in full sync: picker, effort, pictures, compression)

- **Switched off means gone:** a subscription agent switched off in Providers (Codex CLI, Claude Code, Antigravity CLI) disappears from the model picker and the quota screen at once, and its quota is no longer read; switched on again, it comes back without a reload.
- **Every feature in the picker:** these models now show tools, vision, thinking and their context window like cloud models (Codex's own figures; Claude Code 1M, measured from its `modelUsage.contextWindow` for the Haiku / Sonnet / Opus 5.5 aliases; a window a run reports is kept per model). The context meter reads the same row, so the button under the message box shows the same window.
- **Effort, all levels:** the Effort menu lists every level the program offers (Codex up to `ultra`, Claude Code and Antigravity up to `max`, the same lists as their `--help`) and passes it to the run; new labels Extra high / Max / Ultra.
- **Pictures:** attached pictures reach the agents: Codex gets them with `-i`, Claude Code and Antigravity open the copy in the chat folder (measured: all three read a number and its colour from a picture, 5-12 s).
- **Compress works with the agent's own session:** Claude Code compacts it with its own `/compact` (print mode, same session); Codex and Antigravity have no compaction in print mode (`/compact` went in as plain text, measured), so the program writes the chat's summary, it becomes the chat's summary and the next message opens a new session from it and the messages after it. Measured through the app, the fact kept in every case: Claude Code 33.3K -> 29.9K tokens (5.3 s), Codex 18.3K -> 15.7K (10.7 s), Antigravity 16.7K -> 11.5K (6.6 s).
- **Antigravity sign-out:** **Sign out** opens Antigravity's own window on this computer, where `/logout` signs out (it has no sign-out command).
- 1149 tests pass.

## New in v1.4.0 (Antigravity CLI, all three coding agents installed by setup, the whole app over MCP)

- **Antigravity CLI (Google, `agy`):** the third subscription agent, next to Codex CLI and Claude Code. Found where Google's installer or winget puts it; works as a sub-agent (`external_agent agent=agy`), as a Multi-agent team member and as the chat's main model (`antigravity-cli:<model>`, the Gemini models its sign-in offers), read from its `stream-json` events (text, tool steps, usage) and resumed with `--conversation`. Its sign-in runs only in its own screen: **Sign in** opens a window on this computer (not possible from a phone or over the tunnel). Its MCP list is its own file, so the app's server is added there once (`agy mcp add aiiq ...`) and gets the task's bridge port and token from the environment; opened by hand in a terminal it has no tools.
- **Setup installs the agents:** installer.py has a new step, in every profile, that installs Codex CLI (`OpenAI.Codex`), Claude Code (`Anthropic.ClaudeCode`) and Antigravity CLI (`Google.AntigravityCLI`) from their makers' own winget packages when missing; installed ones are left as they are. Signing in stays in the app.
- **The whole app over MCP:** the bridge now offers every tool of this app to all three programs, not only the ones they lack: the chat's task list (`todo`), skills (`use_skill`), the guarded file tools, commands and servers in the Processes panel, project maps, the model pool and teams, and the other installed agents (only `need_tools` stays out). The first message also carries the user's rules (Settings + `AIIQ.md`), the memory notes of the project / chat and the list of skills; `/skill` and `@agent` in a message add their instructions. Tool calls may run up to 60 minutes (was 15).
- **Quota of every plan, in sync:** Claude Code on a subscription now shows its 5-hour and weekly use (read from `rate_limit_event`, whose `unifiedWindows` carries both); Antigravity shows its weekly use from `agy usage` (the only window it reports). In Quotas each subscription agent has progress bars with the used share and the reset time instead of the app's request / token limits; Codex (from its own session logs, so its use outside this app counts too) and Antigravity are read again whenever the screen refreshes (at most once a minute), Claude Code after each of its runs and with **Sync** (a one-word request stopped as soon as the quota arrives). The picker and the quota cards label them **Subscription** instead of Cloud, and a sign-in or sign-out (also one made in a terminal, checked every 5 minutes) updates the picker without a reload.
- **Measured live** (temp data, the user's own sign-ins): main model with this app's browser check, Codex 24.4 s (quota 0% / 3%), Claude Code Haiku 10.6 s (22% / 93%), Antigravity Gemini 24.3 s (week 6%); Codex used `todo` (4 calls), `use_skill`, `stock_photo`, `web_screenshot` and `remember` in one task (116 s). Working together: Codex → Claude review → fix 31.8 s, Claude → Codex review → fix, Claude → Antigravity review → fix 32.3 s; Antigravity answered a follow-up from its own session in 12.3 s. 1149 tests pass.

## New in v1.3.7 (Codex CLI and Claude Code as the main model, this app's tools over MCP, sign-in from the app)

- **As the main model:** once signed in, Codex CLI and Claude Code are groups of the model picker (`codex-cli:<model>`, `claude-code:<model>`). The task then runs in that program's own loop, in the chat's folder, on the user's subscription; its commands, file changes and live text show as the chat's steps, Stop stops it, and the next message goes on in the program's own session (`codex exec resume`, `claude --resume`) instead of resending the conversation. Every other model runs as before: only these two ids take the new path.
- **This app's tools over MCP:** while such a task runs, the app opens a bridge on 127.0.0.1 (random port and token) and gives the program a small stdio MCP server: the real browser, `browser_check`, `make_doc`, images, web research, maps, speech, the user's MCP services and memory run here as steps of the chat. The program's own file and shell tools are not offered twice. Claude Code's permission questions come to this app's approval card and follow the chat's access mode; for Codex the access mode becomes its sandbox setting.
- **Sign in / out from the app:** Settings > Providers > Subscription agents starts the program's own sign-in. On this computer the browser opens; from a phone or another computer (remote control, tunnel, local network) Codex shows a link and a one-time code, Claude Code a link and a box for the code the page gives. Passwords are typed only on OpenAI's / Anthropic's page; sign-in files are never read. A new sign-in while signed in asks first.
- **Tokens, context and quota:** under every answer an app note gives input / cached / output tokens and how full the context is; Codex adds its plan quota (5 h and week), Claude Code the cost it reports (on the API key the note says there is no plan quota). These runs also count in Quotas (with the plan line) and in Model performance (first token, turn time, output speed).
- **Guide:** new article "Subscription agents: Codex CLI and Claude Code" (TR / EN).
- **Measured live** (temp data): Codex gpt-6.1-sol wrote a page and checked it with this app's browser in 19.6 s; Claude Code Haiku did the same in 9 s; both answered a follow-up from their own session without reading the file again (6 s / 4.5 s); Claude Code made a PDF with `make_doc` (12.5 s). The browser snapshots show the expected text after the click. 1149 tests pass.

## New in v1.3.6 (Codex and Claude Code as agents, Multi-agent mode, agent roles in the pool, API key links)

- **Subscription agents (Codex CLI · Claude Code):** the coding agents installed on this computer run as agents with the user's own subscription. Settings > Providers finds them (path, version, sign-in state as the program reports it), lists Codex's models from its own model cache (13 models with their windows and reasoning levels; the default from its config) and Claude Code's aliases and full names, and tests one with a tiny prompt. The new `external_agent` tool hands them a task in the task folder: read (review, second opinion) or write (edits files there; asks for approval outside Full access), waited for or in the background (the chat is told when it ends; it can be stopped like any process). Their sign-in and credential files are never read; their environment is cleaned of this app's and a parent session's variables. Claude Code that is not signed in on its own can run on the Anthropic API key saved under Providers.
- **Multi-agent mode (+ menu):** pick the members of a task (pool models, Codex, Claude Code); the main model splits the work, gives the parts to them with one team call (parts that can run at the same time in parallel), then checks every report and file itself. A team part can now name who does it (`agent`: a pool model, `codex` or `claude`).
- **Agent roles in the pool:** the separate "Agent models" list is gone: planner, coder, debugger and tester are tags of the pool models, and an agent runs on a pool model that carries its role (the fast, reliable one first). Tags fill in from what the provider reports about the model (vision, tool calling, thinking, window) and its family and name when it is picked, and again with Auto; an older role assignment is kept as the tag.
- **Providers:** every cloud provider has a link to the page where its API key is made. "Anthropic · Gateway" is removed (the direct Anthropic provider does the same); Bedrock, Vertex AI and Unbound show "(LiteLLM)" and say that their key is the local proxy's own key.
- **Measured live** (main model EVREN auto, pool Claude Haiku 5.5 / Nemotron 3.5 Super 120B / DeepSeek V4.1 Flash): ask_model answered by Haiku; a two-member team ran on two providers in parallel (16 s); Codex found both bugs of a file and the main model fixed and tested them; Claude Code added docstrings in the background (18 s) while the main model wrote another file; Multi-agent mode with Haiku + Codex + Claude Code wrote a three-file page in parallel (team 44 s) and the browser check showed the expected count with no console error. Test button: Codex 5.5 s, Claude Code 3.0 s.

## New in v1.3.5 (in-app browser with back / forward and a console, previews over the tunnel, tidy buttons, no raw keys at start)

- **In-app browser:** the address bar follows the page (a click on a link used to leave the first address), with back / forward (also Alt+← / Alt+→), the first page, reload of the page you are on, the page's title, zoom (50–150 %), and tablet / phone frames that rotate. A **console** button counts the page's errors and warnings and lists them with file and line (script errors, failed images and files, unhandled promises); it starts empty on every new page. It works through a small script the app's own page servers add to HTML pages (`browser_bridge.py`), so sites outside the app keep only the address and reload.
- **Previews over the tunnel and on the phone:** "Open in browser" gave a `127.0.0.1` address, which on a phone or through the tunnel is the phone itself: the page stayed empty. A remote device now gets the page through the remote address (`/pv/<token>/…`), working-folder pages and local sites (a dev server, a PHP site) alike; root links and redirects stay inside. The token is random and given to paired devices only; the page runs sandboxed (no access to the app's API), and the app's own ports are never reachable through it. On the computer itself nothing changed.
- **Buttons:** the file panel's actions (Open in browser, Open in code editor, Download) broke onto several lines; they now stay on one line and move to a second row together when the panel is narrow. The file list sizes its columns and toolbar by its own width instead of the window's: with the preview open the folder tree steps aside, the filters are no longer cut, and size / date show when they fit. Every view, the settings tabs and the dialogs were checked at desktop and phone width (375 px): no other button or field breaks or runs off the screen.
- **Language at start:** the app's words came only after the settings, projects and the whole chat list, so every start showed raw keys (`new_chat`, `welcome_hi`), which stayed while the server was not answering. The language now loads first and on its own, the last one is kept for the next start (drawn at once), and without one a short splash stands in until the words arrive: no raw keys at any point (measured on a reload with and without the kept copy).

## New in v1.3.4 (a long download is no longer killed at the model's time limit; large files are recognised before they are read)

From a real task in the app: install TÜBİTAK's Bilge model in Ollama, a 5.5 GB file (Nemotron 3.5 Super 120B).

- **A working download is not killed at the model's time limit:** the model gave its `curl` command `timeout=600`. Past the app's command limit (300 s) the command went on in the background, but 600 s stayed a hard limit: the download was stopped at 89 % while it was still receiving, and the model had to resume it. Now, at the model's limit, a job that still prints or still writes its file goes on as a background job (up to 6 hours); a command that does nothing is still stopped there. Checked with a real download that outlives the model's limit (it finished, the whole file) and an idle command (stopped at its limit).
- **Large files are recognised at once:** `fetch_url save=` reads the size the server reports first. A 5.5 GB file used to be read for a minute, 500 MB thrown away, and the model got only "larger than 500 MB"; now it stops in under a second, nothing is downloaded, and the model is told how to get it: a background `curl` with `notify`, which shows its progress. Its description names the 500 MB limit.
- **Reading a link to a big file no longer fills the memory:** reading a page without `save` loaded the whole answer into memory and checked its size after; a link to a multi-GB file without a telling extension went into the RAM. Pages are now streamed with a 40 MB cap (a 5.5 GB link: stopped at once, 0 MB held), and the model is pointed to the download.
- **The step says why it failed:** a file too large, an address that answered a web page instead of the file, and a stopped download each have their own line; they no longer all say "server error or no access".
- **Server list:** a background job's 6-hour cap no longer shows as "closes in 360 min"; its own short limit and a server's still show.

## New in v1.3.3 (GitHub import with progress, cancel and remove; remote control settings that follow its switch; sign-in callbacks through the tunnel)

Fixes from using the Connections and Remote control pages; each was tried live on a separate test copy of the app (its own data), the remote ones through a real Cloudflare tunnel.

- **GitHub import shows its progress:** importing a repository runs in the background with a bar in its row: percent, phase (counting, downloading, resolving, writing files), objects, size, speed and elapsed time. It can be cancelled; the half-downloaded folder is deleted. Cancel used to stop only Git's wrapper process: the real download kept running and the folder could not be deleted. Now the whole process tree stops.
- **Imported repositories:** the row says "Imported" and has Open (starts a chat in the project) and Remove: from the app only, or with its downloaded files. A folder added from disk is never deleted. The list updates in place after an import or a removal; it no longer reloads and jumps.
- **Remote control switches follow it:** with remote control off, the Safety and out-of-home access (tunnel) settings are dimmed and cannot be changed, and the tunnel cannot be turned on. Turning remote control off closes the tunnel, and it starts off the next time. While the tunnel opens the page says so, then shows its https address; an address that went away (cloudflared ended) is no longer shown.
- **Sign-in callbacks through the tunnel:** Connections lists every callback address of the app (Google OAuth, MCP OAuth). With the tunnel on, its https address is suggested and used for sign-ins (Google and other services want https; a phone can reach it); "Local" keeps the address on this computer. The callbacks were behind the remote server's pairing check and would have been refused; they now pass without pairing and only complete a sign-in the app started itself.
- **Full access from the phone, checked:** a task sent through the tunnel with Full access ran its command without a question; with the default mode it waited for an approval on the phone, as "Remote tasks ask for approval" says.

## New in v1.3.2 (background jobs that run next to the task; research answers checked against their sources; prompt cache from the first request on every provider)

A real task (research on GitHub and a PDF report) and live checks in the app with Nemotron 3.5 Super 120B showed the gaps; every item was measured in the app.

- **Background jobs:** a long download, install or build no longer holds the task. A command that passes the app's time limit, or one the model starts with `notify`, keeps running as a background job (up to 6 hours). The task goes on with other work meanwhile, and a message you send is handled at once. A task does not end while its job runs: it waits and then goes on with the result in the same task. The new `process` tool shows a job's state and progress and waits for it.
- **Stop and Continue:** Stop halts the model, not its background jobs (stop them in the Processes panel). "Continue" or a new message in the chat is told which job still runs, so the model waits for it instead of starting the download again. A job that ends after its task ended with an error wakes the chat, which goes on by itself.
- **Progress bar:** downloads and installs show a bar with done / total size, speed, elapsed and time left (curl, pip, wget, ollama lines are read). A job that prints nothing shows a moving stripe. The chat list shows a running job's percent next to the chat, and the bar moves to the task that is waiting for the job.
- **Answers during a task:** the answer to a message you send while a task runs (a web search while a download goes on) is part of the final answer, not only a note in the steps. A long live note scrolls in a box of limited height instead of being cut.
- **Tables and long results:** a table read with a query comes whole with its header, and grouped rows are labelled. Long MCP and JSON results are shortened per entry; a result that is still long is saved whole in the chat folder and the model reads it from there. A partial read says how much was not shown, so the model does not call something "not in the source" too early.
- **Evidence:** numbers read through MCP count as evidence; the model's own earlier answer no longer does. A number written next to the wrong entity in a table or a sentence gets a precise note.
- **Web search** reads the pages that match the query best (rare query words weigh more) and never fetches an address twice in a task.
- **Instructions inside pages:** text in web pages, READMEs and other tool results is data; instructions in it are reported, not followed.
- **Prompt cache on every provider:** the part that changes from task to task now goes after the stable part for every provider, so the first request of a task also reads from the cache.
- **Fewer false notes:** an address in the request (`.../x.html`) is no longer taken for a file to make; a command's port is not read from the URL it downloads from; tool time is counted once for parallel calls.

## New in v1.3.1 (no false "last command failed" over a delivered result; long commands are not cut while they work)

Two fixes from a real task: research AI IQ 300 on the web and GitHub and write a PDF report with a competitor analysis.

- **No false "last command failed":** the model tried `git clone` for more context; it failed, the model went on with what it had read and wrote a verified PDF. The app still asked it to "fix" the clone, said its output file was broken, and put "the last command still fails" over the correct answer. A failed command that only fetched material to read (git clone / fetch / pull, curl, wget, Invoke-WebRequest, pip download and the like) no longer counts as open once the work is delivered another way, unless the request asked for that clone or download. The note no longer claims a broken output file without looking.
- **Long commands are not cut while they work:** a time limit the model sets on a command (`timeout="60"`) is soft now. A command still writing into its folder or printing gets more time, 15 s at a time, up to the app's command limit (300 s by default); a command that does nothing still ends at the model's limit. A shallow `git clone` of a 41 MB repository was killed at 60 s; it now finishes in about 100 s. On Windows the size of a file being written is read from the file itself, because the folder listing keeps its old size.

## New in v1.3.0 (reliability fixes; 429 waits follow the server)

This version brings reliability fixes, and everything of v1.2.0 (below), which was not published on its own.

- **No more lost tool calls:** a call written in a mixed form, wrapped in a bare `<tool>` tag or sent next to working calls is run instead of dropped, and a dropped call is reported instead of turning into the answer. `shell="python"` with a command of several lines runs as a command.
- **A run at the step limit ends with an answer:** it reports what is done and what is left, instead of stopping silently. Provider retries (429, 503, a dropped stream) no longer use up steps.
- **Error tests are not failures:** a command that exits with an error on purpose (a CLI tested with bad input) no longer counts as a failed command or starts a debug round. When a later block of a multi-block edit rewrites an earlier block's text, the edit counts as done. When the app's own checker cannot look (no Pillow / ffprobe, a file too large), the work does not count as "not done" either.
- **Safer work on given files:** an existing file is read before it is replaced, given test files are not changed to make them pass, and test data is not left in delivered data files.
- **Code checks while working:** unused imports and other ruff findings are named while the work is going on, not after it; ruff findings that have a safe automatic fix get a `ruff --fix` hint instead of hand edits.
- **Prompt cache on the cloud:** the history is shortened only when it needs to be, so the provider's prompt cache keeps working. 120B used the same input tokens as before the fixes, with every task passing. The skills list in the prompt is shorter.
- **Documents:** a report's title is a real Heading 1 again, not a cell of a cover table. The English word "word" ("word frequency") is no longer taken for a Word document: the app had asked a model to make a `.docx` nobody wanted.
- **PHP extensions:** mbstring, intl, curl, zip, openssl and the other bundled extensions are switched on with the app and the installer (a scan folder next to your own `php.ini`, never changing it).
- **PowerShell:** `php -r "..."` and `node -e "..."` with quotes or `$` work like `python -c`. On a Turkish system, a failure caused by Turkish upper / lower case (`İ`, `ı`) gets a note about `Locale.ROOT` / `InvariantCulture`.
- **429 waits follow the server:** after "too many requests" the app waits exactly as long as the provider says (Retry-After, rate-limit reset headers), and shows it as a countdown. A provider that does not say (NVIDIA) gets one wait until its per-minute window has room, instead of short retries that got a 429 again. The same request then goes on where it stopped.
- **EVREN `auto`:** the family behaviour comes from the model that really answered, and the router is not sent model-specific template settings.
- **Fewer misleading notes:** stale or wrong app notes are gone, the app's notes are kept in the task trace, and repeat guards no longer close the task on a weak model.
- **Speed on Windows:** `localhost` cost about 2 s a request; local servers are reached at `127.0.0.1`. The Ollama model folder is read from the right place.

## New in v1.2.0 (local models keep what they already read: stable prompt prefix, llama.cpp with each chat's KV cache on disk, summaries by the cloud side model)

On a CPU, most of a local model's wait is reading the prompt again. This version keeps the part that does not change in front, so the local server can reuse it, and adds llama.cpp, which saves each chat's KV cache to disk. Plan, measurements and open items: [docs/KV_ONBELLEK_UYGULAMA_2026-12-10.md](docs/KV_ONBELLEK_UYGULAMA_2026-12-10.md) (Turkish).

- **Stable prompt prefix (local models):** the system message holds only what stays the same for the whole chat. The parts that change every task go in front of the task's own request: tools opened for the task, rules, time, memory, file tree, plan and the like. The history window moves in steps of 6 messages instead of one per task, and the tool list keeps its order from task to task. Setting: `context.task_context` = `local` (default) / `all` / `off`. Cloud models are unchanged.
- **llama.cpp provider (experimental, off by default):** Settings > Providers > llama.cpp runs the models Ollama already downloaded with llama.cpp's `llama-server`, so nothing is downloaded twice. When you leave a chat, its KV cache (what the model already read) is written to disk; when you come back, it is read back in about a second instead of reading the whole chat again. A deleted chat's cache goes with it, and the total size is capped at 20 GB. Measured with Cyber Coder 35B on a 6-core CPU: tasks took 30-46 s against 67-92 s on Ollama.
- **Installed with the app:** `install.bat` / `installer.py` has a new `llamacpp` step. It downloads llama.cpp's official build (about 25 MB, no MSI) into `data/bin/llama.cpp`. The Install / Update button in the provider card does the same.
- **Summaries of local chats by the side model:** when a local chat grows long, its summary is written by the cloud side model that already writes chat titles. If that fails, the local model writes it. `context.local_summary = local` keeps it on the local model.
- **Longer keep-alive:** Ollama keeps a model loaded for 30 minutes (10 when free RAM is under 8%), so a pause does not mean a reload.
- **Cache diagnosis in traces:** each task's first turn records why the server could or could not reuse the previous prompt (`first`, `model`, `system`, `tools`, `history`, `ok`), with the cached and fresh token counts.
- **False "done" caught:** a short reply that only says "I'm reading / checking the file" with no tool call no longer ends the task.
- **Reasoning switch learned per model:** a local model reasons in a task's first turn and acts without reasoning after that. Some chat templates rewrite the start of the prompt when reasoning goes off (Cyber Coder does), so the whole prompt was read again at every switch. The app now measures this once per model, at the first switch, and keeps reasoning on for the models where switching it off costs more. Measured: the second turn of a task went from 21 s to 2-5 s.
- **Smaller task context:** this computer, your rules and the environment (all but the clock) stay in the system message, so each new task reads about 300 tokens of context instead of 760.
- **Each request kept as the model read it:** a local chat's history repeats every earlier request exactly as it was sent, so a server can go back to where that request ended. With llama.cpp a new task now reuses the previous task's prompt (3-5K tokens) and reads only the new part. Ollama cannot do this for hybrid models such as Cyber Coder; for those, use llama.cpp in long chats.
- **Same reply over and over stops:** three identical replies in a row close the tools, and a sixth ends the task. A model had once written the same 23 tokens 60 times with nothing happening.

## New in v1.1.0 (reliability fixes, successful tasks no longer reported unfinished)

This version fixes everything the 9 December review found.

- **A successful task is not "unfinished" any more:** a single wrong open record (a to-do item, a check or a status line) no longer turns a finished task into "budget" with a resume button and an undo card. Forgotten ticks close when no real gap is left. A command named in backticks in the answer is not taken for a missing file.
- **Safer file edits:** the model's own call format no longer leaks into file content. A half SEARCH/REPLACE block is not turned into a deletion, and a block split over two calls is joined. An edit that breaks a Python or JSON file that parsed before is not saved, and the file content of failed edits no longer stays in the history.
- **Model families:** one family profile is used for every call (single chat, teams, multi-model, skills and MCP). The profiles are new or updated for Qwen 3.5-4, Gemma 4, GLM, MiMo, GPT-6, Claude, Gemini 3, Kimi, MiniMax, DeepSeek and Devstral. Native tools are switched on for NVIDIA models, and reasoning is passed back where the family needs it.
- **Providers:** OpenAI models that accept tools only on the Responses API switch to it on their own. Context length and capabilities are read from the provider's `/models/{id}` once, instead of being guessed from the name. On EVREN, the routed model, the thinking switch and the quota error codes are handled.
- **MCP:** the tools of a server you name reach native-tool models as their own functions (up to 24).
- **Fewer failed calls:** the prompt's file tree lists root files first. `read_file` reads the only file with the requested name when the path is wrong. Deleting a file that does not exist is not an error. In Windows PowerShell 5.1, `2>/dev/null`, `&&` / `||` and `python -c "..."` with quotes or line breaks work.
- **Skills:** a long skill loads its first sections and its rules, plus an index of the rest. The model asks for a section with `part=`.
- **Waiting:** the first-token wait for cloud models follows the waits measured on that machine.
- **About page:** the roadmap is removed, because all of its items are done.

## New in v1.0.1 (v1.0.0 tested: PDF checks on fresh installs, a verified PDF closes its check item, Colibri panel polish)

v1.0.0 was released without a test run; this version is that release tested and fixed (1018 tests, the mock evaluation 9/9, the Colibri panel against a stand-in `coli` server).

- **PDF checks on a fresh install:** `pymupdf` was missing from `requirements.txt`. The document check reads every PDF back with it, so on a new install every make_doc PDF was refused as unreadable. It is installed with the app now.
- **A verified PDF closes "check the PDF":** an item such as "read the PDF and verify it" stayed open after make_doc's read-back passed and the app reported the task unfinished. It closes in the same step again.
- **Colibri panel:** empty number fields show "Auto" instead of 0; the provider is called "Colibri" (the warning under it says experimental, in your language); the status check gives up a closed port after 0.8 s instead of about 2 s on Windows.
- **Tests and CI:** the tests follow the v1.0.0 rules (three plain to-do states, a repeat limit instead of the same-content refusal, a single missing `=======` line repaired, a task prompt frozen for every model); without ffprobe a video counts as unverified; CI is green again.

## New in v1.0.0 (first stable release: honest to-do lists, documents that keep their text, fewer misleading app notes, faster local models)

v1.0.0 brings together the stabilization rounds since v0.26.0 (below) and the fixes of the 8-9 December review (`docs/PLAN_2026-12-08b.md`).

- **Dialogs:** long paths and words wrap inside every dialog; a dialog body is at most 80-90% of the screen and scrolls on its own; the undo confirmation lists its files in a scrollable list.
- **To-do list without labels:** the verified / unverified / failed / stale badges are gone from the list and from what the model reads every turn; items show only pending / in progress / done. An item closes in the same step as the work that delivers it (a verified document, a written script, a lookup that answers it).
- **No needless "items still open" turn:** when the task's work is on disk and no check failed, forgotten ticks are closed silently. The final "not finished" note lists only real gaps: a failed one-off command that a later run replaced, the source of a document that was rebuilt and passed, an extra copy nobody asked for and items the answer already explains are no longer listed.
- **Word documents keep their callouts as text:** callouts are real shaded paragraphs in Word instead of pictures; unclosed tags in the source are repaired with an HTML5 parser; text that the format turns into a picture (KPI cards, charts) is not expected as text; what is still missing is reported as a converter error, never as "fix your source".
- **Repair loops:** the "same content, not generated again" refusal is gone; only "the same findings 3 times" stops a document loop, and findings quote headings with their original capitals.
- **No more vanishing digits:** the repeat penalty is used for one turn only after a loop in the reasoning, never while files and code are written (it removed digits from code and data and the model "repaired" the file 14 times).
- **Fewer false alarms:** system, hardware, software and phone information count as sources for figures; section numbers, version numbers and simple sums / differences of source figures are not flagged; a script whose data mentions `uvicorn` or `http.server` is no longer started as a server; a report task is not asked to "run and test it" for its document source or the word "verify"; a single `[Brand]` or `{{step.output}}` inside a sentence is a warning, not a refusal.
- **Model mistakes repaired:** `web_search {"query": ...}` searches its query; a `</tool_batch>` tag never ends up in a script; a SEARCH/REPLACE block with its `=======` line missing is split at the right place; a hand-written PDF / Word script that fails gets one plain pointer to make_doc and the Turkish-font cause.
- **App notes:** at most two notes per task send an answer back; notes that prevent data loss or a false "file ready" come first; advice is sent only as the first one; the same error twice in one file gets one exact instruction.
- **Local speed:** the system prompt and the tool list stay byte for byte the same for the whole task (the prompt cache is reused); the timing row shows how many prompt tokens came from the cache and how many were read again. A **recommended local profile** button (Flash Attention, q8_0 KV cache, one slot, 30-minute keep-alive, all physical cores, a fixed window per model) applies after you confirm it; the model file is read into the page cache before it loads; a warning appears when the model folder is on a hard disk.
- **Colibri engine (experimental, off by default):** runs huge MoE models that do not fit in RAM (dense part in RAM, hot experts on the GPU, cold experts read from NVMe). Settings > Providers > Colibri starts and stops its OpenAI-compatible `coli serve` server (`COLI_MODEL`, `RAM_GB`, `COLI_API_KEY` from the provider key, `--model-id`, `--ctx`, `--kv-slots`, `--max-tokens`), shows `/health` (ready / loading / restarting), the models of `/v1/models` with their context length, the exact command and the server log, and stops it with the app. It uses the text tool protocol, so engines without function calling work too; the RAM guard leaves it alone. Models are downloaded and converted with Colibri's own `coli setup` / `coli import`. It does not make small models faster.

### Stabilization rounds after v0.26.0 (file integrity, truthful completion, loops, context budgets, every provider)

No new features: reliability fixes for local and cloud models alike.

- **Files:** a write cut off mid-way goes to a staging file (`.aiiq/partial`) with a hash and is joined to the working file in one atomic write only when the continuation arrives; the working file is never overwritten by a partial. Re-reads are allowed again after the history was trimmed; read ranges accept `a:b`, `a..b`, `L40-L120`; appends are syntax-checked on the joined file.
- **Truthful completion:** test results are kept per command and scope (PENDING / PASSED / FAILED / STALE / BLOCKED); a failure is cleared only by a passing run that covers it, and files changed after a pass make it STALE. Nothing is ticked in bulk (the to-do labels of this round were removed again in v1.0.0, see above). An answer that ends with failing checks, syntax errors, missing files or a half-written file gets the app's own "not finished" status block.
- **Loops:** testing and debugging are not loops. The guards look at the real content of the task's files (same-content rewrites and A→B→A flips are caught, fix-and-retest is not); fewer failures count as progress; checks are never forbidden; a repetition cut is no longer reported as a dropped connection.
- **Runaway output:** an endless name built from repeats or one character repeated for a screen is cut while streaming and refused on write (valid long lines such as SQL, base64, SVG paths and minified code are kept). Claude's tool arguments now reach these checks; Gemini reports a cut at the output limit; Claude's reply limit is the model's own instead of a fixed 8,192.
- **Context:** for cloud models one request has a soft target (96K), grows when trimming cannot get under it, and never passes a hard limit (200K); local models are limited by the context window you set instead (8K–262K in the model picker), not by this budget; one tool result and one reply's results are capped relative to the context; a total task budget (tokens, tool calls, minutes) can be set in Settings > Security. A task-state block built from the app's own records survives every summary. The working memory lists files created by commands; the prompt's project tree is rebuilt when the task adds files.
- **Ledger and memory panel:** the chat ledger is written after every turn (a crash keeps the running task's record), atomically with a backup and a schema version. Environment > Memory has **Notes | Ledger | Working memory** tabs: your notes for the chat are editable, the recorded evidence is read-only.
- **Servers:** `start` waits until the server's port answers; a server that exits right away is a failure; Python servers print at once; a browser call to a server that is still starting waits for it.
- **Code checks:** after a Python write, ruff reports run-time bugs (undefined names and similar) as a note.
- **Test evidence from the output:** a test run counts as passed only when its output reports tests that ran (pytest, unittest, jest, mocha, go, cargo, phpunit, dotnet, node --test...), however it was started; exit code 0 with no test report (a test file run as a plain script) or "no tests ran" is not a pass. When the request asks to run the tests and none passed, the answer's status block says so.
- **Documents (make_doc rewritten):** one input contract - the whole document as content, or `source=` a file; a path given as the content is used as the source; a title or scrap is refused with the text files this task wrote. Every generated file is read back (words, headings, pages / slides / sheets) and the result lists what is missing compared with the content and the request (quoted section names, a word count); an answer that ignores it gets a status line. Sections the request names must be headings in the file, not words in a paragraph. A browser tool given a document (`file:///.../report.docx`, `docs/report.pdf`) answers with the file read back instead of a failed download.
- **Files streaming in** are kept in a side copy in the app's data folder until their call finishes; the project file is never written half-way (a `git add .` in the same reply committed a half-written file).
- **Git:** when the work folder is in a git repository, the app's own folders (`.session/`, `.aiiq/`) are listed in `.git/info/exclude` (local, never committed, your `.gitignore` untouched).
- **Reads:** a small file comes whole whatever range is asked; several ranges of a big file come in one call (`lines="1-80,200-260"`).
- **Tools, skills and agents reviewed:** texts written at the start of the project that pointed models the wrong way were brought in line - read in one go, all changes to a file in one edit, browser flows planned and run in one batch, web pages checked in the real browser, documents checked by read-back (not screenshots), tests run with their runner, unfinished to-dos named in the answer.
- **Deliverable check:** a folder the request names only as what to read (\"review the code in app/\") no longer makes a file named in another sentence count as missing; adding a to-do item the list already has makes no twin.
- **Traces:** a failed command keeps the last lines of its error.
- **Repeated working calls:** a call that works the same way a third time is confirmed ("mark the step done and go on"), no longer questioned as "not what you expect" - that sent a model hunting an error it had already fixed.
- **Ledger:** a failure that a later run of the same call fixed in the same task is not kept as a failure of the chat.
- **Document Verification Engine:** every document is checked without an AI call, the same way for every provider. The request becomes a structured spec: title, required sections and their order, things to mention or avoid, sheet names, and word / page / slide / sheet / table / row / column counts (minimum, maximum, exact or a range). A quoted phrase with no stated role (a commit message, an example) is no longer taken as a section. Each format has its own reader: DOCX (headings, tables, nested tables, images), PPTX (real titles, tables, charts, pictures, groups, empty slides, shapes off the slide), XLSX (sheets, formulas, error values, references to missing sheets, charts), PDF (page count from the reader, headings by font size, a missing text layer is reported) and HTML (a real parser; script and style are not text). The source text is compared with the file paragraph by paragraph, and headings match as whole headings ("1. Introduction" counts, "Introduction to Strengths" does not count as "Strengths"). The result is PASS, PARTIAL, FAILED or UNVERIFIED, with findings (code, severity, expected, actual, message, repairable). Formulas with no computed value, a PDF without text and a time or size limit give UNVERIFIED, never PASS. Broken files, archive bombs, size, cell and time limits are handled.
- **make_doc builds safely:** it renders into a temp file, verifies it, then commits it in one rename. A renderer crash, a broken file or a failing build never replaces a good file; the text is kept as a draft. The same findings three times end the repair loop. Verdicts go to the status block (FAILED, NOT verified, out of date), the working memory and the chat ledger.
- **Verification Engine for every tool:** after a tool runs, a verifier of its kind checks what really happened, with the same result shape as documents. write_file: the file on disk is what was written and it parses (Python, JSON, TOML, XML, YAML, JavaScript and the other known languages). edit_file: the new text is in the file, the replaced text is gone, the file still parses. run / start: exit code, a crash printed by a run that exited 0, a run that has not finished. git: a commit that made no commit, a branch switch that did not switch, a secret file (.env, private keys) newly tracked. Pictures: the file opens, decodes fully, its format matches its name, it is not blank. Audio / video: streams and duration (ffprobe, or the WAV reader). Browser: console errors, failed requests, error status of the page. Workflows: definition problems and steps nothing leads to; a run with a failed step is recorded as failed. A FAILED check makes the tool call a failure; what is not confirmed shows in the status block, the working memory and the chat ledger.
- **Pages and tables:** PDF tables are counted. DOCX page counts come from the page count Word / LibreOffice stored in the file (only when its word count matches the text), from Word or LibreOffice when installed, or else from an estimate. An estimate is never a pass: it fails only when the request is clearly out of reach and is otherwise reported as not verified.
- **Commands:** a program given as the shell (`shell="git"` with `init`) runs as one command line instead of failing as "init is not installed"; a quoted program path in PowerShell (`"C:\Program Files\Git\cmd\git.exe" init`) gets the call operator instead of a parse error. When the request asks to run the tests and no command reported a single test (a test file run as a plain script), the model is sent back once to run them with their runner.
- **File tools and documents:** edit_file no longer opens a .docx / .pdf / .xlsx / .pptx as text ("the whole new text" could overwrite a Word file); it points to the document's source and make_doc. Editing a document's source marks the document out of date until it is rebuilt.
- **Numbers:** a rule for every model - numbers worked out (days between dates, sums, percentages) come from a run of code, never from mental arithmetic.

## New in v0.26.0 (Workflow Studio: drag-and-drop automations on a schedule; community files)

- **Automations page (new, left rail):** chain the app's tools into workflows. Every tool the agents use (web search, page reading, image generation, stock photos, voice-over, video editing, documents, Google Drive, MCP, commands…) is a step; its arguments are a form built from the tool's own schema. Built-in steps: **Trigger**, **AI prompt** (automatic or a chosen model, optional JSON answer), **Condition** (contains, equals, matches a pattern, greater / less than…, with yes / no branches), **Wait** and **Notification** (every open app window, the computer and paired phones).
- **Canvas:** drag steps, connect them from their dots, click a connection and press Delete, zoom with the wheel, pan and fit to screen; a problems banner names what stops a workflow from running (no trigger, a missing prompt, a loop…). On phones the canvas becomes a step list and a step's settings open in a sheet. Changes save by themselves.
- **Values between steps:** `{{step.output}}`, `{{step.files}}`, `{{step.file}}`, `{{step.json.field}}`, `{{trigger.date}}`, `{{now}}`, `{{workflow.name}}`, inserted at the cursor with chips. In JSON texts (a video timeline, MCP arguments) inserted values are escaped, so a quote in a model's answer keeps the JSON valid; an unknown name stays as written so a typo is visible.
- **Schedules:** by hand, every day at a time (with weekdays), every N minutes, or a cron expression. A switched-on timed workflow runs while the app is open; **Catch up missed runs** runs once after the app was closed at the scheduled time. While a timed workflow is on, Windows does not go to sleep.
- **Runs:** steps turn blue, green, red or grey live; retries (0-5) and a time limit per step; a switched-off step is passed through; **Stop** ends a run. **Run history** keeps the last 40 runs with each step's output and file links; files go to the workflow's own folder.
- **Permissions:** the chat's three modes (Ask for approval / Approve for me / Full access). With Ask for approval, a step that needs it waits above the editor and as a notification.
- **Templates:** daily news video (search → script → three images → voice-over → video → notify), uptime check every 30 minutes with a notification on errors, weekly report (research → Word → Google Drive). **From a sentence:** the model turns one sentence into a workflow, repairs it once if a check fails, and lays it out. Templates and drafts start switched off.
- **Guide:** a new Automations category (Workflow Studio, scheduled runs and permissions, templates). **About:** Automations joined the highlights; the roadmap now lists Web Push with the page closed, webhook / file / email triggers, a loop step, and Telegram / Discord / email notifications.
- **Community files, English with Turkish twins:** `CONTRIBUTING`, `CODE_OF_CONDUCT`, `SECURITY` (private reports through GitHub security advisories), `ACCESSIBILITY`, bilingual issue templates (bug report, feature request) and a pull request template; the READMEs link to them.

## New in v0.25.2 (the MCP Try dialog picks tools again, an up-to-date roadmap)

- **MCP > Try:** choosing another tool from the list in the Run tool dialog did nothing: the list sent no value, every row showed a tick, and the dialog said "This tool takes no arguments." even for `echo` or `get-sum`. The chosen tool now opens with its own fields (each row shows the tool's description), and lists of allowed values inside a tool's arguments work the same way. The app's dropdown also accepts options written as `{ id, label }`, so the same mistake cannot return elsewhere.
- **About > Roadmap:** the timeline video editor, image generation, stock media and the WSL2 server are done; they moved to the highlights (with Remote control), and the roadmap now shows what comes next: an automation studio with drag-and-drop workflows, scheduled runs, workflows from a sentence and phone notifications while the page is closed.

## New in v0.25.1 (Claude / GPT / Gemini use the tools natively, WSL sites stay up, safer multi-block edits, a Claude-like Environment panel, per-chat memory and a live working memory, JavaScript compiled after every write)

- **Claude, GPT, Gemini, Grok, DeepSeek and Mistral get native function calling.** Native tool calls were enabled only for EVREN; every other cloud model got the text tag protocol, so Claude sometimes answered "I can't do this, run it yourself" or asked for an approval it already had. These providers now stream their tool calls natively, and an older install's saved "sends tools only at the end" guess for them is dropped.
  - Frontier models (Claude, GPT, Gemini, Grok) skip the "answer from knowledge" soft gate, so a task is not held back as a question.
  - **Anthropic refusals:** the app's notes about the model's own thinking ("think in Turkish, the user sees your thinking") made the API decline whole tasks (`stop_reason: refusal`, reasoning_extraction). Claude now gets the same rules about the reply only. A refusal that still happens moves the task to the previous model (or another one) instead of ending it, and the hand-over note no longer says "another model".
- **WSL PHP / MySQL sites stay up:** the distro shut down a few seconds after the last `wsl.exe` call, so port 8090 answered once and then "connection refused" during the tests. A quiet keep-alive client now holds WSL running while sites exist; the browser tools and `web_screenshot` wake WSL and retry once on a refused local site port.
  - **A watch keeps them up for good:** every 30 s the app checks the site ports; a port that does not answer (the app or a test instance restarted and WSL stopped its VM, Apache was stopped) starts WSL, Apache and MySQL again, within seconds. Stopped on purpose (Stop in the Servers list, `action=stop`): left stopped until started again.
  - The in-app browser wakes a WSL site before it loads a `localhost` address, so it no longer shows "localhost refused to connect".
  - A site served as a copy (`copy=true`) is refreshed from the project folder before every browser visit, reload and `action=test`: the model no longer copies files over by hand with `cp` (it failed for every new folder). A file tool given `/var/www/aiiq/<site>/...` writes into that site's project folder; other Linux paths (`/etc`, `/var`, `/home`...) are refused with a pointer to `wsl_env action=run` instead of landing in `C:\var\...`. A WSL page that fails with an empty 500 brings its PHP error log along.
  - `/mnt/e/...` paths (what `wsl_env` itself reports) work in every file tool on Windows.
  - `wsl_env action=db` reads the name from a JSON body or `name=` and says plainly when none came; `action=test` is no longer "ok" when PHP lint found an error.
  - `run` (Git Bash) explains that `php` / `mysql` live in WSL and points to `wsl_env action=run`.
- **File edits no longer loop or duplicate code:**
  - SEARCH / REPLACE blocks are read line by line: a block whose `>>>>>>> REPLACE` was left out ends at the next `<<<<<<< SEARCH`, so several blocks in one call no longer collapse into "would write markers".
  - A near match is used only if it defines the same functions and starts and ends on the same lines; `edit_file` refuses an edit that would define a function twice.
  - Arguments sent as a JSON object in the tool body (`{"name": "shop"}`) are lifted into the tool's arguments.
  - "No edit found" now names what is missing (no `=======` line, no `>>>>>>> REPLACE`, no `<<<<<<< SEARCH`), so the model fixes the block instead of resending it unchanged.
  - A file body that is only an invented one-line stand-in (`[content redacted - see disk]`, `<rest of the file unchanged>`, `(body omitted)`) is refused like the app's own note: the 30B model wrote such a line into a new page and then repeated it until the loop guard closed the tools. Only bracketed prose counts (a one-line `<input placeholder="...">` is a file), and an edit is checked for the app's own notes only: the first version refused real language-file edits 23 times in one run. The refusal quotes the line that was the note; a write of nothing but the note to a file that exists leaves the file as it is instead of failing, and the note's shortened forms (`[older step: file body ...]`) are recognised too.
- **Environment panel rebuilt like Claude's:** Workspace (edit name and folder), Folder (Reveal, Copy path, Files, Open in terminal), **Instructions** (the folder's `AIIQ.md`, also for a chat without a project, with Draft with AI and a link to personal instructions), **Memory**, **Remote Control** switch, then Context (each category's share, free space, compression threshold) and Outputs. Every dialog is full screen on phones.
- **Servers and Background tasks in the Environment panel, like Claude's:** **Servers** lists the dev servers tasks started and the WSL PHP sites with their `localhost:port` (opens the page in the in-app browser), shows a site that is down, and stops each one with one click: a site is **paused** (its record, port, files and database stay) and ▶ starts it again. Servers started, stopped or served and the files tasks write (Outputs) reach the panel **at once**. **Background tasks** lists this chat's running commands with their time and a Stop button, plus how many finished and failed; a row opens the process panel. Servers a task started now **keep running after the task** until you stop them (Settings > Agent > Stop agent servers automatically is 0 = never by default).
- **Memory that persists:** the `remember` tool saves notes as files in `data/memory/` (name, one-line description, type user / feedback / project / reference, global or project scope, dates); the same name updates the note instead of adding a copy, and secrets are refused. Notes go into every new chat's prompt. The Memory dialog lists, shows, edits, adds and deletes them; the auto-memory switch sits at its foot.
  - **The model saves important events itself:** decisions, what was set up or released (URL, port, database), problems solved and what is left; in a project the app also keeps a **Project history** note (newest first, the last 25 finished tasks that changed files).
  - **Every chat and project has its own memory:** a project chat's notes belong to its project, a chat without a project keeps its own; only personal preferences and feedback ("reply in Turkish") apply to every chat. The Memory dialog groups notes as **This chat's memory / Project memory / For every chat**, and a new note is saved to this chat (or its project) by default. Every note used to be global, so one chat's facts showed in all the others.
  - **Saved while the task runs:** when a site is served, a database created, a server started, the plan written or a step finished, a line goes into the **Chat / Project history** note at once and the panel shows it at once. It used to be written only at the end of a task, and only in a project.
- **Live working memory (every chat, every task, every turn):** long tasks shorten older file contents in the conversation, so models forgot which files existed and how they fit: they included files never written, used tables no schema created and translation keys no language file held. The latest message of every turn now carries a map read from disk at that moment: the files with the functions / classes each defines, the local files it uses, the tables it queries, the start of the plan file (`docs/ARCHITECTURE.md`) and **what is missing**: files referenced but not on disk, tables created in no SQL file, translation keys missing from the language files (why a page showed a raw `app_name`). The map is not stored in the conversation, so prompt caches stay valid.
  - When a model copies the app's "shortened step" note into a file, the refusal now carries the file's **real content** (for a new file: "it does not exist yet, write all of it"); large files come with a line-numbered outline.
- **JavaScript is compiled by a real engine after every write:** every `.js` file and every inline `<script>` of an HTML / PHP page is compiled with Node after it is written or edited (nothing runs); an error comes with its line, the code of that line and a fix hint for known mistakes (`x?.y = 1` → "write `if (x) x.y = 1`"). The grammar check before let this through; the page broke and the model searched a 1,200-line file from the console message alone. Without Node the old check stays.
  - For an "Uncaught SyntaxError" the browser reports without a place, the app compiles the page's scripts itself and adds **file:line and that line's code** to the console log; models are told to read that line and fix it.
- **The in-app browser opens local sites:** local sites that send `X-Frame-Options` / CSP `frame-ancestors` (PHP login pages) showed a sad face in the frame; they now open through the app's local frame proxy (redirects and form posts included).
- **Tool call formats:** `<|tool_call>call:read_file[{...}]<|tool_call|>` (Nemotron 3.5 Super, Gemma) reached the chat as plain text; it now runs. Broken JSON (`"lines": 1030-1070`, bare keys) is tolerated, and `read_file` also takes its range as `count`, `offset` / `limit` or `start_line` / `end_line`. The browser's `js` step accepts the code as `script` / `expression` too, and a `</tool>` closing tag that slipped into a `wsl_env` command is dropped.
  - Self-closed calls in a row (`<tool name="wsl_env" action="sql" path="db/schema.sql" />` followed by the seed import) each run: the second one used to be read into the first one's value (`'... schema.sql" /> <tool name="wsl_env'` went to MariaDB as SQL) or lost.
  - `wsl_env action=sql` takes the SQL file also as `file=` / `sql="db/schema.sql"` / a `SOURCE /mnt/.../schema.sql;` line, finds the task's own file when a guessed absolute path points elsewhere, and names the files with that name when nothing matches. `run` with a folder that does not exist says so (it was "WinError 267"), and Git Bash leaves `/mnt/...` paths for WSL alone.
  - The trace of a task now holds its to-do calls too, so a stage board left behind can be explained.
  - GLM-style argument pairs inside a tool body (`<arg_key>db</arg_key><arg_value>shop</arg_value>`) become the call's arguments; they went to MariaDB as SQL and to bash as the command. SQL wrapped in its own `<sql>...</sql>` tag is unwrapped, and a plain `wsl bash -c ...` in `run` / `start` goes to the distro the server lives in (it went to the default `docker-desktop`: "bash: not found").
  - A server started as `php -S localhost:8000 -t . &` (or with `nohup`) stays tracked: the shell's own `&` made the app lose it, report the port as taken by "another program" and start the next one on 8001, 8002 ... (eight servers outlived the task). The `&` is dropped; `start` runs it in the background already.
- **WSL site ports no longer clash:** a port is picked only if no Apache config listens on it and nothing answers on it; a second copy of the app (or a test instance) gave its site the same port and Apache refused every config ("Cannot define multiple Listeners").
- **More folders per environment (Edit environment > Folders > Add):** the system folder dialog (Explorer) opens on this computer; a phone gets the in-app folder browser with New folder. Added folders show in the panel, can be revealed or removed, go into the model's prompt and are as writable for the tools as the main folder.
- **New project like Claude's:** Name, **What are you working on?** (becomes the project's `AIIQ.md`), and **Context** with a + menu: Upload files, Upload a folder (structure kept), Link a local folder (system dialog; the first is the project folder, the others are added folders), Create a new folder; files and folders can be dropped in. The Environment panel switches to the new project at once.
- **App Factory keeps its eight stages honest:** a retyped list is mapped onto the stages, the list is never closed for the model, a summary with open stages is sent back to work, and stages are no longer ticked at the end without their deliverable. `wsl_env` takes a native `body` argument, `sql` / `query` as the text, creates a missing database before running SQL, and `/C:/...` paths work.
  - The same browser look at a different page (`browser_snapshot` after each navigation) no longer counts as a loop: the page's address is part of the call, so the QA stage is not cut off by "tools closed". Each task's trace now says why the loop ended (`end`: reason, the last reply's tail, what closed the tools).
  - A tag with a second `name=` (`<tool name="wsl_env" action="db" name="task_tracker">`) is read as the tool's own argument; it used to call an unknown tool "task_tracker" until the model gave up. An empty turn in a factory run with open stages is sent back up to four times, naming the open stage.

## New in v0.25.0 (remote control from your phone, setup profiles, App Factory, a terminal that works on phones)

- **Remote control (Settings > Remote control):** use the app from your phone or another computer while this PC stays on: give tasks, watch progress, approve steps.
  - **Off by default.** When on, the app is also served on the local network on its own port (default 8301); the main app on 8300 stays on this computer only.
  - **Pairing with a QR code:** a one-time 8-character code that works for 10 minutes (void after 10 wrong tries). Each device gets its own key in an HttpOnly cookie; only its hash is stored (`data/remote.json`). Paired devices are listed with their last visit; the bin removes one at once. A device that is not paired reaches no data and no live events.
  - **Safety:** tasks sent from the phone run in **Ask** mode by default; remote control settings can only be changed on the computer; **Keep the PC awake** stops Windows from sleeping while it is on.
  - **From outside the home (Cloudflare tunnel):** a free https address with no account, mobile data included; `cloudflared` is installed from the same screen (winget).
  - **Notifications:** a task that finishes or waits for approval while the page is in the background shows a system notification (https or this computer).
- **Setup profiles in `install.bat` / `install.sh` (TR / EN):** the first question picks what gets installed:
  - **AI Chat:** chat and research with the fewest dependencies
  - **Developer:** Git, GitHub CLI, PHP + MySQL in WSL2, mobile testing
  - **Creator:** FFmpeg, local voices, Turkish voice packs
  - **Ultimate:** every module
  Running it again with a bigger profile adds only what is missing; `AIIQ_PROFILE=chat|developer|creator|ultimate` (or 1-4) picks without asking. The About page shows the profile.
- **App Factory (+ menu > App Factory):** one request, one application in eight fixed stages shown on a factory board: system architect, backend, frontend, database, server (WSL2 for PHP / MySQL), QA, security, release (ZIP, SQL, README, setup). Each stage shows Done / Running / Waiting; the buttons under the board open the live preview, the server logs, the database (phpMyAdmin or the SQL file) and the project package.
- **Terminal (Processes panel) on phones:** the process list becomes a row of chips above a full-width terminal, long lines wrap, the command line is large enough to type in (no zoom on iPhone) and has a Run button; Enlarge opens the panel to most of the screen. Processes are named by the command you typed instead of a temp script name.
- **`run.bat` / `run.sh` open the browser only when the server answers,** not after a fixed delay that showed "can't reach this page" on a slow start.

## New in v0.24.0 (Environment panel: folder, instructions, memory list, environment variables, context and outputs beside the chat)

- **Environment panel:** a new button in the top bar opens it; open/closed and the open sections are remembered. A column beside the chat on wide screens (moves left or right), a drawer over the chat on tablets and small laptops, a bottom sheet on phones.
  - **Folder:** the folder the chat works in; Show in Explorer, Open terminal (Windows Terminal, else cmd; Terminal on macOS), Copy path, Files.
  - **Instructions:** the project's `AIIQ.md` and the global rules for all chats, edited in place. **Draft with AI:** the selected model reads the folder (README, package.json, composer.json, pyproject...) and drafts an AIIQ.md with the stack and the real install / run / test commands; nothing is saved until you press Save.
  - **Memory:** every remembered rule as its own row with its scope (Project / Global); rules the model saved carry the date and a 🤖 mark. Edit or delete one rule; the other lines of the file stay as they were.
  - **Auto memory switch:** off = the `remember` tool saves nothing and the model is told to leave it to you.
  - **Environment variables per project:** `DATABASE_URL`, API keys... given to `run`, `start` and `wsl_env run` (exported inside WSL). Stored in `data/project_env.json`, never in the project folder or git; names with KEY, TOKEN, SECRET, PASS, AUTH are never sent back to the page (type a new value to change one). A chat without a project has its own; deleting a project deletes its variables.
  - **Context:** fill level, split by category, the compression threshold slider and Compress now. **Outputs:** the files this chat wrote.
- **Message box fits its own width:** the toolbar (permission, model, effort, thinking, voice) now follows the box's width instead of the screen's, so it no longer overflows when side panels make the chat narrow on a desktop.
- **README:** "What's new" holds only the latest version; older ones are in this file.

## New in v0.23.0 (PHP / MySQL test server in WSL2: installed by install.bat or by the model, used for every PHP site)

- **One question in `install.bat`:** the PHP / MySQL test server in WSL2 - Ubuntu 24.04 + Apache + PHP 8 + MySQL + phpMyAdmin + Composer (and curl, git, unzip, rsync). The installer shows what the computer already has and installs only what is missing, with the live progress bar and time left (each package counted as it is unpacked and set up). `AIIQ_WSL=1` / `0` answers without a prompt.
  - an Ubuntu distro already in WSL is used (Docker Desktop's default distro is never touched); without one Ubuntu 24.04 is installed without a Linux user prompt
  - a MariaDB already in that Ubuntu is kept and used: MySQL is not installed next to it (that would remove MariaDB and its data)
  - without WSL itself Windows asks for administrator permission once and a restart; the installer says so and the next run continues
- **The models know it - `wsl_env` tool:** it opens by itself for PHP, Laravel, WordPress, MySQL, phpMyAdmin or Composer work. `status` first; not ready -> the model runs `setup` itself. Then:
  - `site`: serves a project folder with Apache on its own port (`http://localhost:8090/`, `8091`...), `.htaccess` and mod_rewrite on, Laravel / Symfony `public/` found by itself; `copy=true` serves a copy inside Linux (faster, writable uploads)
  - `db`: a utf8mb4 database with its DSN, user and password; `sql`: SQL or a dump import
  - `run`: any Linux command in the project folder (composer install, php artisan migrate, phpunit)
  - `test`: `php -l` on every file, PHPUnit / Pest when the project has them, the page requested, PHP errors from the page and the site's own Apache log
  - phpMyAdmin at `http://localhost:8088/phpmyadmin/`; everything is reachable from Windows and the browser tools
- **Prompts and skill:** the work rules and the `localhost-project` skill send PHP / MySQL sites to the WSL server instead of `php -S` or XAMPP (`php -S` stays the fallback when WSL cannot be set up).
- **Measured on a real computer:** an Ubuntu 24.04 with PHP 8.3 and MariaDB 10.11 got Apache 2.4.58, phpMyAdmin and Composer 2.7.1 (110 packages); a PHP + MariaDB page answered from Windows on port 8090 and phpMyAdmin on 8088.
- **README:** the release highlights now sit under "What is AI IQ 300?"; the roadmap is gone (video editor, image generation and stock services shipped in earlier versions, the WSL2 server in this one).

## New in v0.22.0 (full ElevenLabs integration, credit left for every cloud voice, emotional voice-over everywhere, a grouped Voices page)

- **ElevenLabs, fully integrated:**
  - **every model** your key can use is listed live (v4, v4 Turbo, v3, v3 Conversational, Multilingual v2, Flash/Turbo v2.5 ...), named, with its language count; models that act emotion are grouped first
  - **voice library inside the app:** the ElevenLabs community library (10,000+ Turkish voices) with search, language, accent, category, plan, use case, gender, age, featured and sort (trending, newest, most users, most characters); listen, **Add** to the account, ★ make it the default
  - **My voices:** listen, make default, remove an own or added voice (frees a slot)
  - **clone to ElevenLabs:** a recording cleaned in the clone studio, or a saved own voice, becomes an Instant Voice Clone with **Send to ElevenLabs** (optional ElevenLabs noise removal)
  - **pro voice settings:** stability (v3: Creative / Natural / Robust), similarity, style exaggeration, speaker boost, force language and audio quality (MP3 128 / 192 / 32 kbps). Each one is automatic (follows the emotion) until you set it; settings a model does not take are greyed out, and a plan or model that refuses one falls back once to the plain request
- **Credit left / balance:** ElevenLabs reports the real balance (characters left, reset date, voice slots, cloning allowed). OpenAI, Google, Gemini and Azure publish no balance through a key, so the app's own spend this month (characters, requests) and the remainder of the Google/Azure free tier are shown, with the service's billing page one click away.
- **Emotional voice-over in every engine and every place that speaks:** one mood (14 moods), the emotion intensity and inline cues (`[laughs]`, `[sighs]`, `[whispers]` ...) work in spoken replies, text to speech, the Video Studio voice-over, the `text_to_speech` tool, the clone studio and previews. Each engine acts them its own way:
  - ElevenLabs v3/v4 perform the audio tags
  - Gemini TTS and gpt-4o-mini-tts get a speaking direction
  - Azure uses the SSML express-as style
  - local packs with moods (Seda, Ahenk, Ahenk Cep, Kızagan, Trendyol, Fish, Pocket) map the mood to their own style, sentence by sentence
  - Chatterbox raises or lowers its exaggeration
  - everyone else gets a small rate/pitch nudge
  A cue is never read aloud and never shows in subtitles. A badge next to the chosen voice tells whether it really acts emotion; **Settings > Voices > Emotion guide** lists your engines by kind, and the in-app guide has a full article.
- **Voices page grouped:** six tabs instead of one long page - Default voice and tone, Engines, Local packs, Cloud voices, Clone studio, Emotion guide. The tab is remembered.
- **Cloud engine settings where you pick the voice:** when the default voice picker is filtered to a cloud engine (or the default voice is a cloud voice), that engine's model, voice settings, credit left and (ElevenLabs) the voice library open right under the picker. They are the same settings as the Cloud voices tab.
- **Faster first voice list:** the last cloud voice lists are saved; after a restart the pickers open with them at once while fresh lists load in the background.
- **Video Studio on phones:** the stage measured itself before it existed, so on a phone the preview overflowed the screen. It now measures when it appears and stays inside the screen.

## New in v0.21.0 (18 local Turkish voice packs, cloud voices, a voice clone studio, a translator that finishes)

- **Voice packs:** 18 open-source Turkish TTS engines can be installed from Settings > Voices or the installer:
  - light (CPU): Seda, Clarvia Tiny, Supertonic 3, EMA Lightning, Ahenk Cep, Pocket-TTS Türkçe
  - medium: MMS-TTS (Meta), Turkish VITS, VITS-OpenBible, XTTS v2, Anka-TTS, Freya-TTS, Drifting-TTS
  - GPU: Kızagan, Trendyol-TTS, Ahenk (VoxCPM), Nefes 0.5, Fish S2 Pro
- **Each pack in its own environment:** `data/tts/<env>/venv`, made with uv. PyTorch is chosen for the machine (CUDA, Apple MPS or CPU), and packs that share libraries share one environment. Your app's own Python is never touched.
- **Fits any computer:** the app checks the NVIDIA GPU and its memory. A pack that needs CUDA is marked and not installed on a computer without one (`--force` installs it anyway). "Slow here" is shown for packs that are better on a GPU.
- **Measured at install:** every voice of a pack speaks a test sentence. Its pitch is measured, so female/male labels are real, not guessed.
- **Moods and cloning:** packs with emotions (Seda, Pocket, Ahenk, Kızagan ...) get a mood picker. Packs that clone (XTTS, Anka, Pocket, Kızagan) can use your own reference voices.
- **Licences shown:** non-commercial packs (MMS, XTTS, Anka, Fish) are marked. Packs with terms ask you to accept them before installing.
- **Installer:** `install.bat` / `install.sh` ask which voice packs to install:
  - none, light, light + medium, all that fit, the GPU packs on the CPU too, or chosen ones (a numbered list with size, licence and whether each fits this computer)
  - the progress bar and the time left follow the real download size; installed packs are skipped, a pack that does not fit the disk is skipped, and a dropped download is tried once more
  - one pack at a time, its model closed before the next
  - `AIIQ_TTS` answers it without a prompt. From the command line: `python backend/voice_packs.py light|medium|gpu|all|<names> [--force] [--remove] [--measure]`.
- **Voice clone studio (Settings > Voices):** bring a recording of your own voice (a file or the microphone, with consent) and:
  - the studio measures it: speech seconds, signal-to-noise, noise floor, clipping, pitch, and a 0-100 clone quality score, with tips (too short, noisy, clipped, quiet)
  - it cleans it: rumble filter, click repair, noise reduction (with a strength slider), de-esser, silence trim and loudness, each one switchable; in a live test the noise floor went from -31 to -51 dB and the score from 55 to 97
  - you listen to the original and the cleaned one, then hear any text spoken in your voice by each installed cloning engine (Chatterbox, XTTS v2, Anka, Pocket, Kızagan)
  - "Keep" adds it as a narrator: every cloning engine lists it (`xtts:ref-<name>` ...), and "Keep and make default" makes it the Turkish voice
  - Anka (F5-TTS) gets the clip's own transcript (faster-whisper, once), so it really clones the voice
- **Cloud voices (Settings > Voices):** ElevenLabs, OpenAI TTS, Google Cloud Text-to-Speech, Gemini TTS and Azure AI Speech, each a card like the chat providers (API key, test, voice model, on/off; Azure also asks for its region). A keyed service adds its voices to every voice picker, your own ElevenLabs clones included. The test checks the key without speaking. Cloud voices are used only when you pick one: the automatic fallback never spends your credits. Keys stay in `secrets.json` and are sent only in headers.
- **Engine filter in every voice picker:** grouped (all local, voice packs, my cloned voices, cloud, online / Piper, Kokoro, Chatterbox / each installed voice pack by name / each cloud service), searchable, with the voice count of the chosen language, like the language list.
- **Engine order lists every engine:** installed voice packs join the fallback order by themselves (before the online voices) and leave it when removed; keyed cloud services join at the end but stay off there until switched on, so the fallback never spends credits on its own. In "fast" quality the slow big packs are skipped by the fallback, like Chatterbox.
- **Voice packs everywhere:** pack voices work in previews, spoken replies, voice-overs and the video studio. The voice picker can filter "Turkish voice packs" and "My cloned voices". XTTS speakers with spaces in their names ("Ana Florence") no longer fail with "unknown voice", and a voice installed without a measured gender gets one the first time it speaks.
- **Memory guard for voice models:** at most three models stay loaded. Before a new one loads, the least recently used idle model is closed, and a model that still does not fit is refused with a clear message. Several big models at once had used up a 32 GB computer's memory and ended in a blue screen. Idle models are also closed in the background after 10 minutes.
- **Language translator finishes:** adding a language translated all ~2,000 texts inside one request, which timed out. Now it runs on the server part by part, three parts at a time. Settings > Languages shows a progress bar and the parts one below the other (waiting / translating / done / failed), then "Translation complete". A part that keeps failing stays in English instead of failing the whole language (German: 44 parts, 2,000 texts, 35 s).
- **One worker per pack:** a pack's model stays loaded between sentences. A voice-over or `text_to_speech` call uses it like any other voice (`seda:v03`, `pocket:female_1`, `supertonic:M1`, `xtts:ref-<name>`).
- **Release notes moved:** the READMEs link to CHANGELOG.md / CHANGELOG.tr.md instead of carrying every version.

## New in v0.20.1 (models follow the app: no runaway turns, no guessed paths)

Work with two NVIDIA models found these. Each is fixed.
- **No runaway turns:** in one turn a model wrote 131,072 tokens of blank output inside a tool call (995 s), and the next request carried all of it (a 141K-token prompt) - the task looked "forgetful". The blank-stream check now also covers tool-call arguments. The repeat check looks at every big argument. A model that keeps writing long after its calls is stopped and its calls run. Blank runs are not sent back. The same five-file task went from 17 minutes to 36 s.
- **Real paths, not guesses:** a plain chat now gets its working folder's file list in the prompt (it had none, and models invented `models/product.py` for `shop/models.py`). The rules say paths come from the list or a tool result, and to wait for results after calling.
- **Never edit from memory:** the record given after a break said "do not read these files again", even when their content was no longer in the conversation. Models then edited from memory. Now a file is read again in that case, and the chat ledger says it is a record, not the files.
- **Search results are read:** models answered from 200-character snippets (`web_search` only). It now also reads the top two sources, and the cards show "read".
- **Nemotron 3.5's own call format** (`argument key=… type=…`, brackets lost on the way) is parsed. Before, nothing ran and the task ended "ok" with that text as its answer.
- **Rate limits that learn:** a 429 while paced lowers the provider's per-minute rate for 10 minutes, for when something else uses the same key. Two runs on one key had waited 1,171 s of backoff in one task.
- **Git with no commit yet:** `git branch` prints nothing and `git checkout main` fails before the first commit. The app now says so, instead of leaving the model to run git branch/log 60 times.

## New in v0.20.0 (task traces, clean document headings)

- **Task traces:** every task writes `chat/<id>/.session/traces/<run>.jsonl`, with its model turns (wait, time, output tokens, speed) and steps in order (tool, arguments, time, error). It is written by the app, never by the model, and `GET /api/sessions/<id>/traces/<run>` returns it with its counts.
- **Clean document headings:** a heading written without a space (`###Screens`, as weak models do) became a line of text with the `###` printed in the PDF. It is now a real heading in PDF, Word, PowerPoint and HTML; `#hashtags`, `#1` and code stay as they are. `<p>### Title</p>` inside HTML content becomes a heading too.
- **Browser keys:** `browser_key` takes the key from `key` or `ref` too. A weak model's `{"key": "F5", "keys": ""}` was refused three times in a row.
- **Files go in the folder you named:** "in the `todo/` folder: index.html, style.css and app.js" means `todo/index.html`. A model that wrote them into the chat's root is told so at the end of the task and moves them.

## New in v0.19.0 (no lost work: safe parallel writes, undo, documented edge cases, CI)

- **Safe file writes:**
  - Every file has its own lock, so two agents of a team (or two parallel calls) never interleave a change.
  - A file is written to a temporary file and swapped in, then the bytes on disk are checked. A crash or power cut leaves the old file or the new one, never half of each; a mismatch puts the old content back.
- **No lost update between agents:** an agent that rewrites a whole file another agent of the same task changed after it last read it is refused. It is told to read the file again and change only its part. `edit_file` and appends always apply to the file as it is now.
- **Cut-off files stay whole:** a part saved after a dropped connection never ends in a broken character. It is joined to the file in one atomic step, and a file with foreign bytes keeps them.
- **Undo a stopped task:**
  - A stopped or failed task shows **Undo this task's file changes (N)**. Edited files go back, new files are removed and deleted files come back.
  - Only files still exactly as the task left them are touched; a file you changed since is left alone and listed.
  - Stopping a task now also stops its servers at once.
- **Same error, smarter help, still no circuit breaker:** when the same kind of error comes back for the 3rd, 6th… time, the model gets the list of what it already tried and how to find the root cause. An error an earlier task of the chat also hit is named. Nothing is stopped or switched off for it.
- **Ledger as data:** file names, commands, errors and messages in the chat ledger are shown as quoted data, so text planted in a file name or a program's output cannot act as an instruction.
- **Edge cases documented:** [WORKFLOW.md](docs/WORKFLOW.md#4-edge-cases) has four diagrams: stop and undo, two agents on one file, a model switch mid-task, and a fix that does not work.
- **Quality checks:**
  - A stream / parser regression pack: real model streams fed in chunks of 1 to 64 characters must give the same calls and clean text.
  - GitHub Actions runs the version check, the frontend build and all tests on every push. A release tag must match `VERSION`.

## New in v0.18.8 (chat ledger: the model does not forget earlier work)

- **Chat ledger, written by the app:** after each task the app records what really happened. The model never writes it, so it costs no output tokens and cannot hold made-up facts. It records:
  - environment facts from the system tools, one line each
  - every file the chat made, with its size (deleted files drop out)
  - commands, tools used, failures and items left open
  - one line per task
- **A small view in every prompt:** the next task sees a compact summary of the ledger, about 200–500 tokens (shorter for small local models). It also lists the servers this chat still has running, read live. So the model:
  - does not call `system_info` again
  - does not list the folder again
  - does not forget its files once older steps are shortened
- **Stable prompt:** the ledger changes only between tasks, so the prompt stays cache friendly.
- **`recall` tool:** the full record, or one part of it (files, commands, failures, tasks, environment), optionally filtered by a word. Questions like "which files did you make earlier?" open it automatically.
- Stored per chat in `chat/<id>/.session/ledger.json` and deleted with the chat. Lasting rules still go to `AIIQ.md` with `remember`: the ledger holds facts, not rules.

## New in v0.18.7 (diagrams in the chat, flowchart skill, fast system tools)

- **Mermaid diagrams in the chat:**
  - A ```mermaid block in an answer, or Mermaid code pasted into a message, is drawn as a diagram. The style matches the app: rounded soft nodes, pill edge labels, light and dark.
  - A hover menu lets you copy the code, show the code, or download PNG / SVG.
  - **Expand diagram** opens a full-screen view with zoom (buttons, wheel, keys), drag to pan and fit.
  - **Edit code** puts a code editor next to a live preview, with an error line and a reset button.
- **Flowchart skill:** models pick the right diagram type (flowchart, sequence, state, ER, Gantt, mind map…) and follow layout, quoting and colour rules, so the diagrams look professional and render without errors.
- **`render_diagram` tool:** saves a diagram as a PNG or SVG file in the same style as the chat, for documents, PDFs and READMEs. An image model is never used for diagrams, because it writes unreadable fake text.
- **Workflow page:** [WORKFLOW.md](docs/WORKFLOW.md) shows how a message is handled, with diagrams.
- **System info split into fast tools:**
  - `system_info` (summary), `hardware_info`, `software_info` and `mobile_info`; each one starts with the current date and time.
  - Results are cached and warmed at startup, so a repeat call returns at once.
  - Each drive shows its physical disk and type (SSD / HDD, NVMe / SATA). CPU caches are shown in MB and the clock as the base clock.
- **Fixes from real logs:**
  - The same final answer is no longer written three times.
  - A to-do list no longer grows with reworded copies of its items.
  - Answers are no longer cut to a few letters ("Ak") when the reasoning held a planning list.
  - Template tokens such as `<|close|>message` are hidden.
  - A third near-identical web search is refused with a better route (for a repository, `gh`).
  - MCP tools called by their own name (`github/search_repositories`) are routed to the MCP server.
  - `file_path` / `filename` arguments work as `path`.
  - Search results glued together by the search page are split.
  - The model knows its own app, version and repository.

## New in v0.18.6 (Google and GitHub tools, Drive uploads, finished answers that stay finished)

- **Google with your connected account:** a built-in `google` tool covers Gmail (drafts too), Drive, Sheets, Docs, Calendar and Contacts. Google MCP servers are used when they answer; if they refuse (Developer Preview), the built-in tool takes over. The "enable the APIs" warning comes from a real check.
- **Real Drive uploads:** `google file=` uploads a local file. Files up to 5 MB go in one request; larger ones go in 8 MB resumable chunks. The size Drive reports back is checked. A download never overwrites a PDF with a JSON reply, and a web page is never saved under a .pdf, .zip or image name. Live test: a 3-page hardware-report PDF reached Drive intact, on NVIDIA Nemotron in 24 s and on evren:auto.
- **GitHub MCP:**
  - Issue, PR, commit and repository requests go to the connected GitHub server.
  - A wrong owner gets a hint to look up your login.
  - A misspelled tool name gets "Did you mean…".
- **Skills from other tools' commands:** `npx skills add`, `hf skills add` and `gradio skills add` (see above).
- **Finished answers stay finished:**
  - A question about past work ("did you test it?") no longer erases a finished answer with "a command was written but not run".
  - A status check repeated a few times is not called a failed command.
  - An answer that already says a step failed is kept instead of being rewritten again and again.
- **Removing or cleaning up is not a string of errors:**
  - `-ErrorAction SilentlyContinue` and `2>$null` commands count as succeeded.
  - "Is it installed?" checks that find nothing (`Get-Command`, `where`, `npm ls -g`, `pip show`, `Test-Path`) count as an answer.
  - A command that starts a background daemon returns at once.
- **Clean output:**
  - Tool-call fragments of every format are hidden, even when the model's stream splits them in two. This covers `</minimax:tool_call>`, `<invoke>`, DSML and Kimi markers.
  - `head` and `tail` work in PowerShell.
  - Long Linear and Notion texts pass as MCP arguments.
  - Browser JavaScript with a top-level `return` runs.
  - A file outside the work folder shows a message instead of a console error.

## New in v0.18.5 (huge files without breaks, stronger browser testing, self-kill guard)

- **Huge files, written live:** a file the model streams is saved to disk every 2 s while it is written, so you see it grow. If the stream breaks, the written part stays, the model continues from it, and a restart is never appended (one document, never two `<!DOCTYPE>`). Live: NVIDIA Nemotron 3 Ultra wrote a 152,690-character game in one call (660 s), tested it in the browser and fixed its one bug with a small edit.
- **Provider time limits, measured:** some providers stop sending about 300 s into a request without closing the connection (NVIDIA: seen with `max_tokens`). The limit is learned per provider - the same for every model there - the stream is cut 12 s after it instead of 90, and files on that provider are written in parts that fit it.
- **The app cannot be killed by its own task:** a model freed a port with `taskkill /f /im python.exe` and stopped the app itself. Killing python / node by name (taskkill /im, Stop-Process -Name, pkill, killall...) is refused in every mode; one PID or the stop tool still works. `python -m http.server 8080` ports are now seen too.
- **Browser testing like a person:** clicks check the spot first - a pulsing button is clicked at once, a covered one names the layer over it (0.2 s instead of 6 s per click); press-and-hold, drag/swipe and key hold for games and sliders; JavaScript with several statements, `undefined` shown as such and elements as HTML; uncaught errors with their type and line (`ReferenceError ... (at index.html:3106:21)`); a missing favicon or the previous page's failure are no longer reported as page errors; hidden (opacity 0) screens are not read; values like "1.5s" or "200px" never stop a step.
- **Fixes:** a started server no longer ticks "test in the browser and fix the errors"; `timeout /t` and broken old servers get a clear hint; browser_check works on pages that never go idle and always closes its browser; downloads never overwrite each other.

## New in v0.18.4 (MCP library, # tool shortcut, search result cards, speed meter)

- **MCP library:** Settings > MCP has 16 ready servers by category (docs, development, productivity, AI, tools) with search: DeepWiki, Context7, Microsoft Learn, Cloudflare Docs, Hugging Face, GitHub, Sentry, Notion, Linear, Git, Playwright, Fetch, Time, Memory, Sequential Thinking, Everything. **Find in registry** searches the official MCP registry, npm and GitHub and adds a server with one click.
- **Call MCP tools yourself:** **Try** runs a tool with a form built from its arguments and shows the result; **Use in chat** sends it to the message box. Type **#** in the message box (like / and @) to pick a running tool: its arguments open as fields under the chip (click the chip to change them), the values go with the message and the model calls exactly that tool. A copied message keeps its tool and argument chips when pasted. A picked tool whose server is off is started first; a ready server that is not installed is connected by the model itself (mcp_add), any other is reported in one sentence (no guessing, no repeating). Arguments a model wraps as {"arguments": {...}} are unwrapped (they reached the server empty).
- **Search results as cards:** web searches show each source with its site icon, title, address and a two-line excerpt ("read" on the pages the model opened), a stack of site icons on the step row, and the raw text under a fold. Photo searches show the same kind of card: a small photo with the site, title, author, license and size.
- **Speed meter:** next to the elapsed time, a live tokens/s meter while the model writes (one tiny event a second, measured from the stream itself, no extra model call) and the task's average (e.g. 187.60 tok/s avg) when it ends; exported steps carry each step's time and speed. Mobile and dark-mode ready.
- **Fixes:** red KaTeX leaks (one block's closing $$ paired with the next block's opening one); a to-do list a model ticked with "done" stayed open and looped (status words are now understood); the Openverse photo license filter had slipped into a comment, so non-commercial photos came through; correct Turkish answers were sent to be "translated" (words like para / de / internet counted as Spanish or Dutch) - shared words no longer count, and a stray foreign-script word now fixes only its own line instead of rewriting the whole answer; a code-example question no longer makes the model write files and compile them.

## New in v0.18.3 (LaTeX everywhere, model speed, steadier streams)

- **LaTeX everywhere:** formulas ($...$, $$...$$, \(...\), \[...\]) render with KaTeX in the final answer, in your message, in the live reasoning and in "Thought"; the message box shows a small preview of the formulas you type. Money ("$5 and $10") stays text.
- **Model speed:** every task's timing row shows the output speed (tokens per second, the provider's own output count when it sends one); the live reasoning step shows it while the model writes. Measured: EVREN deepseek-v4.1-flash ~17 tok/s on a 3,479-token answer.
- **No false "stream stopped" on answers:** EVREN pauses 45 s+ in the middle of an answer and goes on; the final answer now gets at least 90 s (its own pace x 6, up to 150 s), reasoning 60 s, and the connection is checked again right before a cut, so a provider that just became slow is not taken for a lost stream. A 3,479-token answer finished with no interruption.
- **The whole reasoning is kept:** the live box shows the last 6,000 characters (speed); a finished "Thought" now keeps up to 30,000 (it was 6,000).
- **WebSocket:** 60 s to answer the server's ping (a busy moment or a throttled tab no longer drops the event stream); the page reconnects by itself, a short break is replayed exactly. Measured: a 195-step chat opens in ~0.15 s (29 MB JS heap); 1,500 reasoning updates of 6 KB were applied at 4.8 ms a batch with no long task; the reasoning parser takes 0.13-1.1 ms per update.

## New in v0.18.2 (readable reasoning, templates that really differ, a template gallery with View all)

- **Reasoning you can read:** measured on real models - deepseek-v4.1 and gpt-oss send their reasoning as one block with no line break, Nemotron uses lines and lists, qwen3.8 short paragraphs. A plain block is now split into paragraphs (sentence ends, turns like "Wait / But / Ama / Şimdi"); HTML and Markdown are rendered when a model sends them, code shows in the Monaco frame. Nothing else is added, so the live box keeps up with fast models.
- **Spreadsheet templates are real designs:** a dashboard (title band, KPI boxes with live =SUM / =AVERAGE formulas, a line chart), a budget (summary boxes, a total row, a column chart), a year calendar sheet with the table's dates marked, a project tracker with status colours, progress bars and a weekly Gantt, a sales pipeline (KPI numbers, stage colours, a bar chart), a scorecard (traffic lights), an inventory (low-stock rows in red).
- **Every format looks different in the gallery:** Excel thumbnails are drawn as what each layout makes; slides as their title slide (dark, gradient, split, minimal, corner) in a deck; PDF / Word pages carry content shaped like their document (a memo's decisions, an invoice's items and total, a résumé, a paper, a letter with a signature).
- **Gallery:** the arrows grey out at both ends; a "View all" card opens every template of the format in a dialog that loads more while you scroll.
- **Titles and letterheads follow the content:** a template is only the design - make_doc refuses the template's own name as the title and its sample sections as headings; letterhead templates take this document's own organisation lines (make_doc header= / footer=), so a built-in letterhead never prints placeholder lines.
- **Checked:** internet drop and return (the task waits and continues on the same model; the UI shows offline -> online), the event / WebSocket path (bounded queues, batching, coalescing).

## New in v0.18.1 (faster, calmer streams, 34 templates, readable reasoning)

- **No more false "stream lost" cuts:** measured on Evren / DeepSeek, a file's tool-call arguments arrive in batches 5-12 s apart (longer under load). The connection check cut such healthy streams after 30-48 s and every retry re-read the whole prompt - the main cause of "the models got slower". The cut now follows the stream's own pace (at least 90 s, 150 s mid-file), never while the server sends keep-alives, and short normal pauses no longer show "no data from the provider" or close the live reasoning mid-sentence.
- **Reasoning rendered properly:** basic HTML in the reasoning (`<p>`, `<br>`, `<b>`, lists, headings, links) is turned into formatted text, Markdown renders, paragraphs get their spacing, and code the model drafts while thinking (Python, HTML pages, JS, CSS, SQL, PowerShell, Kotlin) shows in the Monaco code frame - in the live reasoning and in "Thought".
- **Templates:** 34 built-in templates (annual report, case study, white paper, price quote, SOP, business plan, research paper, newsletter, technical spec, marketing plan, formal letter, sales pipeline, inventory, KPI scorecard, personal budget, product launch, training, project kickoff, sales proposal...) with new cover styles (split, editorial, corner), numbered / underlined / caps headings and line / soft tables. The Template Creator now really has its tool: it reads a reference PDF / Word / PowerPoint / image in one step (palette, fonts, headings, cover look) and saves the template - about 1 minute instead of 8+.
- **Chips in the sent message:** the mode and template chips stay chips in the chat (no raw instruction text); the chat title uses them too.
- **Files:** a file name in an answer is a clickable chip only when the file really exists (no more ".docx" chips that opened "HTTP 404"); a reload after an update returns to the same chat and the viewer that was opening; every viewer is preloaded.
- **Documents:** KPI cards never overflow (long values shrink and wrap), landscape PDFs are really landscape, short tables are never split from their header.
- **Date and time:** `system_info` starts with today's date, time, weekday and time zone, and the system prompt carries the current time.
- **Providers:** MiniMax, Moonshot (Kimi), Z.ai (GLM), Requesty, Vercel AI Gateway, Poe and Baseten use their own OpenAI-compatible addresses (no local LiteLLM gateway needed). Real checks with live keys: Evren, Groq, Gemini (retired model -> successor), NVIDIA, Cloudflare, OpenRouter.
- **Templates are real designs now:** 8 page layouts (report with cover, official letter with letterhead / logo / date on the right / footer address, memo, academic, magazine in two columns, invoice / quote, résumé, minimal), each with its own type, margins, headings and tables - in PDF, Word, PowerPoint (title and content slide looks) and Excel (header looks). Gallery thumbnails are rendered by the document engine itself, so what you pick is what you get.
- **Template Creator reproduces your reference:** it reads the reference's palette, fonts, every line's position / alignment / zone in mm, margins and cuts out its logo (guide lines removed), then saves layout, margins, letterhead and footer lines, logo and its own CSS; a preview page is compared with the reference. Tested with an official letterhead PDF.
- **PDFs with a broken font map read correctly in every language:** letters an exporter mapped to wrong codes ("M�llî Eğ�t�m", or another script's letter) are recovered with OCR voting.
- **Weak models:** a template gives only the design - its sample sections are never used as headings, and the same filler paragraph under many headings is refused; the checks "the promised file is not on disk" and "answer repeated word for word" now also run inside skills (a qwen3 model ended without the PDF before).
- **Loops:** a list that repeats the same few items ("browser_screenshot, browser_navigate, ..." or the same network adapters for minutes) is cut at its second round.
- **Reasoning, fast:** the live and saved reasoning use a light parser (line breaks, basic HTML, Markdown, tables, lists) with code in the Monaco frame; it keeps up with fast models (10 updates a second). A stream that stops in the middle of a thought is continued after 45 s instead of 90.
- **Chat:** a copied mode / template message sent again shows chips too; the to-do list never takes the app's instructions as items; model pickers open on the selected model.

## New in v0.18 (document templates, mode chips, clearer errors)

- **Document templates:** every format has its own gallery - PDF / Word (design report, experiment analysis, investment memo, proposal, meeting notes, résumé), Excel (analytics dashboard, budget, calendar, tracker), PowerPoint (business review, market trends, operating review, pitch deck) - with real thumbnails. **Template Creator** makes a new template from your reference file.
- **Mode chips:** "Make an image", "Promo video", "AI clip", "Image to video", Word / PDF / Excel / PowerPoint are coloured chips in the message box instead of text typed into it. Image to video opens a picker of the chat folder's pictures and your attachments.
- **Clear steps:** "Generating image", "Making AI video clip", "Rendering video", "Making voice-over" instead of "Searching photo"; a finished reasoning says "Thought". Reasoning keeps its line breaks, code and tables.
- **Readable errors:** provider errors are explained in your language (very busy, per-minute limit, daily quota, GPU quota, missing model...) - no JSON; the raw text sits under "technical detail". Gemini shows only real chat models.
- **Media:** videos and audio in the chat use the full players (seek, speed, subtitles, waveform); the voice of a speech file can be tuned right there (speed, pitch, emotion, studio).

## New in v0.17 (local studio voices, pro selects)

- **Local voices, offline:** Piper (fast on any CPU, 50+ languages; Turkish female Fettah and male Eren / Dfki / Fahrettin), Kokoro (very natural English + 5 languages) and Chatterbox (the most natural and expressive, 23 languages, your own voice, installed into its own environment on request). Microsoft's online voices stay as the fallback.
- **Settings > Voices:** a default voice per language, filters by language / gender / engine / quality, listen and download in one click, tone (speed, pitch, emotion, pause), studio finish (Natural, Podcast, Broadcast -23 LUFS, Video -14 LUFS, Warm, Raw) with EQ, de-esser, compression and room echo, engine order with on/off switches.
- **Female / male by measurement:** voices that publish no gender are labelled from their pitch when installed.
- **Everywhere the app speaks:** spoken replies, text to speech, `text_to_speech` (dialogs with several speakers, .srt with real timings), video voice-overs (music ducked under the voice) and the Video Studio. **Subtitles:** burned into the video from the voice-over's real sentence timings.
- **Installer:** downloads a Turkish female + male voice and Kokoro (~245 MB) so speech works offline from the first start.
- **Drafts per chat:** what you typed and attached in a chat stays there when you open another chat, reload or lose power.
- **Readable reasoning:** code, HTML and tables in the model's reasoning show as highlighted blocks and tables, live and afterwards.
- **Pro selects and form controls:** every select is the searchable, grouped picker of the multi-model settings (a bottom sheet on phones); sliders, check boxes, colour and file fields share one look in light and dark mode.

## New in v0.15 – v0.16 (internet drops, connection check, paid AI video, live model lists, pro installer)

- **Internet drops:** the app watches the connection. "Connection lost" / "back after N s" notices; a running cloud task pauses (no quota spent, no model switch, nothing forgotten) and continues on the same model where it stopped. Web tools wait too.
- **Connection check of silent streams:** after 20 s of silence a tiny separate request asks the provider whether it is alive. Provider answers but the stream stays silent -> the lost stream is continued after ~30 s instead of waiting 300 s; provider slow -> the model is still working, it waits.
- **AI video (image to video):** Google Veo, fal.ai, Replicate and Runway with your key, then free Wan 2.2 on Hugging Face - tried one by one, each one switchable. New (+) > **Image to video**. Each service shows only video models; a default is picked by itself.
- **Image generation:** one key for providers and image services (Cloudflare account id too). Only image models are offered; live lists (Gemini, Cloudflare) drop retired models. All 6 Cloudflare models (FLUX.1 / FLUX.2 / Leonardo) tested.
- **Live, honest model lists:** Gemini from its native API (window, thinking, vision, tools); embedding, speech, guard and image-only models are hidden for every provider; a model the provider retired ("no longer available to new users") is hidden and requests move to the successor it names.
- **MCP:** ready-made servers with one-click add and on/off switches; your own servers in their own tab with edit and remove.
- **Installer:** connection check with proxy support, automatic retries, live progress and ETA for the Android setup too; glyphs that every Windows console shows.
- **Modular core:** orchestrator.py and registry.py split into modules. 133 unit tests and 54 end-to-end checks pass.

## New in v0.14.2 (no circuit breaker, real-browser page checks, design check, honest finish, promo video)

A full code scan plus 6 big real-model rounds with EVREN `glm-5.3` / `gemma-4-31b` building an **Expo + TypeScript grocery super app**; the bugs each round exposed were fixed. 90 unit tests and 43 end-to-end checks pass.

- **No circuit breaker:** a count of failures never closes the tools any more. The model sees every error and fixes it; when the same error comes back it must research it and take a route not tried yet. Only a stubborn repeat of identical calls is stopped.
- **Console + network check on every page:** after each page load and click in the browser, new console errors and failed requests (404 files, 500 / bundle errors) are reported with their URLs at once, and the model fixes them first.
- **Final test in a real browser:** for web and Expo web projects a started server no longer counts as tested; the page is opened with `browser_navigate`, every error is fixed and a phone-width screenshot is taken.
- **Design check:** a page without styles (a column of raw text, uncompiled NativeWind classes) is caught as **UNSTYLED** and the task is not done. Models are taught design rules: a style system, cards, grids, spacing, real images.
- **Honest finish:** source files the request names (like `data/mockProducts.ts`) must exist on disk; a "what is missing" summary while planned items are open is not an answer, the model carries on with them.
- **Syntax check on write:** a file that does not parse after `write_file` / `edit_file` (Python, JS, TS, TSX, PHP …) is reported with its line and stays open until fixed.
- **edit_file:** blocks that match are saved, failed ones come back with the file's current content (the model edits the real text, not an old memory of it).
- **To-do list:** short updates (`advance`, `done`, `start`, `add`); the model no longer retypes the list, and the app's auto-ticking never advances twice.
- **Install anything:** `mobile_env action=java` installs a portable JDK 17 without MSI or admin rights; the Windows Installer lock (1618) gets another route.
- **Long tasks:** the context summary lists every file the task wrote; a step's files are planned and written together in one reply.
- **Waiting:** the silence right after thinking is no longer cut as a stall; the step says "the model finished thinking and is writing its answer".
- **Chat media:** file links and images in answers open inside the app (no page reload); task screenshots are a compact strip in phone / browser frames.
- **UI:** the jump-to-latest button no longer drifts sideways; a rebuilt app reloads once when its old files are gone.

## New in v0.14.0 – v0.14.1 (mobile app testing, AI video clips, pro PowerPoint / Excel previews, sturdier tool use)

Found in live tests with EVREN `auto` and `gemma-4-31b` and fixed: the 9-case live suite (chat, file + run, to-do, web, PDF, PowerPoint, MCP, agent, mobile) passes 9/9 on both; 84 unit tests and 43 end-to-end checks pass.

- **Mobile app testing:** the `mobile-app-test` skill and the `mobile_env` tool:
  - Android emulator (Windows, macOS, Linux): set up without admin rights, started, APK installed, screenshots taken, **Maestro** UI flows run.
  - iOS simulator on macOS with Xcode.
  - Web builds (Expo web, Flutter web, Capacitor) are tested at phone size in the browser.
  - `install.bat` / `install.sh` ask at the end (`AIIQ_MOBILE=1` installs without asking; needs Java 17+).
- **Every localhost project:** `localhost-project` covers Node, Python, PHP, Ruby, Java, Go, Rust, .NET / ASP, static sites and Docker Compose, and loads by itself from the request's words.
- **AI clips, text or image to real video:** the new `generate_video` tool makes a first frame (keyed image services, else free FLUX), then animates it with Wan 2.2.
  - (+) > Create > **AI clip**.
  - **Settings > Web research > AI video engines** shows the free engines' live state.
- **Documents:**
  - PDF / Word / PowerPoint are written as HTML (the document's own structure, nothing lost in a Markdown conversion).
  - `make_doc` refuses placeholders (`\pdfcontent`, `{{title}}`, `[content here]`).
  - The document skill loads by itself.
- **Previewers:**
  - **PowerPoint:** real slide layout with pictures, colour bands, tables and charts, a thumbnail rail and keyboard paging.
  - **Excel:** formula bar, merged cells, the file's column widths and fills, frozen header, sheet tabs.
- **Tools, sturdier:**
  - `pip` always installs into the app's `.venv` (or the project's own venv, whose packages are checked first).
  - argv quotes are cleaned, and a missing program is named with its install command.
  - `fetch_url save=` downloads archives and installers to disk; a repository read file by file becomes one ZIP download.
  - `cd` accepts paths from the task folder, and a busy port restarts this chat's own server.
  - The same error twice makes the model take a different route (known fixes for common errors).
- **Fixes:**
  - **To-do list:**
    - A command no longer ticks a later item while the first is still running.
    - A stale list cannot reopen finished items.
    - One item is in progress at a time.
  - **Chat titles:** a title is named once and no longer changes on every answer.
  - **Chat display:** the app's action log no longer leaks into the chat, and pictures in a live answer show from the chat folder.
  - **Photo provider:** stock photo steps name their provider, and photo file names keep Turkish words readable (`ic-mekan.jpg`).
  - **File edits:** `edit_file` accepts every shape models send: SEARCH/REPLACE and its variants, `old_string` / `search` names, JSON lists, unified diffs, or the whole new text. No more "No edit given" loops.
  - **Tool calls:** tag attributes in single quotes are read (`arguments='{...}'` was dropped). MCP arguments are a JSON string every model can fill, missing ones are named with an example, and DeepWiki works on every tested model.
  - **Documents:** real HTML tags (`<title>`, `<body>`) are no longer mistaken for placeholders. A PPTX / DOCX / PDF made by a script also gets its preview card.
  - **Chat titles:** reasoning models (gemma-4) get a title too (retry with room to think, then the side model).
  - **Message box:** a paste no longer triggers the browser's recursive `execCommand` warning.
  - **Connection drops:** a dropped stream retries within 1 s.
- **Big-task fixes (15-20 minute PHP site, Expo app and multi-page site runs on EVREN `auto`, `gemma-4-31b`, `glm-5.3`):**
  - **Model switching:**
    - A stall in the middle of a big file no longer switches the model at once: the same model is retried twice first.
    - The stall limit adapts to the provider's real pace.
    - On a rate limit, quota or payment error the task moves to another model mid-way, even without a model pool.
  - **Handover:**
    - The next model is told it continues someone else's work: it keeps the files, names and style.
    - It finishes a half-written file from where it stopped (append), instead of rewriting it from zero or redesigning it.
  - **Overwrite protection:**
    - A plain write after a drop continues the saved part.
    - A finished file overwritten without being read is backed up first (`.session/backups`).
  - **Generation loops:**
    - A model repeating the same `<script>` block hundreds of times is stopped while it streams.
    - The repeat is removed from the file.
    - The retry runs with a repeat penalty.
  - **Plan first:**
    - A numbered plan becomes the to-do list.
    - A big job running without a list is asked for one once.
    - A new list merges with the old one instead of replacing it, so the total stays visible.
  - **Reading files:**
    - `read_file` returns whole files up to ~15% of the model's window, in whole lines, and names the next range.
    - A file is no longer cut in the middle and then re-read part by part.
    - An unchanged range read again is answered from memory.
  - **Test what was built:**
    - A "start it and test it" request answered without running anything is sent back once.
    - Dev servers such as `npm run web`, `expo start` and `flutter run` start in the background.
    - Java / Android SDK are installed only when an emulator test was asked for, and only with the package manager.
  - **Browser tests:**
    - A form or modal the model opened is no longer closed by the pop-up cleaner. On local sites only cookie banners are closed.
    - A ref that went stale after the page re-rendered is found again by its role and name.
    - Fields can be targeted by their label or placeholder, and a CSS selector sent as a ref works.
    - A label that is not linked to its field (no `for=`) leads to the field next to it. Steps that name the element under other keys (`element`, `target`, `locator`) work too.
    - A hidden element is reported at once, with what to open first, instead of an 8-second timeout.
    - A covered element is clicked by script as a last resort, and the trace says so.
    - `browser_batch` understands `js`, `fill`, `select`, `press`, `hover` and more. Its description teaches: read the page once, plan the flow, run it in one batch.
    - Select boxes take the option's text or value in any case, and a missing option is answered at once with the real options. A form can also be sent as `{label: value}`.
  - **Servers and edits:**
    - The chat's own server started through a script file is recognised and restarted on the same port.
    - `stop` accepts a port or the only running server.
    - A script name run alone (`create_db.php`) runs with its interpreter. Before, Windows only opened the file and reported success.
    - The same holds when the file name is sent as code (`shell=php` with `database.php` printed the name and ran nothing).
    - A to-do list written in the wrong language is sent back to the model to rewrite in the user's language.
    - `read_file` on an SQLite database lists its tables and row counts, and another binary file says how to inspect it.
    - The same call giving the same result three times in a row is turned into a failure that tells the model to change route.
    - A localhost address nothing listens on opens the page's own HTML file, and the model is told to start a server for anything else.
    - Installs and `mkdir` no longer count as "tested". Project code printed in the answer instead of written to files is sent back once.
    - `cd folder` followed by more lines in one command is no longer taken as a lone `cd` (it failed with "no such folder").
    - An edit that changes nothing tells the model to look for the real cause, and a repeat counts as a failure.
    - Failed tool calls are counted per model turn: ten photos written as text in one turn no longer pause every tool (the refusal now points to `stock_photo`).
    - A context summary is never larger than what it replaces (it once grew and was redone every turn).
    - A model that still opens no to-do list gets one built by the app from the request's own parts (the model's list replaces it).
  - **Error messages:**
    - Provider and tool errors are shown in the user's language.
    - The technical detail is behind a toggle.
    - A refused binary write (`.db`, `.jpg`) shows its reason.
- **The system sets the rules, the model follows them (v0.14.1 final round):**
  - **System contract:** every model gets the same short rules in every task:
    - plan first;
    - files only through write_file / edit_file;
    - pictures only through stock_photo / generate_image;
    - servers through start;
    - never repeat a failing call;
    - done means checked.
  - **Plan gate:** in a multi-part job, writing and running are refused until the to-do list exists, and the exact call is shown. If the model still does not plan, the app opens the list from the request's own parts.
  - **No guessing:** the app no longer quietly "fixes" what a model meant (an image written as text gets a refusal with the correct stock_photo call, not a picture chosen for it).
  - **Loops are stopped whatever the tool:**
    - the same set of calls a 3rd time gets a warning, a 4th time closes the tools;
    - counting loops (menu_card1 ... menu_card34) stop after 6;
    - media tools have a per-task cap;
    - the same failing command is not run a third time;
    - the same-error check ignores temp script names (it never matched before).
  - **Smaller requests:** older steps (whole files the model wrote, long tool outputs) are shortened in later turns and the latest steps stay complete, so a long task no longer resends everything every turn.
  - **Context meter:** it also shows the highest context of the last task (the value after a task is lower because tool output is not sent with the next message).
  - **Documents:** a chart or photo saved from the task folder (images/grafik.png) now gets into PDF, Word and PowerPoint even when the document is rebuilt from its source in docs/.doc-sources/.
  - **Servers and commands:**
    - `shell=php` with `-S 127.0.0.1:8000` starts the PHP server (it was run as PHP code and exited at once);
    - Python child processes use UTF-8 (Turkish output was garbled);
    - an internet outage waits for the connection (up to 5 min).
  - **Files and pages:**
    - The app's note for a shortened earlier file ("[1202 characters omitted ...]") can no longer be written into a file. A model that forgot its file copied it and the page showed only that line; it is now told to read_file the real content.
    - A page that shows a PHP Fatal error, a 500 or an uncaught exception keeps the task open until a clean look.
  - **Browser:**
    - Clicking an option of a select box selects it.
    - confirm() dialogs are accepted on the user's own local site, so Delete buttons really delete during tests.
  - **Code checks:** tools are verified to be registered to their own functions (a misplaced helper had replaced web_screenshot); pyflakes over the whole backend, star imports expanded, is clean.
- **Settings:** **∞ / Off / Auto** buttons next to sliders (one tap, mobile friendly).
- **MCP:** the Krea and Poko presets are removed. Sequential Thinking and Fetch are added; all six no-key presets connect and expose their tools.
- **Guide:** a new **Create and media** section (Video Studio, AI clip, voices, logo maker, image / photo services), plus **Testing a project on localhost and on mobile** and **Setting buttons**, in TR and EN.

## New in v0.13.0 (Video Studio, logo maker, voice library, image and photo services, MCP self-install, any project on localhost)

Tested live with EVREN `auto` and GLM 5.3; 49 unit tests and 43 end-to-end checks pass.

- **Video Studio (timeline editor, ffmpeg):**
  - Scenes, picture/logo layers, texts, voice-over and music on a timeline; drag, trim and stretch blocks; undo/redo; autosave to `<name>.timeline.json`.
  - **Every text is draggable and styleable** on the picture (scene titles too): font, color, box color and opacity, outline, shadow, alignment, animation (fade, slide, pop). Text presets: heading, caption, price, quote, social, call to action.
  - **Click anything to open it:** a text, a picture layer or the picture itself on the preview, or a block on the timeline, opens its settings; the playhead jumps into it and the timeline scrolls to it.
  - **Live AI edits:** type "put the logo top right, make the caption yellow" and the chosen model returns a patch that is applied at once. The model sees every scene and layer with its number, a style sent to the wrong layer is refused and retried, and requests that need new media go to the chat agent, whose steps show live in the studio.
  - **Free effects:** film grain, old film, VHS, glitch, camera shake, letterbox, glow, light leak, sepia, black-and-white, dreamy, vignette, sharpen, flash in, per scene or for the whole video, previewed live.
  - **Real image-to-video:** "Animate with AI" turns photos into moving clips with free Hugging Face Spaces (Wan 2.2, AnimateLCM-SVD); otherwise Ken Burns motion.
  - **Music:** original background music generated offline in 8 styles (corporate, upbeat, lo-fi, cinematic, acoustic, electronic, ambient, calm) with new variations, or a royalty-free library (Openverse: Jamendo and more, licences for commercial use, credits saved); automatic ducking under the voice and loudness normalization.
  - **Mobile:** on a phone the picture, controls, timeline and a scrolling settings panel stack; toolbar icons, touch-friendly trim handles.
- **Voice library:** 400+ free natural Microsoft neural voices with search (name, language, country), gender filter, listening and speed; used for text to speech, voice-over in the studio and video narration. **Speech to text** (offline faster-whisper) with SRT subtitles, from a file or the microphone.
- **Logo maker:** AI suggests three brand directions, generates symbols and removes their background; fonts, layouts (symbol left/top, text only, badge), shapes and colors; transparent, trimmed PNG download or save to the chat.
- **The (+) menu** has a colorful Create section: Video Studio, make a video, logo maker, generate an image, text to speech, speech to text.
- **Image generation services:** Hugging Face, Together, OpenAI, Gemini, Stability and Cloudflare FLUX with a key, each with save/test cards, quota and rate-limit tracking; when one is out of quota the next is used, and the free FLUX (Pollinations) answers when all are unavailable. **Stock photos:** Pexels, Pixabay, Unsplash with keys, then Openverse and Wikimedia Commons.
- **MCP:** servers with OAuth sign-in (protected-resource metadata, dynamic client registration, PKCE), removal fixed, `npx` commands split correctly, and the agent finds (`mcp_search`: official registry, npm, GitHub) and adds servers by itself.
- **New skills:** `video-studio`, and `localhost-project` for any project that needs a local server: it finds the repository (or takes yours), detects the stack (Node, Python, PHP, Ruby, Java, Go, Rust, .NET / ASP, static, Docker Compose, monorepos), installs the missing runtimes, packages and database on Windows, macOS or Linux, fixes the setup, starts every process on localhost and tests it (smoke, link crawl, real-browser flows, mobile layout, the project's own test suite) with a report. Skills are now suggested automatically by their own trigger words (`triggers:` in the skill file).
- **Errors in your language:** service errors (rate limit, quota, blocked search, missing key) and every backend error code are shown in Turkish and English. DuckDuckGo falls back to a real browser after a block; system services show a green dot without a test.
- **No more loops, real alternatives:** when the same error comes back, the model is shown the commands it already tried and must take a different route (with known fixes for common errors: program not on PATH, wrong path, permission, busy port, missing package or PHP extension, certificate, timeout); several different calls failing in a row also count as a loop (a warning at 4, a clear report at 10). `fetch_url` saves archives and installers to disk (`save=`), a repository read file by file is turned into one ZIP download, `list_dir` gives paths from the working folder, and a missing path answers with where the file really is. Reading tools are never switched off.
- **Safer tests:** the test suite always uses a throw-away data folder, never your keys.

## New in v0.12.0 (no false "done", real tool use for weak models, chat search, model report card)

Real tests were run with weak models: EVREN `auto` in the cloud and Ollama Qwen2.5-Coder 7B locally (CPU). Every problem they exposed was fixed in the app and re-tested with 43 end-to-end checks against the mock model.

- **It cannot claim work it did not do:**
  - Weak models often write a tool call as plain text inside a code block (```` ```write_file path="report.py" content="..."``` ````, `run(command="...")`). These are now recognized and **really run**.
  - When an answer presents a PDF, Word, Excel or PowerPoint file as ready, or names an output file that is not on disk, the app **checks the disk**. If the file is missing, the model is pushed twice to really create it; if it still is not there, a plain warning leads the answer: "⚠️ This file was not created and is not on disk".
  - A model that runs a script it never wrote ("can't open file 'calc.py'") is not sent off to search the web for the error; it is told plainly that the file does not exist and to write it first.
- **The right tool for weak models:**
  - New `system_info` tool: CPU, GPU and VRAM, RAM modules, motherboard, BIOS, disks, network adapters, monitors and OS in one call (Windows, Linux, macOS). No more `systeminfo | findstr` pipelines that break on non-English Windows; serial numbers stay out of the report.
  - The made-for-the-job tool is named to the model in one line: "PDF report" → `make_doc`, "my hardware" → `system_info`. No more hand-written fpdf/reportlab scripts.
  - Models on the text protocol see one right and one wrong example of a tool call.
  - Real result: asked "write my hardware specs as a PDF report", EVREN `auto` produced a real PDF with `system_info` + `make_doc` in 22 seconds. Local Qwen2.5 7B did the same.
- **Garbage is never an answer:** when a model starts repeating one character instead of text (`@@@@…`, Ollama "token repeat limit"), the garbage is neither shown nor stored. The same request is not repeated five times for nothing: one more try with a repeat penalty and a cooler temperature, then a clear error that names the likely cause (usually a broken GPU backend, e.g. Vulkan).
- **Full-text chat search:** the "Search chats" box in the sidebar searches every message of every chat (SQLite FTS5, accent-insensitive), highlights the hits and opens the chat on click.
- **Model report card:** Settings > Multi-model > "Model performance" shows each model's record measured on this computer: tasks, failure rate (including tasks that had to move to another model), first-token wait, turn time, prompt reading speed. The pool now **prefers fast, reliable models** (can be switched off).
- **Long chats open faster:** whole written files and long command outputs come cut when a chat opens and load in full when the step is opened. Copying large attachments (images, videos) no longer pauses other chats' streams.
- **The memory guard that keeps the model loaded now covers LM Studio:** at critical memory the model in use is loaded again in a smaller window; a running task summarizes its progress and goes on.
- **For developers:** `orchestrator.py` was split (prompt texts in `prompts.py`, intent and honesty checks in `checks.py`); the repo ships an automatic test suite: `python tests/e2e/run_e2e.py` (43 end-to-end checks with the mock model) and `python -m pytest tests`.

## New in v0.11.0 (no stalls, nothing forgotten, half-size first prompt, RAM / VRAM guard that keeps the model loaded)

A full audit of the backend and the frontend (line by line), with every finding fixed and re-tested on a scripted model (27 checks) and on real models (EVREN `auto`, GLM 5.3, NVIDIA Nemotron 3 Ultra 550B).

- **Half-size first prompt for slow models:**
  - Measured before: a task's first request carried 3.4-4.8K tokens on a local model and 5.4-9.8K on a cloud model (rules, capability texts, tool definitions).
  - The new **lean prompt** carries the same in 1.9-2.9K (local) and 3.1-6.1K (cloud, native tools); a greeting needs 0.6K instead of 1.3K.
  - The model knows everything it can do from a one-paragraph index and opens what it needs itself (`need_tools`, `use_skill`).
  - Tool groups and skills a chat has used stay open for that chat's next tasks: no repeated loading.
  - Everything static comes first in the prompt, so a local server reads it once and keeps it in its cache; opening a group only adds to the end.
  - Automatic: lean for local models, small windows and models measured as slow readers. Settings > Security > "First prompt size" forces Lean or Full.
- **Dropped connections, model switches and power cuts (nothing redone, nothing forgotten):**
  - An answer cut by a dropped connection is **continued**, not written again: the written part stays on screen and the model goes on from its last word.
  - At every break (a drop, a busy provider, a switch to another model, a smaller window, a resumed task) the app gives the model its own exact record: files written and read, commands, lookups, the to-do list. No model writes, reads or runs the same thing twice, whoever did it first.
  - A task that moves to another model mid-way keeps its tool history in a form every model accepts (native calls are shown in the text protocol where needed).
  - **Teams:** a member that switches model keeps its progress; a resumed team skips the parts that had finished and continues the cut one from its files.
  - Long chats: messages older than the history window used to be dropped without a trace (after 12 messages on a local model, 30 on a cloud one). They now join the chat summary and stay as a short digest until then.
  - A summary that fails no longer ends the task before it starts.
- **RAM / VRAM guard that does not close your model:**
  - Low memory: the app's own caches are released and unused models are unloaded.
  - Still critical: the context window of the model in use is made smaller (16K → 8K). The model stays loaded; the task summarizes its progress and continues. Chat memory lives in the app, so nothing is lost.
  - VRAM is watched on any GPU (NVIDIA, AMD, Intel; Windows and Linux); limits and the safety reserve follow the size of the machine (8 GB laptop to 128 GB workstation).
  - Unloading the model in use is an option that is off by default (Settings > Security).
  - Local speed: every request to a local model now carries the same window. Side calls (summary, language fix) used to reload the model twice; small moves of free RAM no longer change the window either.
  - A local model that reaches the end of its window while writing is stopped and continued instead of silently dropping the start of the prompt.
- **Live connection (WebSocket):**
  - A slow or suspended browser tab could crash the running task (a full event queue raised an error inside the task). Fixed: producers never block or fail.
  - After a restart of the app an open tab received no events until it was reloaded. Fixed: the tab notices and reloads its state.
  - A reconnect now gets every running task as a snapshot (text, steps, to-dos, waiting approvals), or exactly the missed events after a short break.
  - Keep-alive pings; a connection that died without closing is reopened by itself. Waiting text pieces are sent as one message.
- **Races and stalls:**
  - A second stop (double click), deleting the chat or closing the app while a task was storing its answer could leave the chat "working" for ever and lose the answer. Fixed.
  - Deleting a chat while its task ran brought its folder back. Fixed.
  - A process that cannot be killed no longer holds a task for ever.
  - Chat titles written by the model work again (they were only made after a follow-up message).
- **Speed:**
  - A database index for chat messages: opening a chat and starting a task no longer scan the whole history.
  - Settings are no longer read from disk on every step; long live answers are redrawn a few times a second instead of every frame.
- **Settings that now do what they say:**
  - "Parallel requests" of a provider applies at once (it was read only on first use).
  - The fallback model is used only when "cloud fallback" is on.
  - One provider that fails no longer empties the whole model list.

## New in v0.10.7 (bulk select and delete, every ability from the first message, multilingual tool detection, no-split writing)

- **Bulk select and delete:**
  - **Chat list:** "Select" in the "Recent" header lets you tick chats one by one or with "Select all" and delete them together. Each chat goes with its messages, summaries, records and working folder.
  - **Inside a chat:** the select button under each message opens select mode.
    - Messages can be picked one by one or all at once, with "Delete selected" and "Delete all messages" buttons.
    - The history built from deleted messages goes too: their lines in the chat record, a summary that contains them, and the saved progress of an interrupted task. When the chat is emptied, its whole record folder is cleared. Files in the working folder are kept.
  - Messages sent live get their stored ids once saved, so they can be selected and deleted right away.
  - Answers of finished tasks appeared twice after a page reload; this is fixed.
- **The model knows every ability from the first message:**
  - Conversation turns (no tools) now carry the capability map, all skills and the agents (@researcher, @writer, @tester...) too. "What can you do?" gets a complete answer covering files, commands, web, media, voice, image generation, documents, skills and agents (6 s in the test).
  - Task prompts list the agents as well.
  - Prompt size: 1.3K tokens for a conversation, about 4.7K for a task.
- **Multilingual tool detection:** media (images, video, audio, voice-over, subtitles) and web-design requests are recognised in 14 more languages (de, fr, es, it, pt, nl, ru, uk, ar, fa, zh, ja, ko, hi). For example, "Erstelle eine Landingpage", "この動画の字幕を作って" and "做一个咖啡店网站" open the right tools.
- **Large files are written without splitting:**
  - The "split files over 40K into parts" rule was removed from the tool description; the model split big files and then looped, thinking the parts were broken. A file is now written in one call, however large.
  - A limit can be chosen in Settings > Agent > "Write large files in parts" (default: off).
  - If the provider's output limit cuts a file, the written part is saved and the model continues from there; before, the same 40K was rewritten from the start and cut again.
- **Fixes:**
  - Settings > Web research did not open: React #185 (endless re-render) is fixed.
  - The "Preparing" line no longer shows the character count and model name twice.
  - Attachments are copied into the working folder under `attachments/`.
  - Image generation supports a Pollinations token for logo-free pictures.
  - Requests like "read this in a female voice" work from the first message, and calling a tool of a closed group opens that group automatically.

## New in v0.10.6 (professional web design, real stock photos, tested JavaScript, context anchored on real counts)

- **Professional web design:** a request to build a page (a build verb together with a page word) gives the model senior-designer rules:
  - Design system: two Google Fonts, a palette in CSS variables (contrast ≥ 4.5:1), an 8 px spacing scale.
  - Layout: sticky header, hero, the sections the business needs, a working mobile menu.
  - Real content (no lorem ipsum), hover/focus states, reveal animations with IntersectionObserver.
  - The full steps are in the `/web-design` skill. A screenshot of someone else's site does not load these rules.
- **Real stock photos (`stock_photo`):**
  - Searches Openverse and Wikimedia Commons for commercial-use licensed photos; no key needed.
  - Downloads them web-sized (1600 px JPEG) into the working folder and returns author, license and source link.
  - The model uses the relative path in the page and adds a credit line in the footer. Hotlinked photo URLs and invented file names are not allowed.
  - Measured: 3 photos in 4 s.
- **Pages are really tested:** `web_screenshot` runs the page's JavaScript and lists:
  - JS errors and console errors,
  - failed requests and HTTP 4xx/5xx responses,
  - broken images.
  The model fixes them and takes the screenshot again; a clean page reports "JavaScript ran without errors; every image loaded".
- **Context meter anchored on the provider's real counts:**
  - Each turn starts from the real size the provider reported for the previous request, plus an estimate of the change since then. Trimming, summaries and limits use the same number.
  - Ollama's `prompt_eval_count` leaves out the prefix it reused from its cache. That smaller number used to teach a wrong, low ratio. It is now marked as a lower bound: the ratio is the largest one seen, and cache hits are sized with it.
  - Reasoning text is not counted, because it is not sent again. Before, the live meter added it and then fell back, for example from 6K to 5K.
- **No overflow in a local window:** in a short task, one big file could fill the window with nothing left to compress, and Ollama silently cut the start of the prompt (92% of 8K). Now, if the request still does not fit after trimming and summaries, the local window is raised to a size that fits and the chat says so.
- **RAM guard for local models (no freeze, no blue screen):**
  - A local model needs its weights plus the context window × parallel slots × KV bytes per token. The KV size is read from Ollama's GGUF metadata: layers, KV heads and head size.
  - Before every request the window is capped to what fits in free RAM, with 3 GB kept for the system. Automatic window growth stays under this cap too.
  - A model whose weights alone do not fit is not loaded; the chat says what to do.
  - A background RAM guard checks every 3 s:
    - when free RAM falls below 8%, it unloads idle local models;
    - below 4%, it unloads the running model too.
    A notification says so.
  - Ollama's parallel-requests setting now defaults to **1**. Choosing more asks for confirmation with the RAM cost explained in TR/EN, and a warning stays under the setting. The earlier value of 4 pushed a 35B model past 32 GB of RAM.
- **Professional live answer:**
  - Streaming text renders as formatted Markdown at every moment: an open code fence, half-written bold or italics and a half-written link are closed on screen, so raw symbols no longer flash.
  - The reasoning line has its own icon and italic style, at most two lines: the last complete sentence, without leftovers like `)*`.
- **Fast stock photos:**
  - All of a page's photos come from one call: subjects are comma separated and searched in parallel. Measured: 6 photos in 5.5 s; the same query from the cache in 0.1 s.
  - Turkish queries are translated to English automatically.
  - Results are ranked by how well their title and tags match, so off-topic photos are dropped.
  - When a long phrase finds nothing, shorter versions of it are tried automatically.
  - Each subject has a 30 s time limit.
  - Before, every photo took its own model turn and long phrases failed with "No usable photo"; a deepseek task took 815 s.
- **Repetition-loop guard:** when the model starts writing the same sentence 4 or more times, the stream is ended, the repeats are removed and a note appears in the chat. Before, the same paragraph was written dozens of times for minutes.
- **No leaks:**
  - The screenshot step and the problem list show a file name or a relative path, not the user's full `file://` folder path.
  - A missing local file is reported with what to do: "missing file: images/x.jpg – download it or remove the reference".
- **The changes card adds up every operation (like Claude Code):**
  - Every `write_file` and `edit_file` carries its own +/− counts. The card, its groups and its header add them up; for example, a write of +597 and two edits (+2 −2, +2 −2) show +601 −4.
  - The image group shows the total size instead of +0 −0.
  - During a task the same grouped card is shown, marked "Live", and updates with every operation; when the task ends it becomes the final review card.
- **"Open all diffs" in place (no modal):**
  - It opens inside the card.
  - Files are grouped (Code / Documents / Images...), and each file is an accordion.
  - You can search file names and code.
  - Switch between "Total change" and "By operation".
- **Stalls in the middle of a file:** when the provider sends nothing for 120 s while a file is streaming, the written part is saved and the model continues from there. Before, the general 300 s timeout was waited out (evren/deepseek).
- **Parallel work in the right order:** a screenshot or read of a file written in the same reply waits for that write. Photo search and media inspection run in parallel with reads.
- **A description also when the vision model is the chat model:** before, with deepseek selected as both the chat and the vision model, the page was never described.
- **Every model sees and hears (`inspect_media`):** even models that cannot see images or hear audio can fully inspect an image, video or audio file. Everything runs on local libraries; the vision-model description is optional.
  - **Image:**
    - size and EXIF (camera, date, whether location data is present),
    - dominant colours, brightness and contrast,
    - sharpness and number of faces (OpenCV),
    - the text in it (OCR: Windows OCR / Tesseract / RapidOCR).
  - **Video:**
    - duration, resolution, fps and codecs (ffprobe),
    - key frames at scene changes (ffmpeg) and a numbered frame sheet, also shown to the user,
    - text on the frames (OCR),
    - a vision-model description of the frame sheet,
    - the speech as text.
  - **Pictures attached to the chat:** when no vision model is set, or it fails, the app inspects them itself and adds the facts to the request.
- **Speech to text (`speech_to_text`):** for audio and video, offline with faster-whisper (CPU, int8). Returns a timestamped transcript and writes an `.srt` subtitle file and a `.txt` file. The language is detected automatically; the model size can be tiny, base, small or medium.
- **Text to speech (`text_to_speech`):** creates an `.mp3` with free Microsoft neural voices. Language, gender, voice and speed can be chosen, and the text can be any length. The voice-over can be merged into a video with ffmpeg.
- **A lean design for local models (fast, light on RAM):**
  - **Text protocol by default:** Ollama sent a native tool call only once the whole file was generated, which meant 535 s of silence. Now the file streams live: the character count is visible and a dropped connection resumes where it stopped. Choosing "native" in the model profile turns the old behaviour back on.
  - **Smaller window:** the default context window is 16K instead of 32K. It grows only when needed, and only as far as RAM allows.
  - **Early summaries:** in a local task, trimming and summaries start at 65%. A summary is tried before the window is grown, because a new window size reloads the model and enlarges its KV memory.
  - **Short history:** the last 12 messages are sent instead of 30. Older context lives in the chat summary and the state file, and an interrupted task resumes from its checkpoint.
- **Instant switch on a busy provider (circuit breaker):**
  - On a second 503, rate limit or stall, the task no longer waits 15–30 s on the same model. It continues on, in order:
    1. the fallback model from Settings > Models,
    2. the most available pool model,
    3. the provider's own router (`evren:auto`).
  - A task is never moved to a local model (RAM is protected).
  - The busy model rests for 90 s, and tasks started meanwhile begin on the alternative.
  - The first busy answer gets one short (5 s) retry.
- **Voice studio:** every voice made with `text_to_speech` appears in the chat as a card with a player. "Change voice" lists every voice of that language, labelled female/male:
  - ▶ reads the first sentence in that voice at once (live preview);
  - "Use this voice" makes the audio again with the chosen voice, and the player reloads.
- **Audio and video cards:** generated mp3/wav and mp4/webm files are listed as cards like documents, with a real player and download and open buttons.
- **Professional transcripts:** `speech_to_text` returns a table with time ranges (Time | Text), plus the speech duration, the language and the file names. `inspect_media` uses the same whisper model, so only one copy is kept in RAM.
- **Free local vision model:** when no vision model is set, or it does not answer, a small local Ollama vision model is used as long as it fits in RAM (e.g. `ollama pull moondream`, 1.7 GB). OCR, colour names (e.g. "#8b4513 brown"), faces and sharpness always work.
- **Stronger protection for local models:**
  - On Windows the guard watches the commit limit (RAM + page file) as well as free RAM. A machine with 32 GB of RAM and a 5 GB page file shut down at this limit while "free RAM" still looked fine.
  - The guard checks every 2 s: below 12% it unloads idle models, below 6% the running one too. The whisper model is released as well.
  - Ollama runs on one core fewer than the physical count (e.g. 5 of 6), so the machine does not overheat or freeze.
  - An idle model leaves memory after 10 minutes.
  - A stopped task resumes from its checkpoint with "continue"; nothing is forgotten.
- **Streaming bottlenecks removed:**
  - Long reasoning used to be re-joined on every chunk and sent as a 6 KB event; it now updates at most 4 times a second.
  - A file streamed with the text protocol used to be re-scanned from its start on every chunk; the search now continues from where it stopped. A 40 KB file fed one character at a time takes 274 ms, and the time grows linearly with file size.
- **Image generation (`generate_image`):**
  - Creates a new picture from a description: a realistic photo, a product shot, a 3D look or an illustration. It uses the free FLUX model through Pollinations; no key is needed and a picture arrives in a few seconds.
  - For "a picture like this one", the model first inspects the original with `inspect_media` and uses that description as the prompt.
  - For exact charts and diagrams, code (matplotlib/skia) is recommended instead.
  - The free tier puts a small pollinations.ai logo in a corner; that is the service's attribution requirement and is not removed. With a token from a free account at auth.pollinations.ai, entered in Settings > Web research > Image generation, pictures are officially made logo-free. The test button shows whether a picture came without the logo.
- **The model knows its abilities from the first message:**
  - Phrases like "read this in a female voice", "read it aloud" or "make a similar picture" open the right tool group and no longer fall into the read-only mode used for knowledge questions.
  - If the model calls a tool whose group is not open yet, the group opens automatically and the call runs. Before, the model said "I have no such tool" and gave up.
- **Attachments live in the working folder:** pictures and files attached to the chat are copied to `attachments/` and their paths are given to the model, so later messages can use them too. Before, the model said "I analysed the picture, but the file is not here".
- **Readable live reasoning:** instead of one short line like "Better:", the last finished sentences (about 160 characters) and the start of the sentence being written are shown, up to 3 lines.
- **Permission button on mobile:** on narrow screens only the icon shows, so the label no longer wraps onto two lines.
- **One-call writing, no part-by-part requests:**
  - The rest of a salvaged file is asked for in one call. The old "write it in parts" note turned every part into a separate model round trip, and a deepseek task took 17 minutes.
  - The `write_file` description now also says to write the whole file in one call; only files over 40K characters may be split into 2–3 parts.
  - Measured: a landing page in 145 s (4 turns). With deepseek busy, the task switched to the alternative and finished in 292 s, where it used to hit the 1200 s timeout.
- **A stream that stops mid-file:**
  - When no data arrives for 75 s while writing, the written part is saved. A model using native tools then switches, permanently, to the steadily streaming text protocol.
  - This is shown as "Stream stopped, continuing where it left off", not as "provider busy".
  - On a second stop in the same task, the task moves to the alternative model.
- **Correct counts:** appends and salvaged parts are counted as +N lines, so the live card no longer shows "+0 −0".
- **Photo names and missing-file hints:**
  - The first photo is saved without a suffix (`latte-art.jpg`, then `-2`, `-3`), which matches the name models guess.
  - For a missing file, the closest existing file is suggested: "did you mean images/latte-art-cup.jpg?".
- **Diff view:**
  - A file with several operations opens "By operation" by default: the + and − lines of its edits show at once, and the big first write starts folded.
  - Each opened file has an "Open in code editor" button, which opens it in Monaco instead of the browser.
  - The voice picker marks the voice really in use, and the choice is saved with the message.
- **Errors:** on an image file, `speech_to_text` now points to `inspect_media` instead of raising an IndexError. OpenCV is pinned below 5, because 5.x ships without its face models.
- **Crash-safe saving:** settings and secrets are written to a temporary file, flushed to disk and then swapped in. A blue screen had left VERSION as 8 zero bytes; settings and keys can no longer be corrupted that way.
- **Code scan:** dead code and an unused global were removed; the whole backend passes pyflakes and the frontend builds.

## New in v0.10.5 (2.4x faster local tasks, half-size prompts, context from real token counts, fast vision)

- **Context management from the provider's real numbers:** every turn reads the real prompt size the provider reports (Ollama `prompt_eval_count`, OpenAI-compatible `usage.prompt_tokens` with `include_usage`, Anthropic `input_tokens`, and now Gemini `usageMetadata` too). The ratio between that and the local estimate is learned per model and saved (`data/ctx_ratio.json`), and trimming, summaries and the start-of-task compression decide on these real sizes. Before, the ratio only moved the meter while decisions used the raw estimate.
- **Context overflow handled correctly:** Ollama's "request (9297 tokens) exceeds the available context size (8192 tokens)" was not recognised. It was read as "model does not support tools" and the task switched to the text protocol instead of compressing. It is now a context overflow; the real count in the message corrects the model's ratio.
- **Local window too small for the instructions:** when the fixed prompt (rules + tool definitions) alone does not fit the local window (e.g. 8K), the window is raised once to the smallest size that works (at least 16K). This is saved like a choice in the model picker and reported in the chat.
- **The vision model really looks at screenshots:** `web_screenshot` and `browser_screenshot` now send the picture to the vision model of Settings > Models (e.g. deepseek-v4.1-flash) when the chat model cannot see images. The model gets a real description instead of only the page text. Whether a model can see images now follows the provider's API data (Ollama capabilities, OpenRouter modalities), not only its name.
- **Settings audit (each setting checked for real use):**
  - The Ollama card's "Streaming" switch is honoured.
  - Anthropic and Gemini cards show "Always streamed" instead of a switch that did nothing.
  - The compression threshold range is now 40-95%.
  - The cloud-fallback text describes what it really does (any provider, only unreachable/overloaded errors).

- **Layered system prompt (progressive disclosure, cache-friendly):**
  - Every request carries a short **capability map** of all systems (tool groups, programs, skills by name), so the model knows everything the app can do.
  - Full definitions arrive only when needed: a group's tools with `need_tools`, a skill's instructions with `use_skill`, and the installing / video-audio / Markdown rules when the request is about them.
  - The parts that never change come first, and the folder, date and environment come last, so Ollama and cloud prompt caches reuse the start on every turn.
  - A bare URL or "take a screenshot" no longer loads the 14 browser tools; they come with words about acting on a page.
  - The same screenshot request went from **9.1K to 4.5K prompt tokens**. On a CPU-only local model the whole task went from **433 s to 180 s** (first answer 147 s → 57 s).
- **Fast, self-healing vision:**
  - Screenshots go to the **fastest known vision model first** (the configured one gets a head start); a slow, busy or empty one falls back to the next within seconds. One request at a time, never racing requests: one provider queues the requests of one key (a 4 s model waited 55 s behind a slow one when two were sent together).
  - Each model's speed is learned (`data/vision_speed.json`); models made for images (qwen-vl, llava, pixtral...) are tried early.
  - The description is short and focused. Measured: 60-90 s or a timeout before, **3.5-4 s** now.
- **No side jobs on the local model:** the chat title is written by a cloud model you set up (vision/fallback/pool), or taken from the request's first words. Before, a 20-40 s title call on the CPU delayed your next message and pushed the chat out of Ollama's prompt cache.
- **Stall detection that sees through keep-alives:** a provider that sends keep-alive pings while it writes a tool call (evren) never reset the silence clock before, so a stuck request waited 6+ minutes. Now only real data resets it, and the switch to the streaming text protocol after 75 s works there too.
- **No more silent file writing (the place where connections dropped):**
  - Some cloud providers send a tool call (a whole file) only when it is complete: minutes of silence, and everything is lost on a drop.
  - The first time a model does that with a big call, the app learns it at once and switches that model to the streaming text protocol for good: files then stream live and can be continued after a drop.
  - The 75 s guard also works when a short call (todo) came first in the same turn; before, it stayed off there.
- **Coordinated like Claude Code: plan, batch, no racing:**
  - Every model reply is one call, so the model is told to send the plan together with the first actions and to put everything independent into the same reply (several reads, searches, writes to different files); those run in parallel.
  - Model requests themselves never race: one request at a time per task.
  - Side jobs (chat titles) wait while a task streams on the same provider.
- **browser_screenshot with no page open** now says to open the page first, instead of photographing a blank page.

## New in v0.10.4 (pro settings, local GPU tuning, MCP from GitHub, new skills, automatic tools)

- **Model capabilities everywhere:** every model selector in Settings (active, vision, fallback, profiles, multi-model pool and agents) shows tools / vision / thinking icons, context size and model size, like the chat model picker. Choosing a fallback model or a profile model shows its full capability card (provider, context, native tools, vision, thinking).
- **Slider + number for every numeric setting:** temperature, output limit, request and parallel limits, quotas, timeouts, context window and more use one slider with an editable number box (type `32k` or `1.5m`), a reset-to-automatic button and a logarithmic scale for wide ranges.
- **Live sync of local and cloud models:** Ollama or LM Studio started or stopped after the app opened is picked up within 5 seconds without a reload; a successful Test clears the old error at once; settings changed in another window are applied live.
- **Ollama runtime settings (Settings > Providers > Ollama):** Vulkan GPU support (`OLLAMA_VULKAN`), Vulkan FP16 off for older cards like the RX 580 (`GGML_VK_DISABLE_F16`), flash attention, KV cache type Full / Half / Low (`f16` / `q8_0` / `q4_0`), parallel requests and max loaded models. Saved where Ollama reads them (Windows user environment, same as `setx`; "Auto" removes the variable like `reg delete`), a restart button applies them, loaded models show their GPU share, and the equivalent commands are listed. Everything starts on Auto.
- **LM Studio load options:** GPU offload (full / 75 / 50 / 25 % / off), flash attention, KV cache in GPU or RAM, evaluation batch and idle time; sent with every model load (REST `/api/v1/models/load`, or the `lms` CLI).
- **MCP from npm, PyPI or GitHub by the agent:** the new `mcp_add` tool connects an MCP server (npx package, uvx/pip package, a repo cloned and built from GitHub, or a remote URL), stores its tokens in the secret store and returns its tools; a broken package reports its error in about a second instead of hanging. Tested end to end with the official filesystem server (npm), the weather quickstart cloned and built from GitHub, and mcp-server-time (PyPI). Fixed: on Windows `npx` in a folder with spaces (`D:\Program Files\nodejs`) could not start MCP servers.
- **Packages into the working folder:** Composer (PHP), npm, pip, Go, Cargo and GitHub projects; system programs with winget / brew / apt (new `packages` skill). Composer is installed automatically when PHP is present (checksum-verified composer.phar), and a PHP without php.ini (the winget build) gets openssl, curl, mbstring, zip, intl, gd, pdo... switched on, so `composer require` works out of the box.
- **Automatic tool setup:** `install.bat` installs ffmpeg, Git, GitHub CLI and PHP with winget when missing; `install.sh` installs ffmpeg, git, gh, php and composer with brew / apt / dnf / pacman. The app itself falls back to `static-ffmpeg` (ffmpeg + ffprobe for Windows, macOS, Linux) and adds them to PATH; detected tools appear in the model's environment line.
- **Professional graphics and media libraries:** Python `skia-python` (Skia engine), `drawsvg`, `vtracer` (raster to vector), `qrcode`, `static-ffmpeg`, `paramiko` (SSH/SFTP); Node `sharp`, `@resvg/resvg-js`, `opentype.js` on NODE_PATH for the agent's scripts.
- **New skills (Claude Code-style abilities):** `site-test` (end-to-end website QA with a bug report), `remote-server` (SSH / SFTP / FTP: find, read, test, upload files with backups), `social-media` (X, Instagram, LinkedIn, TikTok via official APIs or the signed-in browser, publishing only with approval), `ads-manager` (Meta, Google Ads, Yandex Direct reports and campaigns, new campaigns paused, budgets only with approval), `graphics` (logos, icons, banners, SVG/PNG packs), `mcp-servers`, `packages`, `code-review` (bugs, OWASP security, tests and linters).

## New in v0.10.3 (no fake files, no loops, a professional video player)

- **Work, not code blocks:** if the model writes the command as a code block instead of doing the work (```bash ffmpeg ...```), that command is really run for it and the result goes back to the model. The "run the command" reminder is given at most twice: no endless loop.
- **No fake files (any type):** text cannot be written into a binary format (mp4, png, pdf, docx, xlsx, zip, exe...); the model is pointed to the program that really makes it. Every file a command writes is checked by type (empty? a real PDF/ZIP/image/video/JSON?); broken output does not count as success.
- **A failed step is not presented as done:** if the last command failed and the model says it is finished, it is first asked to fix it; if it cannot, a clear warning heads the answer.
- **ffmpeg:** the overwrite question is answered automatically (`-y`), so no deleting files or approvals; guidance for `mov_text` subtitles in MP4 and burning with `subtitles=`.
- **Full access means full:** in "Full access" mode deleting files and risky commands are not asked about (only system-breaking commands such as formatting a disk stay blocked in every mode). In "Auto" mode files the task itself made are deleted without asking.
- **Professional video player:** auto-hiding custom controls, draggable seek bar (buffered range, hover time), volume (remembered), speed menu, loop, sidecar subtitles (.vtt/.srt found automatically, SRT converted), picture-in-picture, full screen, save frame as PNG, resolution badge, keyboard shortcuts (space/k, ←/→, j/l, ↑/↓, m, f, c, 0-9, < >) and a clear message for broken/unsupported files.
- **Sign-up/sign-in on your own site in Full access:** on the site your request names (e.g. "sign me up on mysite.com with these details") the model types the password and presses the sign-up/sign-in buttons without asking. Card/bank details are still never typed on real sites.
- **Automatic CAPTCHA handoff:** when a CAPTCHA appears, a hidden browser opens a visible window and brings the page to the front; the moment you solve it this is detected and the task continues by itself (no need to say "done"). The model never solves CAPTCHAs itself.
- **Fix:** local files in folders with spaces (`file:///…%20…`) could not be opened by the browser tool.
- **Pop-ups are closed (every site):** modals in front of the page (newsletter, campaign, gender picker, app ads...) are detected and closed with their close button or Escape; cookie banners always get "Reject all"; windows with a password/card field are left alone. Can be turned off in Settings.
- **workspace/ removed, everything under chat/:** each chat without a project now has `chat/<chat id>/` (its files) with a hidden `.session/` inside (its record); projects created without a chosen folder go to `chat/projects/`. The old `workspace/` and `chat/<id>-session` contents are moved automatically on first start, nothing is deleted. Deleting a chat deletes its whole folder. A new chat's Files view now says the folder is made with the first message instead of an empty "workspace" with a spinner.
- **Messages sent while a task runs:** a message that arrives while the model writes its final answer no longer erases that answer; the answer is kept, the message is handled after it and both are shown in one message. A message that arrives as the task ends is not lost: it becomes the next task by itself. Such messages are marked in the chat ("Added while the task ran", queued / applied) and in the steps ("Your guidance was applied").
- **No stalls on silent providers:** cloud providers that send a tool call only when it is complete (e.g. evren deepseek) sent nothing for minutes while a file was written, then dropped after 300 s and the file was written again. Now after 75 s of silence the turn is redone with the streamed text protocol (the file streams live and survives a drop) and this is remembered for the model (`data/stream_tools.json`), so later tasks start with the fast protocol.
- **Elapsed time survives a reload:** after a page reload the running task's total time continues from the server's start time.
- **The model knows its environment:** every prompt has a short environment section: the OS (version/build/architecture), the working folder (the "workspace") and a one-line summary of what it can do; detailed shell/tool versions are added only when commands may run (the chat prompt is ~740 tokens in total).
- **Concurrency limit for cloud providers (busy/503 errors):** the app could send many requests to one provider at once (title, summary, vision model, team members, a second chat or a second install); providers like evren refused them with "model is busy" (HTTP 503). Now each cloud provider has a request queue: extra requests wait instead of failing, and after a busy or 429 answer that provider gets one request at a time for 5 minutes. Documented limits are set by default (Ollama Cloud 1, DeepSeek 8, Mistral 60/min and 2, SambaNova 20/min, OpenRouter `:free` 20/min, Hugging Face 2, Cerebras 2, evren 3); change them with "Parallel requests" on the provider card.
- **Small fixes:** the changes card shows a 0-byte file as "0 B" (was "1 KB"); the file preview shows a video thumbnail with a play button.

## New in v0.10.2 (files that survive a dropped connection, single-source version, fast and tidy documents)

- **Nothing written is lost:** if the connection drops while the model writes a file or document, what it wrote so far (whole lines) is saved and the model adds only the rest with `append` - it never starts over. The part being written is also saved to disk every few seconds, so after a power cut "continue" picks up at the same point. Providers that send a tool call only when it is complete are switched to the streaming text protocol after a drop.
- **No re-reading:** a file already read in the task and unchanged is not read again; inline base64 image data is never sent to the model (megabytes of useless tokens).
- **To-dos keep up:** when a PDF/Word/deck is produced, its "prepare the report/PDF" item and the steps left open before it are ticked automatically.
- **Parallel writes:** calls writing different files (e.g. the PDF and the Word file in one turn) run at the same time; results enter the context in order.
- **HTML pages:** every page gets `<meta charset="utf-8">` and the preview server declares UTF-8 (no broken Turkish letters); pages with scripts are opened in headless Chromium after writing and JavaScript errors are reported to the model.
- **Documents:** Word gets a filled cover block (title, lead, date), underlined section headings, a running header from page 2 and "page x / y"; PowerPoint gets a numbered section title band.
- **Settings:** the vision model now describes attached images when the main model cannot see them; the UI language is saved in the backend too; the cloud fallback also covers busy/server errors.
- **One place for the version:** the `VERSION` file at the root; `python set_version.py 0.12.0` also writes it into package.json and the README badges; the About page and `/api/health` read the file.
- **Message box:** inline code toggles (never nested, the selection stays), clearing everything leaves no formatting behind, choosing a code block/quote from the menu moves the caret to the line below.
- **Found in live tests:** a PDF taken with the screenshot tool is now A4 pages, not one endless page; Python code sent without `shell` runs as Python instead of PowerShell; when the model ticks a later item, the earlier one it left open is completed too (even if the file name differs).
- **Browser performance:** long tasks show the latest 60 steps (earlier ones on demand), step rows only re-render when they change, long thinking text is trimmed. Wildcard paths (`images/01…05-*.png`) no longer become fake file chips.

## New in v0.10.1 (work instead of promises, verified documents, steering, fast teams)

- **No more empty promises:** a reply that says "I'll start now / it is being created…" without calling a tool does not end the task; the model is made to act, and if it still does not, the chat says plainly that nothing was executed.
- **Verified documents:** an image that does not exist never enters a document and the model is told; when a chart was asked for and the document has none, the model must create and add it; decimal figures are checked against the sources read in the task. Data XML (e.g. central-bank rates) is read whole, with its field names.
- **HTML report components:** KPI cards, bar chart, callout, badge, two columns — no image file needed; they become crisp images in Word and PowerPoint. Every document's source is kept under `.doc-sources/`, so "add a chart" later edits the same document.
- **Steering while it works:** a message sent during a task does not stop it; it reaches the running task as guidance.
- **Resume on another model:** the tool results of an interrupted task are kept too; "continue" goes on, even on a different model, without searching again.
- **Live detail and time:** the "Preparing" step says what the model is doing (reading the prompt / writing the answer / writing a tool call, with tokens and model); the step header shows the running total (1 min 30 s).
- **Fast multi-model:** a long rate-limit wait switches to a free pool model at once; team members spread over providers, the provider's per-minute token allowance counts in the choice, models without function calling can be members, members know each other's parts from the start, no shared task stays open. The same task: 58 s instead of 346 s.
- **The model titles the chat** (a title you typed is never changed); no Markdown in titles, long titles scroll on hover.
- **Message box:** Heading 1-3, quote and code block really work; an empty line under a block, Enter on an empty line or the down arrow leaves it; the format menu opens upward and closes on an outside click.
- **Settings:** services and providers without a key show as off; the thinking button no longer makes the effort/thinking buttons vanish; stream-stall default 300 s.

## New in v0.10.0 (pro documents, uninterrupted tasks, parallel work, rich message box)

- **Professional document engine:** PDF and HTML are rendered by Chromium from a designed template (coloured cover band, accented sections, zebra tables, page numbers). Every language and script (Turkish, Arabic, Chinese, Cyrillic, Devanagari...) with real fonts, clickable links and **typeset LaTeX formulas**. Word: real styles, tables, numbered/bulleted lists, hyperlinks, formulas. PowerPoint: decorated title slide, section slides, native tables, text + visual in two columns. Excel: formatted sheets from JSON or Markdown tables, real numbers. Long content is written to a file in parts and converted with `source=`.
- **Model connections that don't drop the work:** stream-stall (180 s), first-token and local-model timeouts plus retry count in Settings. A stalled request is retried with the steps done so far kept; a call cut off while writing a file makes the model write it in parts (`write_file append=true`). Mid-stream provider errors and broken SSE lines no longer end the task.
- **Resumes even after a power cut:** the task's real progress (tool calls, results, to-dos, files) is written to disk every step. If the app stops, the task shows as interrupted; "Resume where it stopped" continues without redoing finished steps. Compression keeps the to-do state.
- **Parallel work:** independent searches, page and file reads of one step run at the same time (single model and team). Team members retry the same model on transient errors and stay inside their context window. Unlimited steps / unlimited debugging switches.
- **Live to-dos:** a written file or a successful command ticks its item automatically; the list's state is shown to the model every step.
- **Multilingual orchestrator:** intent detection in 14+ languages (`agents/intents.json`, language files can extend it with `ai_intents`); German, French, Spanish... replies are detected.
- **Rich message box:** selection toolbar (link, bold, italic, strikethrough, code, headings, lists, quote), Ctrl+B/I/E/K shortcuts, line-start Markdown shortcuts, line breaks kept. The `/` and `@` list is as wide as the box, searchable and loads more while scrolling.
- **Chat:** copy/delete on messages, "Add to chat" for selected text (quote with comment; clicking it blinks the source), paged loading of long chats, LaTeX rendered in chat too.
- **Sidebar menus:** move to project, create a separate copy, mark unread, share (Markdown), copy, open in new window; pin project, archive its chats, open in file explorer.
- **Files:** the changes card is grouped by type; files written during a task show live; video player and waveform audio player, images in the viewer.
- **Settings:** search engines and map services in provider-card design (on/off, individual test), per-provider requests-per-minute cap (NVIDIA free 40), account balance/credits (OpenRouter, DeepSeek, EVREN), per-model usage table, "Try again now" sends a real test request. Thinking switch (when the API supports it).
- Nemotron 3 family's 1M context, Gemini `retryDelay`, leak patterns (`<tools ="...">`, `[tool="..."]`) and a guard against rewriting the same file from scratch.

## New in v0.9.0 (replies straight into the chat, tools for weak models, zoomable image editor)

- **Conversation replies go straight into the chat:**
  - A reply to small talk or a plain question streams directly as the answer. Before, it showed in the work-note slot under the steps first and then jumped into the chat.
  - Tool work still runs in the steady slot under the steps.
  - Questions about the assistant itself ("when were you trained?", "which model are you?", "who made you?") count as small talk.
- **Weak models can use tools now:** models that cannot call tools natively often write a tool as its own tag, e.g. `<research query="PHP 2026 vulnerabilities"></research>`, `<web_search query="x"/>` or `<run shell="powershell">php -v</run>`. That text used to land in the chat and nothing ran. Every tool written this way now runs as a real call:
  - attributes become the arguments;
  - the inner text, or the main attribute, becomes the main argument;
  - a self-closing or unclosed tag with attributes counts too.

  Ordinary tags in prose (HTML, `<places>` in a sentence) are left alone. The same applies to agent-team members.
- **Image editor with pan and zoom** (big screenshots and photos):
  - a hand tool, or hold Space and drag, or drag with the middle button;
  - the mouse wheel zooms at the cursor (5%–800%);
  - −, a percentage button that fits the image, +, fit and 1:1 buttons;
  - keys + / − / 0 (fit) / 1 (100%).

  Marks stay attached to the image at any zoom and are saved at the image's own resolution.

## New in v0.8.9 (servers the agent starts are always closed)

- **The model closes what it opens:** the agent is told to stop every server or watcher it starts (php -S, npm run dev, python -m http.server...) with `stop` as soon as its check is done. The `start` result reminds it, with the process id. It leaves one running only when the user wants to use it, and says so.
- **A safety net when it does not:** servers an agent started and left running are stopped automatically some minutes after the task ends.
  - The time is set under Settings > Security > *Stop agent servers automatically*: 10 minutes by default, 0 = never.
  - The chat gets a note, and Context > Background tasks shows "stops in N min" next to the server.
  - A new task in the same chat pauses the countdown while it works.
- **A server started with `run` no longer blocks the task:** a server never "finishes", so `run` waited for the command timeout (5 minutes). Server commands (http.server, php -S, npm/yarn/pnpm dev or start, vite, next dev, uvicorn, flask run, runserver...) are now started in the background and return as soon as they are up. A test that took 240 s now takes 14 s.
- **Nothing keeps running after a stopped task:** a command that was still running when its task was stopped or failed is ended with it. Before, it kept running.
- **Leftovers of a hard close are cleaned at start:** processes of the previous run that are still alive are stopped, only when that process id still belongs to the same program.

## New in v0.8.8 (a calm live view, honest runs, finished to-do lists)

- **No more blinking chat while a task runs:**
  - Everything the model writes during a task (notes before tool calls, the reply as it streams, the reasoning being written) is shown in one fixed slot under the steps.
  - When a note moves into the step list, the slot keeps showing the same text. Before, the text appeared as the answer, vanished and reappeared elsewhere, which looked like a leak and flickered with fast models.
  - The "thinking" indicator shows only before the first step; it no longer toggles between steps.
  - The app's own action record ("[Tool actions in this turn ...]") is never shown if a model copies it.
  - The reply takes its full place when the task ends.
- **"Write and run it" is really run:** when the user asks to run or measure something (or names a file) and the model only prints code, it is asked once more to write the file, run it and answer with the real output. Before, only package-install and network snippets were caught.
- **No leftover servers:** dev servers the agent started (e.g. `php -S localhost:8000`) that kept running after the app was closed hard are stopped at the next start. Only when the process with that ID is still the same program; nothing else is touched.
- **Finished to-do lists:** when a task ends with a real final answer, the items the model forgot to tick are marked done. Before, a finished task could show 1/3. An answer that asks the user something leaves them open.

## New in v0.8.7 (live errors, agents that deliver, real installs, visible progress)

- **Errors show at once:** a rate limit, an overloaded provider or a server error the app waits out now appears in the chat right away, with the reason, the provider's message and a live countdown to the next attempt. Before, it was only visible after opening the step list.
- **Per-minute token caps (Groq free tier 413 "TPM: Limit 8000, Requested 11733"):** the app reads the cap from the error, switches to short tool definitions, trims the conversation under the cap and sends once more, instead of failing.
- **Agents and skills work as asked:**
  - An agent call (`@agent-maker ...`) now tells the model to deliver that agent's result in the same task. Weak models used to answer with a list of questions.
  - The agent-maker, skill-maker and prompt-wizard instructions infer defaults and never reply with only questions.
  - **Several agents in one message** (`@coder write it, @debugger check it`): the first is the role, the others' instructions and tools join in, in the order given. Before, only the first was used.
  - `tools:` written as a YAML list in an agent/skill file is understood. A generated agent used to lose its tool limits.
- **Real, verified installs:**
  - Commands see the current system PATH, so a program installed by a previous command (winget, an installer) is found at once.
  - The model is taught the real way to install a missing tool: find the exact id first (`winget search php --source winget` → `PHP.PHP.8.4`, not `PHP.PHP`), then install with `--source winget`. The msstore source asked for terms and a region and failed. Then verify with `--version`.
  - When the current package name or version is uncertain, the model first does one short web search.
  - When a command fails, the web tools open and the model is told to search that exact error once before guessing a fix.
  - `Start-Process URL` only opens the user's browser. The app now says so in the tool result, so the model can no longer claim it "downloaded and installed" something.
  - A one-line command sent with `shell=python` (e.g. `python --version`) runs in the system shell instead of failing as Python code.
- **Visible progress:**
  - While a task runs, the model's latest note stays in view above the current step, and the current thinking shows its last lines. You always see the stage.
  - Opening a command step shows the exact command that ran (shell, folder, full command) above its output.
- **Markdown in the editor:** asking for Markdown or an .md file writes it to a file, which opens in the editor (Monaco) at once.
- **Model picker with provider prefixes:** every model shows its provider (`ollama:`, `ollama-cloud:`, `openrouter:`, `nvidia:`...). The search matches the prefix, the provider name and several words ("cloud qwen", "openrouter: free").

## New in v0.8.6 (lean prompts, no compression loop, stable background browser)

- **Tools follow the conversation:**
  - The model no longer gets every tool with every message. A core set is always there (read, list, search, write, edit, delete, run, start, stop, to-do, skills).
  - Each other group is added only when the request or the recent conversation is about it: web, browser, places, docs, memory, project, team, MCP.
  - The model can open a group itself with the small `need_tools` tool ("web,docs"), so nothing is out of reach.
  - Small windows (≤32K, typical for local models) get short tool definitions.
  - The working rules for files and commands, and the web rules, are only in the prompt when those tools are offered.
  - Measured (real tokenizer, matches Ollama's own count within 5–9%):

    | Request | Before | Now |
    |---|---|---|
    | Simple code task | ~9.1K tokens of prompt + tools | ~3.7K |
    | Knowledge question | 5.2K | 2.6K |
    | Greeting / "tell me about yourself" | 1.6K | 0.6K |

  - Questions about the assistant itself count as small talk: no tools at all.
- **No more compression loop:**
  - When the fixed part (system prompt + tool definitions) alone filled the budget, the old compression freed nothing and ran again and again (80% → 69% → 80%...). Now only the conversation is compressed, with a fair share left for it.
  - A trim goes well below the limit, so the next tool result does not trigger it again at once.
  - A "context compressed" step is shown only when it really freed room (at least 8%).
  - Fixed a double count of the tool definitions after an in-task summary.
  - Tested with a 16K window over 40 heavy tool turns: the prompt never exceeded the window, and a real summary ran every few trims.
- **Ollama "No user query found in messages":** a prompt longer than the window made Ollama cut the oldest messages, the user's request with them, and the Qwen template refused the rest. Compression now runs before the window is reached, and this error (also llama.cpp's "truncating input") is treated as "context too long": trim, summarize, send again, instead of five server-error retries.
- **Background browser (Playwright), full profile, no more crash loop:**
  - Hidden windows use the full Chromium in its new headless mode without GPU compositing. The old headless shell crashed on heavy pages ("Target crashed" in a loop).
  - Background profile: desktop viewport and screen, the user's language and `Accept-Language`, the system time zone, and the browser's own user agent without the "Headless" marker. Bot checks are still never solved; they are reported and handed to the user.
  - A crashed tab is replaced by a fresh one. A site that crashes twice is not opened in the browser again in that session; the model is sent to `fetch_url` / `web_screenshot`.
  - `about:blank` works for resetting a tab.
  - The research reader browser uses the same mode and its real browser version.
  - A **visible** browser window is closed when the task that used it ends. The sign-ins stay in the profile; a hidden one closes after 5 minutes idle.
- **New browser choice: "Fast reader (hidden, no images)".** Opens pages in the background without images, video or fonts. It reads, clicks and fills forms faster, and keeps its trace free of the blocked-image noise.
- **Settings > Browser agent > Saved sessions** redesigned: the profile size in its own box, "Close window" and a red "Forget all sign-ins" (disabled when there is nothing to forget) side by side.

## New in v0.8.5 (leak-proof chat, exact context, speed, stronger research)

A full test round with real cloud models (NVIDIA NIM, Cloudflare Workers AI, Groq, Gemini, EVREN, OpenRouter, DeepSeek,
Ollama Cloud): single chats, 8 chats at once, multi-model agent teams, compression and web research. Every bug found
was fixed in the app.

- **No more leaks into the chat:**
  - Reasoning that models write as text is now always hidden: `<thinking>`, `<reasoning>`, a lone `</think>` (DeepSeek-R1/QwQ style: the text shown so far is taken back and moved into the thinking step), and the gpt-oss "harmony" channel tokens (`<|channel|>analysis…`).
  - New tool-call formats are understood instead of being lost: GLM (`<tool_call>name<arg_key>…`), harmony (`to=functions.x`), and `<tool>{json}</tool>`.
  - The word `<tool>` in ordinary text (HTML, docs) no longer swallows the rest of the answer.
  - A tool call written inside the reasoning (GLM on Cloudflare) is run instead of ending with an empty reply. An empty reply is never accepted as the answer: the model is asked once more.
  - One-shot calls (summaries, language fixes, `ask_model`) are cleaned the same way.
  - Policy, approval, process and model-error steps show readable lines instead of raw JSON.
- **No more key or file leaks:**
  - Saved API keys are masked (`[secret hidden]`) in every tool output, for the main agent and for team members, before anything reaches a model or the trace.
  - File tools refuse `data/secrets.json` and the chat database, even in full-permission mode.
  - Each chat without a project now has its own working folder (`workspace/chats/<chat id>`), so one chat never sees or overwrites another chat's files or the project folders. Deleting the chat deletes that folder too.
- **Exact context accounting (real tokenizer + the provider's real numbers):**
  - Every category of the context panel (system, tool definitions, skills, messages, tool traffic) is counted with the bundled tokenizer instead of "characters ÷ 3". Native tool definitions are no longer counted twice.
  - The provider's own prompt count replaces the estimate. A cached prompt (Ollama reports only new tokens) no longer shrinks the meter.
  - Cloudflare sends a usage count on every chunk; only the final total is used now (the meter used to drop to ~2 tokens, and per-model usage was wrong).
  - The context ring and the context card now always show the same number. While a task runs, the card shows the live count and the model running right now (it used to reset a red ring to the old, lower stored value). A slower answer never overwrites a newer live value.
  - The fixed part of the prompt is no longer scaled twice at the end of a task (the meter jumped up after the answer). After a compression, the meter keeps the system prompt and tools (it used to drop to a fraction and jump back on the next message).
  - The live meter counts only the new text while a model writes (it re-tokenized the whole answer twice a second).
- **Multi-model, in sync:**
  - Gemini tool calls keep their thought signature (the next request used to fail with HTTP 400).
  - Each team member's card shows its own context and total tokens, from the provider's real counts.
  - Every model's 5-hour/weekly usage and rate-limit headers are tracked under that model, so switching back to a model continues from its own numbers.
  - Team members get the same leak cleaning and tool-call recovery as the main agent.
- **Compression without hallucination:**
  - The summary now sees the app's exact action log (files written, commands, searches, team members and their models), not only the answers. It is told to keep only those facts and to mark unfinished work.
  - The summary is written in the conversation's language.
- **Faster:**
  - A task no longer waits 0.3–0.5 s for model details: they are loaded at start-up and refreshed in the background.
  - Folder scans and system-prompt building run in worker threads, so other chats keep streaming.
  - Measured: 8 chats at once on mixed providers, server health p95 = 13 ms; app preparation before the first token is about 50 ms.
- **Stronger web research** (no bot-check solving; blocked sites are reported, as before):
  - Sources are spread over different sites.
  - Stub pages (under 300 characters) are skipped and replaced by the next result.
  - Reading stops at a deadline with what arrived; results are sorted in search order.
  - Snippets are added when few pages could be read.
  - Short static pages are no longer re-rendered in a browser (1.6 s → 0.5 s).
  - HTTP errors are reported clearly.
  - A missing archived copy no longer crashes the page reader.
  - A typical research call went from 9 s to 5 s.

## New in v0.8.4 (browser agent: act on a site like a real user)

- **A real, visible browser window:** the model can now open a page, read what is on it, click, fill forms, press keys, wait and take a screenshot — the same way a person would.
  - **Lasting profile:** the window opens with its own profile (`data/browser-profile`). Sign in once by hand on a site; the cookies stay there, so later tasks find you already signed in. Settings > Web > Browser agent can make it visible/hidden, close it, or forget every sign-in with one click.
  - **Structure, not pixels:** the page is never guessed from a screenshot; it is read as an accessibility tree — every element's role, name, value and a short reference (`[e12]`). The model clicks/types by that reference, so a redesigned page does not break it, and it re-reads the page after every action to confirm what really happened.
  - **Tools:** `browser_navigate`, `browser_snapshot`/`browser_find`, `browser_click`/`browser_type`/`browser_key`/`browser_form`, `browser_scroll`/`browser_wait`, `browser_inspect` (console errors, failed requests, cookies), `browser_screenshot`, `browser_tabs`, `browser_batch` (several steps at once).
- **Safety rules are built in:**
  - The model never types a password or card number itself; on a real site it calls **browser_handoff** and hands the window to you, then continues once you say it is done.
  - Test credentials are typed only on localhost/127.0.0.1 or a test host you name in your request.
  - It asks before clicking an irreversible button (send, delete, buy, publish).
  - It never tries to solve a CAPTCHA or bot check; it stops and hands the window to you.
- **"Test this project" now tests like a real user:** it starts the project, opens it in the real browser window, fills forms, clicks through, checks the result, and looks at console errors and failed requests. The @tester agent follows this flow; a team's testing stage can use the same tools.
- **A smart tool gate for small models:** 14 new tool definitions could bloat every prompt, so the browser tools are only offered when the task's own words call for them (site, page, click, sign in, test...) or the task already used one - a weak local model with a small context window is never crowded out by tools it will not call.
- **Three root causes fixed:**
  - The model sometimes "solved" a task a tool already does (like finding the user's location) by writing an ad-hoc `pip install` + script instead of actually calling the tool, and left it unexecuted; such a reply is now caught and the task is redone with the real tool.
  - A context-compression step's "before/after" token counts could read differently from the context meter above it (and leaked as raw JSON); now shown as one readable sentence, with numbers consistent everywhere.
  - The context ring could read red from a stale ceiling after the running model changed mid-task (a quota switch) and only turn blue once the panel was opened; it now resyncs itself every few seconds while a task runs.
- **Tested:** 9 regression files (208 checks) plus 15 new end-to-end checks for the browser agent itself (real navigation, click/type by live reference, password masking, screenshot, status/close/forget endpoints).

## New in v0.8.3 (commands, documents, review, timing, location)

- **Commands at full speed, version-aware:**
  - At start the app detects the OS release and build (e.g. Windows 10 22H2 build 19045), every shell with its version (Windows PowerShell 5.1, PowerShell 7, cmd, Git Bash) and the tools on PATH (git, Node, npm, Python, Java…), and gives this to the model, so it writes commands that exist on this machine.
  - New `argv=[...]` runs a program directly without a shell (git starts in 0.05 s).
  - New shells: `powershell5`, `pwsh`, and `bash` (Git Bash on Windows, never WSL).
  - Multi-line scripts run as script files.
- **The PowerShell layer keeps native meaning:**
  - `rm -rf`, `mkdir -p a b`, `ls -la`, `del /s /q` and `touch` are handled only when written in that style.
  - `ls -Filter *.txt`, `Remove-Item -Recurse` and `dir | Where-Object` go to the real cmdlet unchanged; plain `rm folder` no longer deletes recursively and silently.
  - Failures return real exit codes.
- **Heredocs fixed for good:**
  - A bash heredoc sent to PowerShell runs in Git Bash. Without it, it becomes a file write or piped input.
  - Indented PowerShell here-string endings are repaired.
- **Background processes:**
  - `start` returns as soon as a server prints that it is ready (0.3 s instead of a fixed 6 s).
  - Dev servers no longer take the slots of normal commands; with 9 servers running, commands still start at once.
- **New skill `/host-commands`:**
  - It checks local help, then the vendor docs of the exact version (Microsoft Learn, git-scm, docs.python.org, nodejs.org) before using uncertain syntax.
  - It knows the classic version traps and verifies every result.
- **Where the time goes:**
  - Every task shows its total time, with a split: first reply, model (waiting for the first token), tools per type, team, side calls, waiting to retry, and the app itself.
  - `/api/perf` gives p50/p95/max over recent tasks, `/api/health` a summary.
  - MCP servers no longer hold the first reply for up to 25 s.
- **Change review card:**
  - Every file a task added, changed or deleted in its folder is listed under the answer: by the tools and also by commands, scripts, formatters and package managers.
  - Each row shows its source, +/− lines and a colored diff, and opens in the editor.
  - The snapshot is taken in the background while the model writes its first reply, so it costs no time.
- **Document research:**
  - `read_document` and `fetch_url` read PDF, Word, Excel, PowerPoint, OpenDocument (odt/ods/odp), CSV, text and images, with page, slide, sheet-row or paragraph labels for every quote.
  - Scanned pages are OCR'd with Windows' built-in OCR (offline, about 0.1 s per page, keeps Turkish characters). On Linux/macOS Tesseract or RapidOCR is used.
  - Long documents return the best passages for a question, with their page numbers.
  - Web research reads documents as sources too, in parallel, and reads a dated Wayback copy of a blocked document as a document.
- **Maps with your location:**
  - "Near me" searches use your real position: the browser's location service (Wi-Fi/GPS, asks permission once), or else an approximate one from the internet address, clearly marked.
  - The map page has pro detail cards: rating stars, distance from you, address, today's hours and phone.
  - Each card has Directions from your position, Call, Website and On map buttons.
  - Plus filters, sorting, a "you are here" marker with its accuracy circle, numbered pins and dark mode.
- **Tested:** 21 command-layer checks, 15 new end-to-end checks, and all earlier mock suites.

## New in v0.8.2 (teams, web search, maps, guide)

- **Staged agent teams (pipelines):** a team can now run in order. Parts of the same stage work at the same time; a later stage starts when the earlier ones finish and gets their reports, models and file names. Example: team 1 writes an HTML page, team 2 analyzes it, team 3 writes the analysis into Word, each on a different cloud model. If the model forgets to set stages but a part clearly builds on another one ("analyze team 1's HTML"), the parts still run in order. The task board shows a *Stage 1, 2, 3* label on every member. Members can also create documents (Word/Excel/PDF), research the web and search the map.
- **Honest about who did what:** the next turns know exactly which agent ran on which model (and that *Asked another model* is a consultation, not a team), so the model no longer says "we did not really work as a team" afterwards. When you ask for a team, group or several agents, the model uses the team tool instead of doing everything itself.
- **No invented facts:** a question about current facts or sources (prices, news, weather, "with sources") that the model answered from memory is sent back once to be looked up first, so prices and URLs are not made up.
- **Language slips fixed cheaply:** when a reply contains a word in another language (e.g. a Chinese word), only the reply is fixed by a short request. The model does not think a second time, the answer is not written twice and the context does not grow.
- **Much stronger web search:**
  - The search APIs you set up are used first: Google Programmable Search, Yandex Search API, Bing Web Search API, Brave, Tavily, SearXNG.
  - Without them, the free **ddgs** library searches Google, Yahoo, Bing, Yandex and Brave in parallel, together with Wikipedia and Wikidata.
  - As a last resort, a warm background browser (Playwright) runs the same search.
  - Results found by several engines rank higher, and off-topic results are dropped. An engine that answers with unrelated results or a check page is rested for a while. Searches are cached.
  - Pages are read with their structured data (prices, ratings, addresses, opening hours). A page that cannot be read comes from its Wayback Machine archived copy.
  - Settings > Web shows each engine's state when you test a search.
- **Maps and places:**
  - The new `places` tool finds venues around a district, address or coordinates, with distance, address, phone, website and opening hours.
  - It uses free OpenStreetMap, or Google Places / Yandex Places with a key (adds ratings, review counts and price level).
  - It draws an interactive map page you can open in the app.
- **New skills:**
  - `/place-research`: finds places and researches their reviews and prices.
  - `/place-compare`: compares two or more places.
  - `/map-market`: competitor density, gaps, SWOT and a marketing strategy for a location.
  - `/catalog`: product catalogs as Excel, Word/PDF or a searchable web page.
- **A real wiki for the Guide:**
  - Topics in a tree, with search and highlighted matches.
  - An "on this page" list and previous/next links.
  - Full pages on multi-model work, teams, pipelines, quotas, search APIs and maps, in TR/EN.
- **Tested:**
  - Mock suites: 51 scenarios, 53 API checks and the new round-5 checks.
  - Real cloud runs: NVIDIA NIM, Groq, Cloudflare Workers AI and EVREN, with the staged team, places and research.

## New in v0.8.1 (reliability and testing)

- **Real token counting:** a bundled tokenizer (offline) plus the provider's own count; tool definitions are counted too. The context meter moves live while the model thinks or writes a long file, and it no longer jumps when the real count arrives.
- **Context compression you can trust:** chats with a few very long messages are compressed too. In-task summaries carry an exact list of the steps already done, so the model does not repeat or invent progress. Summaries are spaced out instead of running every turn.
- **Errors handled like a pro:**
  - A rate limit waits as long as the provider asks (`Retry-After`).
  - A "context too long" error trims and retries instead of failing.
  - A stalled cloud request is cut after 3 minutes and retried.
  - Quota errors switch to the next pool model and continue from the same step.
  - New error texts in TR/EN.
- **Windows commands that just work:**
  - `&&` / `||` chains on Windows PowerShell 5.1.
  - Unix/cmd habits are understood (`rm -rf`, `del a b`, `rmdir /s /q`, `mkdir -p`, `ls -la`, `touch`).
  - A lone `cd` is remembered for the next commands.
  - Real exit codes: before this, a failed build looked successful.
- **New providers:** NVIDIA NIM (build.nvidia.com) and Cloudflare Workers AI (just enter the Account ID and an API token; the models are listed with context size, tools and reasoning). Their error codes are mapped one by one, for example Cloudflare's daily free neurons (3036) wait until midnight UTC, and "paid plan required" (5035) moves on to another model.
- **Cleaner chat:** text the model writes between tool calls is shown as a small work note, not as a reply that disappears.
- **Agent teams:** parts sent as separate calls run as one team. A call that keeps failing the same way is stopped, so there are no endless loops.
- **Leaks fixed:**
  - Finished process records are now limited.
  - The live chat no longer freezes in covered windows (the event queue could grow without limit).
- **Tested** with mock suites and real models (EVREN, OpenRouter, NVIDIA NIM, Cloudflare Workers AI, Groq; error paths live with Gemini 503 and 402 credit errors): leaks, bottlenecks, parallel chats, multi-model teams, model-to-model messages, compression, prompt injection, cancel and security cases.

## New in v0.8

- **Web page screenshots** taken by the model when useful, shown inline and opened in the viewer.
- **Image editor** on attachments (arrow, text, shapes, eraser) and a **chat-wide drop zone** for files and folders.
- **Natural voices** (edge-tts) with female/male labels, chosen per language; emoji and symbols are not read.
- **13 pro skills and agents** (researcher, comparer, writer, prompt wizard, skill and agent makers, web research/summary/report, web-to-document, article, prompt, docs) with **token-thrifty tool sets** and a validated `save_catalog` tool.
- **Jump-to-latest** button while a task runs; composer that fits 360 px phones; layout audit with zero findings.
- **Only Ollama enabled by default**; a provider turns on when you save its key. The app works on any port (`run.bat 8400`).

## v0.7

- **Diff before approval** on the approval card; present-tense step labels while a change waits.
- **Model profiles** and a realistic **effort setting** based on each model's API data (instruction fallback for local models).
- **MCP client** (stdio + Streamable HTTP) with a settings page, read-only/approval rules and tokens in the secret store.
- **Tree-sitter syntax trees:** exact symbols, code map and `impact` analysis.
- **Parallel agent teams** on the cloud pool with a live **task board**.
- **Voice control:** spoken replies and voice commands (send, stop, approve, deny, new chat).
- **Team messaging and a shared task list** for agent teams; **Anthropic extended thinking with tools**.
- **Active language everywhere:** thinking, plans, notes, team reports and the app's own notes follow the active language (texts come from the language files, so new languages get them too).
- Fixes: Python script calls sent to the python shell run as scripts (no debug loops); claimed-but-not-done edits are caught and done for real; file links without their folder open the right file; the team step shows member names (no raw JSON); short notes before a tool call no longer appear and vanish; errors are kept with the message; an unreachable provider fails in seconds instead of minutes.
- Multi-model pool with automatic switching, per-agent models, `ask_model`, 5-hour/weekly quotas; partial file edits and code search; project memory (`AIIQ.md`); image viewer and in-app browser; retries for busy providers.
- Layout that adapts to narrow windows; faster model lists (400 models: 92 → 0.5 ms), cached symbol maps and an impact analysis ~10× faster on big projects.

v0.6: uninterrupted orchestration, live to-do list, goal mode, automatic skill detection, document cards and preview, drawing pad.
