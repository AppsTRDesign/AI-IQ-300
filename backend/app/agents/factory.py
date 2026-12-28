"""The two factories of the composer's (+) menu: one request -> a runnable, tested, packaged product, in eight fixed
stages (opts.factory_mode: "web" or "app"; an old saved task's true = web).

- Web Factory: a website or web application (server, database, pages, security, ZIP package).
- App Factory: an Android / iPhone application (screens, device data, APK / AAB, a run on the emulator).

The task starts with the eight stages as its to-do list (in the active language) and an instruction that says what
each stage delivers; the model works through them in order. The chat shows the list as the factory board
(FactoryBoard.jsx) with quick links to what was built (info())."""
from __future__ import annotations

import contextlib
import os
import re
import time
import zipfile
from pathlib import Path

STAGES = {
    "web": ["architect", "backend", "frontend", "database", "server", "qa", "security", "release"],
    "app": ["m_plan", "m_design", "m_features", "m_data", "m_build", "m_device", "m_review", "m_package"],
}

# Shown in the to-do list in the active language (languages/*.json ai_factory_* keys); English fallback here.
# A stage is a piece of the work, not a person: they were called "... agent" while one model did all eight (2026-12-24).
# Who does a stage stands beside it when a team works (item["who"]).
FALLBACK = {
    "architect": "Architecture: project and database design",
    "backend": "Backend: server code and API",
    "frontend": "Frontend: interface and mobile layout",
    "database": "Database: SQL and migrations",
    "server": "Server: run it (WSL2 for PHP / MySQL)",
    "qa": "Tests: functions and browser",
    "security": "Security: review and fixes",
    "release": "Release: ZIP, SQL, README and setup",
    "m_plan": "Plan: platforms, screens and data",
    "m_design": "Design: theme, navigation, icon and screens",
    "m_features": "Features: what the app does, screen by screen",
    "m_data": "Data: storage on the device, API and offline use",
    "m_build": "Build: code check and Android APK",
    "m_device": "Device test: run on the emulator, flows and screenshots",
    "m_review": "Review: permissions, privacy and accessibility",
    "m_package": "Release: APK / AAB, iPhone project, README",
}


def kind_of(opts: dict | None) -> str:
    """"web", "app" or "" (no factory). A task saved before there were two factories has true: the web one."""
    v = (opts or {}).get("factory_mode")
    return "app" if v == "app" else "web" if v else ""


HEAD = """
[{name} mode: build this request as a complete, runnable, tested and shippable {what}. The to-do list already holds \
the 8 factory stages in order; do each stage's real work, then mark it with todo advance=true when its deliverable \
exists. No stage is passed over; the stages of written work go in one stretch, many files and several stages in one reply. The list is fixed: extra work goes inside the current stage.{team}
"""
ALONE = " You do all eight stages yourself."
# With a team (Multi-agent): the plan first, by one head, then what can be written at the same time, then one judge.
TEAM = {
    "web": """
This factory works as a team, you lead it:
- Stage 1 is yours and short: write docs/ARCHITECTURE.md (the pages, the tables with their columns, the look in a few lines) and nothing \
else, then make the team call in your next reply. No skill, no style sheet, no code and no other file from you before it: the team sits idle as long as you write.
- ONE team call for stages 2, 3 and 4: 3-5 parts that touch different files and run at the same time. The files the others include \
(config, database connection, layout, language loader, style sheet) belong to parts like all others; the file plan says what each gives, \
exact enough to be used unseen. Each part has "covers": the numbers of the stages it works on, e.g. [2, 4]. Each task names docs/ARCHITECTURE.md and its own files.
- Then you are the judge: stage 5 and 6 are yours. What is wrong you put right yourself. \
Stage 7 can go to one member in a second team call ("covers": [7]) while you test. Stage 8 is yours.""",
    "app": """
This factory works as a team, you lead it:
- Stage 1 is yours and short: write docs/PLAN.md (the screens, the data, the look in a few lines), make the project skeleton with the \
framework's own command, and nothing else; then make the team call in your next reply. No screen, theme or data class from you: the team sits idle as long as you write.
- ONE team call for stages 2, 3 and 4: 2-5 parts that touch different files and run at the same time. What the others use (theme, \
navigation, data classes) belongs to parts like all else; the file plan says what each gives, exact enough to be used unseen. Each part has "covers": the numbers of the stages it works on, e.g. [3, 4]. Each task names docs/PLAN.md and its own files. The members \
do not build and do not use the emulator, there is one of each: you do that.
- Then you are the judge: stage 5 and 6 are yours (build it, run it on the emulator, one flow per main task). What is wrong \
you put right. Stage 7 can go to one member in a second team call ("covers": [7]) while you test. Stage 8 is yours.""",
}
NOTE_WEB = """1 Architecture: pick the stack from the request (PHP + MySQL -> plain PHP 8 with PDO unless a framework is asked; \
otherwise what fits), the folder layout and the data model; write docs/ARCHITECTURE.md with the tables and pages.
2 Backend: the server code / API: input validation, prepared statements, sessions, auth if needed; every language \
the request names (a lang/ folder or an i18n layer, a switch, no hard-coded UI strings).
3 Frontend: every page working and responsive (mobile first, no horizontal scroll), real content, no placeholders.
4 Database: database/schema.sql and database/seed.sql (realistic demo rows); create the database and import both \
(PHP / MySQL: wsl_env action=db, then action=sql - the WSL MariaDB is set up for this; never download or start \
a database server in the project folder).
5 Server: run it for real (PHP: wsl_env action=site path=<project>; Node / Python: start) and keep the URL.
6 Tests: as soon as this stage begins the app opens every page itself, sends the forms, signs in and looks at all of it in \
three sizes; you get one list. Put all of it right in one reply, that is the last revision. Do not test page by page yourself.
7 Security: SQL injection, XSS, CSRF, password hashing, sessions, file uploads, error output and secrets in code: you wrote \
the code with these in mind, correct what is missing in one go; write docs/SECURITY.md (what is protected and how).
8 Release: README.md (what it is, requirements, install, run, demo login; in each language the request names), \
.env.example / config sample, the SQL files, and a package dist/<name>-<version>.zip without dist/, release/, \
vendor/, node_modules/, hidden folders (.git, .session: this chat's records), other .zip files and secrets. Make it with run shell=python and exactly this code (fill \
NAME): import os, zipfile; out = "dist/NAME.zip"; os.makedirs("dist", exist_ok=True); skip = {"dist", "release", \
"vendor", "node_modules", "venv", "__pycache__"}; z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED); \
[z.write(os.path.join(r, f)) for r, d, fs in os.walk(".") if not d.__setitem__(slice(None), [x for x in d if x not in \
skip and x[0] != "."]) for f in fs if not f.endswith(".zip") and f != ".env"]; z.close(). Never walk "." without skipping dist/: \
the archive would pack itself until the disk is full.
End with a short report: the URL, demo logins, the package path, what was tested.]"""
NOTE_APP = """1 Plan: the platforms the request names (none named: Android and iPhone) and the framework: both \
platforms -> Flutter when software_info / mobile_env status shows it installed (flutter create --platforms=android,ios: its desktop \
folders stop `pub get` on Windows), else React Native with Expo; Android \
only -> Kotlin (mobile_env action=scaffold). Never a web site instead of an app. Write docs/PLAN.md: screens, \
navigation, data model, permissions with the reason for each.
2 Design: a theme file (colours, spacing, radius, type), light and dark, the navigation, the app name and its own icon (an icon.svg you draw, then \
mobile_env action=generate_icons; never the framework's logo); \
every language the request names through the framework's own translation files, no hard-coded texts.
3 Features (the Gradle, Android plugin and Kotlin versions the project creator wrote fit this SDK: keep them; packages added by the tool itself, which picks versions that fit: flutter pub add intl sqflite, npx expo install, npm install; one \
typed from memory clashes): every screen of the plan working with real content: loading, empty and error states, form checks, back \
button and rotation.
4 Data: storage on the device (SQLite / Room / the framework's own), data that survives closing the app; a server \
only when the request needs one, with offline behaviour.
5 Build: the project's analyser and tests first (flutter analyze --no-fatal-infos + flutter test, npx tsc --noEmit, gradlew test), then \
the Android debug APK. mobile_env action=status gives every path and version set; load use_skill mobile-app-test for \
the exact steps.
6 Device test: as soon as this stage begins and the debug APK is there, the app itself starts the emulator, installs it, opens every screen (light, dark, tablet), reads the crash log and looks at the \
pictures; you get one list. Do not open or photograph screen by screen yourself. Put all of it right in one reply, build once. What the app does is tried in one go: one flow .yaml per main task and one that closes and reopens the \
app twice in the middle of its work, all written in one reply, then action=flow path=flows. Fix what fails, run on from that flow; what has passed is not run again. All passed: this stage is over. The SDK or an emulator is missing: mobile_env action=setup installs it, that is part of \
this stage. Only when setup itself fails: tick neither this stage nor the APK as done, say its error and what the user has to do. iPhone builds run \
only on a Mac (there: mobile_env platform=ios start, build, install, launch, screenshot, flow): on another computer the shared code is tested on Android and the ios/ folder is delivered ready to build.
7 Review: only the permissions that are used, no secrets in the code, no personal data in logs, text sizes and touch \
targets, screen reader labels; fix every finding; write docs/REVIEW.md (checked / fixed).
8 Release: a release APK or AAB under dist/ (unsigned or debug-signed is said plainly; never invent a keystore \
password), README.md (what it is, install, build for Android and for iPhone on a Mac) in each language the request names.
End with a short report: the APK path, what was tested on which device, what needs a Mac or a store account.]"""
# The tools each note names: their groups are opened with the factory (orchestrator), so every call it asks for exists.
NOTE_TOOLS = {"web": {"wsl_env", "browser_check", "start", "run"},
              "app": {"mobile_env", "software_info", "inspect_media", "start", "run"}}


def note(kind: str, team: bool = False) -> str:
    """The factory's instruction. team: the user chose to have it done by a team (Multi-agent), else one model does it all."""
    return HEAD.format(name="App Factory" if kind == "app" else "Web Factory",
                       what="mobile application for Android / iPhone" if kind == "app" else "web application",
                       team=TEAM[kind] if team else ALONE) \
        + (NOTE_APP if kind == "app" else NOTE_WEB)


# What each stage is to the evidence checks (tooling.item_kind): set here, never guessed from the stage's words, so
# the checks read the board the same way in every language (2026-12-08 audit: QA was not seen as a browser test and
# Release as a plain build when the labels were in a third language).
STAGE_META = {
    "architect": {"kind": "doc", "paths": ["docs/ARCHITECTURE.md"]},
    "backend": {"kind": "build"},
    "frontend": {"kind": "build"},
    "database": {"kind": "build", "paths": ["database/schema.sql", "database/seed.sql"]},
    "server": {"kind": "run"},
    "qa": {"kind": "test", "check": "browser"},
    "security": {"kind": "doc", "paths": ["docs/SECURITY.md"]},  # "fix" would be ticked by any passing test run
    "release": {"kind": "build", "paths": ["README.md"]},
    "m_plan": {"kind": "doc", "paths": ["docs/PLAN.md"]},
    "m_design": {"kind": "build"},
    "m_features": {"kind": "build"},
    "m_data": {"kind": "build"},
    "m_build": {"kind": "run"},
    "m_device": {"kind": "test", "check": "command"},
    "m_review": {"kind": "doc", "paths": ["docs/REVIEW.md"]},
    "m_package": {"kind": "build", "paths": ["README.md"]},
}


def todos(lang_label, kind: str = "web") -> list[dict]:
    """The eight stages as the task's to-do list; lang_label(key, fallback) gives the active language's text."""
    return [{"content": lang_label(f"ai_factory_{k}", FALLBACK[k]), "status": "in_progress" if i == 0 else "pending",
             "stage": k, **{m: (list(v) if isinstance(v, list) else v) for m, v in STAGE_META[k].items()}}
            for i, k in enumerate(STAGES[kind])]


def number(item: dict) -> int:
    """A stage's number in its factory (1-8), wherever it stands in the list now."""
    return next((s.index(item.get("stage")) + 1 for s in STAGES.values() if item.get("stage") in s), 0)


def in_order(old: list[dict], new: list[dict], written: set) -> str:
    """The stages the model passed over ("done": [5], "start": 6 with 3 and 4 open, 2026-12-24: the board showed two holes
    and nobody noticed). A stage of written work is closed with the one after it, that is built from its files; one that has to
    leave a file, or to run or test something, stays open and is next. Changes `new`; returns what the model is told."""
    moved = [i for i, (a, b) in enumerate(zip(old, new)) if b["status"] != a["status"] and b["status"] in ("completed", "in_progress")]
    if not moved:
        return ""
    closed, left = [], []
    for i, t in enumerate(new[:max(moved)]):
        if t["status"] == "completed" or i in moved and t["status"] == "in_progress":
            continue
        paths = t.get("paths") or []
        if paths and all(any(w == p or w.endswith("/" + p) for w in written) for p in paths) or not paths and t.get("kind") == "build" and written:
            t["status"] = "completed"
            closed.append(t)
        else:
            left.append(t)
    if left:
        for t in new:
            if t["status"] == "in_progress":
                t["status"] = "pending"
        left[0]["status"] = "in_progress"
    say = ""
    if closed:
        say += (f" Stage {', '.join(str(number(t)) for t in closed)} was passed over and is closed with it, because its files are part of what "
                "you built: read what the instruction asks of it once more, and add now what is missing.")
    if left:
        say += (f" Still open before it: {'; '.join(str(number(t)) + ' ' + t['content'] for t in left)}. That is the stage in progress now: "
                "do its work, then tick it.")
    return say


def package_made(root: Path, since: float) -> str:
    """The installable file a build of this task left (path in the folder), or ''."""
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ("node_modules", ".git", ".gradle", "intermediates", "Pods", ".dart_tool", ".cxx")]
        for n in [*names, *(x for x in dirs if x.endswith(".app"))]:
            p = Path(d) / n
            try:
                if n.lower().endswith((".apk", ".aab", ".ipa", ".app")) and p.stat().st_mtime >= since - 5:
                    return p.relative_to(root).as_posix()
            except OSError:
                continue
    return ""


ON_DEVICE = {"install", "launch", "flow", "screenshot", "calculator_check"}

# Which stage a written file belongs to, read from its place in the project (the first that fits; other code: the last one)
CODE = {".dart", ".kt", ".java", ".swift", ".tsx", ".ts", ".jsx", ".js", ".mjs", ".php", ".py", ".rb", ".go", ".cs", ".vue", ".svelte",
        ".html", ".htm", ".css", ".scss", ".sql", ".xml", ".arb", ".twig", ".prisma"}
_TESTS = re.compile(r"(^|/)(tests?|__tests__|androidTest|flows|e2e|spec)/|[._-](test|spec)\.\w+$", re.I)
WORK = {
    "app": (("m_data", re.compile(r"(^|/)(data|db|database|dao|storage|repositor\w*|models?|entit\w*|api)/|(database|storage|store|repository|dao|prefs|entity)\w*\.\w+$|\.sql$", re.I)),
            ("m_design", re.compile(r"(^|/)(l10n|i18n|locales?|theme|styles?|res/(values|drawable|mipmap|font))[\w-]*/|(theme|colou?rs?|styles?|typography|dimens|strings|navigation|router|routes)\w*\.\w+$|\.arb$", re.I)),
            ("m_features", None)),
    "web": (("database", re.compile(r"\.(sql|prisma)$|(^|/)(migrations?|seeds?)/|(^|/)(schema|seed|migrate)\w*\.\w+$", re.I)),
            ("frontend", re.compile(r"\.(css|scss|html?|jsx|tsx|vue|svelte|twig|xml)$|(^|/)(views?|templates?|assets|js|components)/", re.I)),
            ("backend", None)),
}


def follow(run, name: str, args: dict, res, package: str = "", check: bool = False) -> None:
    """The board follows the work itself. A model ticks the first stage and then forgets the list until the end: an app that was
    written, tested, built and running on the emulator stood at "1/8, Design" (2026-12-25). What is seen: which part of the project a
    written file belongs to, a check that passed, an app file or an archive that was made, a server that answers, the app on the device.
    Only forward: what is ticked stays ticked, and nothing is ticked that left no trace."""
    kind = getattr(run, "factory", "")
    if kind not in STAGES or not run.todos:
        return
    at = {t.get("stage"): t for t in run.todos if t.get("stage")}
    if set(STAGES[kind]) - set(at) or any(t.get("who") for t in run.todos):  # with a team the parts move the board (team._tick_stages)
        return
    seen: dict = run.__dict__.setdefault("stage_seen", {})
    seen.update({k: True for k, t in at.items() if t["status"] == "completed"})  # also from an earlier task of the chat: six flows passed and the device stage stayed open
    before = [t["status"] for t in run.todos]
    writing = [k for k, _ in WORK[kind]]

    def done(*keys: str) -> None:
        for k in keys:
            if at[k]["status"] != "completed":
                at[k]["status"] = "completed"
                run.auto_ticked += 1

    def now(key: str) -> None:
        if at[key]["status"] == "completed":
            return
        if key not in writing:  # the code passed its check: what was written stands
            done(*(k for k in writing if seen.get(k)))
        for t in run.todos:
            if t["status"] == "in_progress" and t is not at[key]:
                # the stage that takes every other source file is over only when the code is: a data helper after the first of them
                # ticked "Features" with no screen written (2026-12-26)
                if t["stage"] in writing[:-1] and seen.get(t["stage"]) and key != t["stage"]:
                    done(t["stage"])  # its files are written and the work has moved on
                else:
                    t["status"] = "pending"
        at[key]["status"] = "in_progress"

    first, build, trial, review, last = (("m_plan", "m_build", "m_device", "m_review", "m_package") if kind == "app" else
                                         ("architect", "server", "qa", "security", "release"))
    data, ok = getattr(res, "data", None) or {}, bool(getattr(res, "ok", False))
    path = str(data.get("path") or (args or {}).get("path") or "").replace("\\", "/")
    if ok and kind == "app" and name == "run":  # the same work done by hand, or by a coding agent
        typed = str((args or {}).get("command") or data.get("command") or "")
        act = ("flow" if re.search(r"\bmaestro(\.bat)?[\"']?\s+(?:\S+\s+)*?test\b", typed) else
               "launch" if re.search(r"\badb(\.exe)?\b.*\b(install|am start|monkey)\b", typed, re.I) else "")
        if act and not package:
            name, args = "mobile_env", {"action": act}
    if ok and kind == "app" and name == "mobile_env" and (args or {}).get("action") in ON_DEVICE:
        seen["on_device"] = True  # also when this task's build was not noticed: a passed device test was sent back twice (2026-12-26)
    if check:  # the project's own tests or analyser passed: the code is written, the build is next
        if any(seen.get(k) for k in writing) and at[first]["status"] == "completed" and kind == "app" and not seen.get(build):
            now(build)
    elif ok and name in ("write_file", "edit_file") and path and data.get("changed") is not False:
        if any(path == p or path.endswith("/" + p) for p in at[first].get("paths") or []):
            done(first)
        elif Path(path).suffix.lower() in CODE and not _TESTS.search(path) and at[first]["status"] == "completed":
            key = next(k for k, rx in WORK[kind] if rx is None or rx.search(path))
            seen[key] = True
            if not any(seen.get(k) for k in (build, trial)):  # later changes are repairs, not the stage again
                now(key)
    elif ok and package and not seen.get(build) and kind == "app":
        seen[build] = True
        done(first, *writing, build)
        now(trial)
    elif ok and kind == "web" and name == "start" and data.get("listening") and data.get("http_status") and 0 < data["http_status"] < 500:
        if all(seen.get(k) for k in ("backend", "frontend")) or at[build]["status"] == "in_progress":
            seen[build] = True
            done(first, *(k for k in writing if seen.get(k)), build)
    elif ok and kind == "app" and name == "mobile_env" and (args or {}).get("action") in ON_DEVICE and seen.get(build):
        seen["on_device"] = True
        if args["action"] == "flow":  # a passed flow is the device test
            seen[trial] = True
            done(trial)
        else:
            now(trial)
    if any(w.endswith((at[review].get("paths") or ["\0"])[0]) for w in getattr(run, "written_names", ())):
        if seen.get("on_device") or kind == "web" and (run.__dict__.get("stage_tested") or run.__dict__.get("browser_ok", 0) >= 2):
            done(trial)  # the review comes after the trial, and the trial left its trace
        if at[trial]["status"] == "completed":
            done(review)
    if before == [t["status"] for t in run.todos]:
        return
    if not any(t["status"] == "in_progress" for t in run.todos) and (nxt := next((t for t in run.todos if t["status"] == "pending"), None)):
        nxt["status"] = "in_progress"
    from .runstate import _emit
    run.todos = [dict(t) for t in run.todos]
    _emit(run, "todos", todos=run.todos, factory=run.factory)


def unproven(run, ctx, old: list[dict], new: list[dict]) -> str:
    """App Factory: the build stage is done when there is an app file, the device test when the app was on a device. All eight
    were ticked for an app that was never built, "because there is no SDK here" (2026-12-25). Changes `new`; said at most twice for
    each stage, so what really cannot be done here never holds the task."""
    told, say = run.__dict__.setdefault("stage_told", {}), []
    for i, (a, b) in enumerate(zip(old, new)):
        stage = b.get("stage") or a.get("stage")
        if b["status"] != "completed" or a["status"] == "completed" or stage not in ("m_build", "m_device") or told.get(stage, 0) >= 2:
            continue
        if stage == "m_build":
            ok = bool(package_made(Path(ctx.root), ctx.started))
            why = "no .apk / .aab of this task is in the folder"
        else:
            # (a step keeps its action in its title or not at all: what follow() saw counts too)
            ok = run.__dict__.get("stage_seen", {}).get("on_device") or any(
                (s.get("data") or {}).get("tool") == "mobile_env" and s.get("status") == "done"
                and ((s["data"].get("args") or {}).get("action") in ON_DEVICE or s.get("title") in ON_DEVICE) for s in run.steps)
            why = "the app was never installed or opened on a device or emulator in this task"
        if ok:
            continue
        told[stage] = told.get(stage, 0) + 1
        b["status"] = "in_progress"
        say.append(f" Stage {i + 1} ({b['content']}) stays open: {why}.")
    if not say:
        return ""
    first = next(i for i, t in enumerate(new) if t["status"] == "in_progress")
    for i, t in enumerate(new):  # one stage at a time
        if i != first and t["status"] == "in_progress":
            t["status"] = "pending"
    return "".join(say) + (" mobile_env action=status says what is there, action=setup installs what is missing, then build, start, install, launch, "
                           "flow. Does it fail for good: say its error plainly in the answer instead of calling the stage done.")


def _site_for(root: Path) -> str:
    """The WSL site serving this folder (wsl_env action=site), if any."""
    try:
        from ..tools import wsl
        st = wsl.load()
    except Exception:  # noqa: BLE001 - WSL not set up
        return ""
    best = ""
    for site in (st.get("sites") or {}).values():
        src = str(site.get("windows_path") or "")
        try:
            ok = src and (Path(src).resolve() == root.resolve() or root.resolve() in Path(src).resolve().parents)
        except OSError:
            ok = False
        if ok and site.get("port"):
            best = site.get("url") or f"http://localhost:{site['port']}/"
    return best


# The ledger keeps copied text inside ⟦ ⟧: the URL ended at the closing bracket's edge, so "http://127.0.0.1:4180⟧"
# became the live preview (a blank pane, "about:blank#blocked" in a new window; 2026-12-16).
URL_RX = re.compile(r"https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/[^\s\"'<>()\[\]⟦⟧`]*)?")
SQLITE_EXT = (".sqlite", ".sqlite3", ".db")
SKIP_DIRS = {"node_modules", "vendor", ".git", "dist", "__pycache__", ".aiiq", ".session", ".venv", "venv"}


def _mysql_name(root: Path) -> str:
    """The MySQL / MariaDB database the project's config names (DB_NAME=, DB_DATABASE=, dbname=), if any."""
    for name in (".env", ".env.example", "config.php", "config/config.php", "config/database.php", "includes/config.php",
                 "app/config.php", "db.php", "includes/db.php"):
        p = root / name
        try:
            text = p.read_text(encoding="utf-8", errors="replace")[:20000] if p.is_file() else ""
        except OSError:
            continue
        if not re.search(r"mysql|mariadb|DB_HOST|PDO", text, re.I):
            continue
        if m := re.search(r"(?:DB_NAME|DB_DATABASE|MYSQL_DATABASE)['\"]?\s*[=,:]\s*['\"]?([A-Za-z0-9_]+)|dbname=([A-Za-z0-9_]+)", text):
            return m.group(1) or m.group(2)
    return ""


def _sqlite_file(root: Path) -> str:
    """The project's SQLite file (newest), skipping dependency and output folders."""
    best = None
    seen = 0
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for n in names:
            seen += 1
            if n.lower().endswith(SQLITE_EXT):
                p = Path(d) / n
                try:
                    with p.open("rb") as f:
                        if f.read(16) != b"SQLite format 3\x00":
                            continue
                    if best is None or p.stat().st_mtime > best.stat().st_mtime:
                        best = p
                except OSError:
                    continue
        if seen > 5000:
            break
    return str(best) if best else ""


def _answered_url(session_id: str) -> str:
    import socket
    from urllib.parse import urlsplit
    try:
        from .. import db as _db
        rows = _db.query("SELECT content FROM messages WHERE session_id=? AND role='assistant' ORDER BY id DESC LIMIT 3",
                         (session_id,))
    except Exception:  # noqa: BLE001
        return ""
    for r in rows:
        for url in URL_RX.findall(r["content"] or ""):
            url = url.rstrip(".,;:")
            u = urlsplit(url)
            try:
                with socket.create_connection((u.hostname or "localhost", u.port or 80), timeout=0.4):
                    return url
            except OSError:
                continue
    return ""


APK_DIRS = ("dist", "release", "build/app/outputs", "app/build/outputs", "android/app/build/outputs")


def signed(apk: Path) -> bool:
    """A phone or emulator installs a signed .apk only; Gradle's release build without a key is not one. Signed (scheme
    v2 and later) means the signature block stands right before the zip's file list."""
    try:
        with zipfile.ZipFile(apk) as z:
            if any(n.startswith("META-INF/") and n.endswith((".RSA", ".DSA", ".EC")) for n in z.namelist()):
                return True
            at = z.start_dir
        with apk.open("rb") as f:
            f.seek(max(0, at - 16))
            return f.read(16) == b"APK Sig Block 42"
    except (OSError, ValueError, zipfile.BadZipFile):
        return False


def app_file(root: Path) -> str:
    """The newest .apk that installs (else any .apk, else .aab) the project built: in the project folder or one project
    folder below it."""
    found: dict[str, list[Path]] = {".apk": [], ".aab": []}
    try:
        bases = [root, *(d for d in root.iterdir() if d.is_dir() and d.name not in SKIP_DIRS and not d.name.startswith("."))][:40]
    except OSError:
        return ""
    for base in bases:
        for d in APK_DIRS:
            if (base / d).is_dir():
                for ext, rows in found.items():
                    rows += [p for p in (base / d).rglob(f"*{ext}") if "androidTest" not in p.name]
    for rows in found.values():
        if rows:
            newest = sorted(rows, key=lambda p: p.stat().st_mtime, reverse=True)
            return str(next((p for p in newest if p.suffix == ".apk" and signed(p)), newest[0]))
    return ""


def app_id(root: Path) -> str:
    """The Android application id the project declares (build.gradle, app.json)."""
    for pat in ("app/build.gradle*", "android/app/build.gradle*", "*/app/build.gradle*", "*/android/app/build.gradle*"):
        for p in root.glob(pat):
            try:
                if m := re.search(r"applicationId\s*=?\s*[\"']([\w.]+)[\"']", p.read_text(encoding="utf-8", errors="replace")):
                    return m.group(1)
            except OSError:
                continue
    for p in (*root.glob("app.json"), *root.glob("*/app.json")):
        try:
            if m := re.search(r'"package"\s*:\s*"([\w.]+)"', p.read_text(encoding="utf-8", errors="replace")):
                return m.group(1)
        except OSError:
            continue
    return ""


def app_kit(root: Path) -> str:
    """What the app's screens are written with; "" when the files do not say. The look at a Flutter app named changes in Jetpack
    Compose words, which the model then had to translate (2026-12-25)."""
    def text(*names: str) -> str:
        out = []
        for name in names:
            for p in (*root.glob(name), *root.glob(f"*/{name}")):
                with contextlib.suppress(OSError):
                    out.append(p.read_text(encoding="utf-8", errors="replace"))
        return "\n".join(out)
    if "flutter" in text("pubspec.yaml"):
        return "Flutter (Dart widgets and ThemeData)"
    if '"react-native"' in text("package.json"):
        return "React Native (components and StyleSheet)"
    gradle = text("app/build.gradle", "app/build.gradle.kts", "gradle/libs.versions.toml")
    return "Jetpack Compose (Kotlin)" if "compose" in gradle else "Android views (XML layouts and styles)" if gradle else ""


def app_info(root: Path) -> dict:
    """Quick links of the App Factory board: the built app, its id and the newest screenshot folder."""
    apk = app_file(root)
    shots = next((str(d) for d in (root / "shots", root / "screenshots", *root.glob("*/shots")) if d.is_dir()), "")
    return {"kind": "app", "apk": apk, "app_id": app_id(root), "shots": shots, "package": apk, "checked": time.time()}


def _start_line(session_id: str, root: Path) -> str:
    from . import relaunch
    first = next(iter(relaunch.candidates(session_id, root)), None)
    return (first.get("shown") or first["command"]) if first else ""


def info(session_id: str, root: Path) -> dict:
    """Quick links of the Web Factory board: the running site, the project's database (MySQL in WSL: phpMyAdmin with the
    login it needs; SQLite: the file), the newest package."""
    preview = _site_for(root)
    if not preview:
        from . import ledger
        for line in ledger.live_servers(session_id):
            if m := URL_RX.search(line):
                preview = m.group(0).rstrip(".,;:")
                break
    if not preview:  # a server the app no longer tracks (the app restarted; a CLI started it): the answer's local
        # address, when something listens there
        preview = _answered_url(session_id)
    db, db_login, sqlite = "", None, ""
    mysql = _mysql_name(root)
    try:
        from ..tools import wsl
        st = wsl.load()
        if mysql and st.get("installed") and st.get("db_password"):
            db = f"http://localhost:{wsl.PORT}/phpmyadmin/"
            login = wsl.db_info(st)
            db_login = {"user": login["user"], "password": login["password"], "database": mysql,
                        "host": login["host"], "port": login["port"]}
    except Exception:  # noqa: BLE001
        pass
    if not db:
        sqlite = _sqlite_file(root)
    pkg = ""
    try:
        zips = [p for d in (root / "dist", root / "release", root) if d.is_dir() for p in d.glob("*.zip")]
        if zips:
            pkg = str(max(zips, key=lambda p: p.stat().st_mtime))
    except OSError:
        pass
    sql = next((str(p) for p in (root / "database" / "schema.sql", root / "schema.sql", root / "database.sql") if p.is_file()), "")
    return {"kind": "web", "preview": preview, "db": db, "db_login": db_login, "sqlite": sqlite, "package": pkg, "sql": sql,
            "start": "" if preview else _start_line(session_id, root), "checked": time.time()}
