"""Running the tools a model called: parallel jobs, guards against repeats and closed tools, the live to-do list kept in step, team calls.

Split out of orchestrator.py (round 2026-11-20); every name here is re-exported there."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
from pathlib import Path

from ..config import redact
from ..tools.registry import figures as registry_figures, record_figures
from ..tools.registry import READ_ONLY, TOOLS, ToolContext, ToolResult, todo_patch
from ..tools.browser_tools import is_browser_tool, label as _browser_label
from . import catalog

# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from .checks import groups_of  # noqa: F401
from .prompts import HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, CHAT_NOTE, ABILITY_ASK, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, RULE_TOPICS, SCREENSHOT_RULE, ENV_SECTION, rule_topics, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import plan_steps, request_steps, request_parts, error_playbook, NOT_FOUND, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, SMALL_TALK, ACTION, WORK, QUESTION, CORE_TOOLS, WEB_WORDS, GROUP_TOOLS, GROUPED, GROUP_WORDS, tool_groups, STRONG_BROWSER, BROWSER_WORDS, CODE_NOT_RUN, HOWTO, SHELL_FENCES, FENCE, CMD_START, fenced_commands, is_small_talk, FILE_NAME, CURRENT_INFO, needs_research, is_knowledge_question, ANNOUNCE, PROMISE, is_promise, is_announcement, FILE_CLAIM, ACTION_ECHO, CHANGE_REQUEST, CHANGE_CLAIM, FILE_EDIT_ASK, FILE_REF, DELIVER_VERB, DELIVERABLES, CLAIMED_FILE, _shown_files, tool_hint, missing_deliverables, FOREIGN_SCRIPT, TRANSLATE_HINT, LATIN_LANGS, CONTINUE_WORDS, wrong_language, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401
from .runstate import RUNS, Run, TOOL_TITLES, _emit, _step  # noqa: F401
from .guards import PAGE_TOOLS  # noqa: F401
from .continuity import EVIDENCE_TOOLS, todo_line  # noqa: F401


REPEAT_GUARD = {"fetch_url", "web_search", "research", "use_skill"}


# The request asks to run / test the result; tools that really did that
# "tekrar dene / yeniden dene / bir daha dene / try again" is a retry of the last request, not a request to test it:
# a PDF report retried with "tekrar dene" was sent back with "open the page in the browser and test it".
VERIFY_ASK = re.compile(r"test\s*et|\btest\b|(?<!tekrar )(?<!yeniden )(?<!bir daha )(?<!tekrardan )dene(yin|yip|)\b|"
                        r"çalıştır(?!abil|ıl|ma[ksz])|başlat|tarayıcıda|run it|start it|"
                        r"in the browser|try it", re.I)
# Files a run / browser check can apply to (code, pages, scripts, configs of an app). A task that only made
# documents, images or media (PDF, Word, Excel, slides, pictures) has nothing to start or open in a browser: its own
# tool (make_doc) reads the result back and verifies it.
RUNNABLE_FILE = re.compile(r"\.(?:html?|php|jsx?|tsx?|mjs|cjs|vue|svelte|css|scss|astro|py|rb|go|rs|java|kt|kts|cs|"
                           r"cpp|cc|c|h|hpp|swift|dart|sh|ps1|bat|cmd|sql|json|ya?ml|toml|ini|env)$", re.I)


PAGE_FILE = re.compile(r"\.(?:html?|php|jsx|tsx|vue|svelte|astro)$", re.I)


def page_changed(files) -> bool:
    """The task wrote a page someone opens in a browser (a site, a web app): built but never looked at, it is not
    done - models answered "open it and tell me if something is wrong" (user, 2026-12-06). A file kind, no words."""
    return any(PAGE_FILE.search(str(f)) and "node_modules" not in str(f) and ".doc-sources" not in str(f)
               for f in files or ())


_DOC_ASK = re.compile(r"\b(?:pdf|docx?|word|pptx?|powerpoint|xlsx|excel|rapor\w*|belge\w*|döküman\w*|doküman\w*|"
                      r"report|document|sunum\w*|slides?|presentation)\b", re.I)
_SITE_ASK = re.compile(r"\b(?:site\w*|web\s*sayfa\w*|web\s*uygulama\w*|uygulama\w*|app|website|web\s*app|landing|"
                       r"oyun\w*|game|dashboard|panel|localhost|sunucu|server)\b", re.I)


def doc_task(run, request: str) -> bool:
    """The task delivers a document (a report, a PDF / Word / slides), not a site: an HTML file written on the way (a
    make_doc source, a fallback copy of the report) is not a page to open and click through. A guidexy report's
    HTML copy got "web pages were written but none was opened" and a browser test (2026-12-09)."""
    if _SITE_ASK.search(request or "") and not _DOC_ASK.search(request or ""):
        return False
    made_doc = any((s.get("data") or {}).get("tool") == "make_doc" for s in getattr(run, "steps", None) or [])
    return made_doc or (bool(_DOC_ASK.search(request or "")) and not _SITE_ASK.search(request or ""))


def runnable_changed(files) -> bool:
    """Whether the task wrote anything that can be run or opened as an app (not only documents / media)."""
    return any(RUNNABLE_FILE.search(str(f)) and ".doc-sources" not in str(f).replace("\\", "/") for f in files or ())


# The request asks to TEST it (not only to start it): "test et / dene / tarayıcıda / try it / verify"
TEST_ASK = re.compile(r"test\s*et|\btest\b|(?<!tekrar )(?<!yeniden )(?<!bir daha )(?<!tekrardan )dene(yin|yip|)\b|"
                      r"tarayıcıda|in the browser|try it", re.I)
# Code that makes a page do something (scripts, components): opening such a page shows it loads, not that it works
INTERACTIVE_FILE = re.compile(r"\.(?:jsx?|mjs|tsx?|vue|svelte|php)$", re.I)


def interactive_changed(files) -> bool:
    """The task wrote page code with behaviour (buttons, forms, state): a test of it needs clicks / typing."""
    return any(INTERACTIVE_FILE.search(str(f)) and "node_modules" not in str(f) for f in files or ())


def interacted(run) -> bool:
    """At least one real action on a page went through (click, typing, key, form) in this task.
    EVREN wrote a to-do app, opened it once with browser_navigate and answered "adding, completing and deleting
    work" - nothing was ever clicked (2026-12-06)."""
    return run.__dict__.get("browser_acts", 0) > 0


WEB_FILE = re.compile(r"\.(?:html?|php|jsx?|tsx?|vue|svelte|css|astro)$|(?:^|[\\/])package\.json$", re.I)


VERIFY_TOOLS = {"start", "web_screenshot", "browser_check", "browser_navigate", "browser_batch", "mobile_env", "wsl_env",
                "browser_snapshot"}


# A run that checks something (an install or mkdir is not a test): tests, linters, requests to a page, the program itself
TEST_CMD = re.compile(r"\b(test|tests|pytest|jest|vitest|phpunit|unittest|mocha|playwright|cypress|curl|wget|"
                      r"Invoke-WebRequest|iwr|php\s+-l|lint|tsc|flutter\s+test|gradlew\s+\w*test|xcodebuild\s+test|"
                      r"node\s+\S+\.m?js|python\s+\S+\.py|php\s+\S+\.php)\b", re.I)


async def _wait_online(cancel: asyncio.Event, limit: float) -> bool:
    """Polls until names resolve and a well-known host answers again (this computer is back online), at most limit
    seconds or until the task is stopped."""
    import socket

    def online() -> bool:
        try:
            socket.getaddrinfo("one.one.one.one", 443)
            with socket.create_connection(("1.1.1.1", 443), timeout=3):
                return True
        except OSError:
            return False
    end = time.monotonic() + limit
    while time.monotonic() < end and not cancel.is_set():
        if await asyncio.to_thread(online):
            return True
        try:
            await asyncio.wait_for(cancel.wait(), 10)
        except asyncio.TimeoutError:
            pass
    return False


def _served(run) -> bool:
    """A server was started in this task (start tool)."""
    return any(isinstance(s.get("data"), dict) and s["data"].get("tool") == "start" and s.get("status") == "done" for s in run.steps)


def _verified(run) -> bool:
    """Something was really run or looked at: a page opened, or a command that checks. A started server alone is not
    a test: an Expo app whose bundle answered 500 was reported as running because `start` printed its address, so
    once a server ran, only opening its page in a browser tool (console + network are reported there) counts.
    A task with no page at all (no server, no web file written: a CLI analysing a video, a script) is tested by
    running it: a rea-video survey/decompose run that worked was told "nothing was run or checked yet"."""
    served = tested = web = ran = False
    for s in run.steps:
        d = s.get("data") or {}
        if not isinstance(d, dict) or s.get("status") != "done":
            continue
        tool = d.get("tool")
        if tool in PAGE_TOOLS or tool == "mobile_env":
            return True
        if tool == "start":
            served = True
        elif tool in VERIFY_TOOLS or (tool == "run" and TEST_CMD.search(str(d.get("command") or ""))):
            tested = True
        elif tool == "run" and s.get("status") == "done":
            ran = True
        if tool in ("write_file", "edit_file") and WEB_FILE.search(str((d.get("args") or {}).get("path") or d.get("path") or "")):
            web = True
    return (tested or (ran and not web)) and not served


PLAN_GATED = {"write_file", "edit_file", "run", "start", "make_doc", "generate_image", "delete_file"}


MEDIA_CAP = {"generate_image": 6, "stock_photo": 10, "generate_video": 4, "animate_image": 4, "web_screenshot": 16,
             "browser_screenshot": 16, "browser_check": 16}


BOOKKEEPING = {"todo", "need_tools", "use_skill", "remember"}  # never part of a loop signature
# MCP tools that only say back what they were given (a thought, an echo): they do no work, so a turn of only them is
# not progress, and they are no part of a loop signature (P1-9b, 2026-12-09: sequentialthinking + echo turns kept a
# task "busy" while nothing happened).
NARRATIVE_MCP = {"echo", "sequentialthinking", "sequential_thinking", "think"}


def is_bookkeeping(name: str, args=None) -> bool:
    if name in BOOKKEEPING:
        return True
    if name != "mcp":
        return False
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            return False
    tool = str((args or {}).get("tool") or "") if isinstance(args, dict) else ""
    return tool.replace("-", "_").lower() in NARRATIVE_MCP

TODO_KEYS = {"advance", "done", "start", "add"}
_DONE_WORDS = {"completed", "complete", "done", "finished", "finish", "closed", "ok", "true", "x", "[x]", "✓", "✅"}
_START_WORDS = {"in_progress", "in progress", "inprogress", "started", "start", "doing", "active", "current", "working"}


def _item_no(current: list[dict], ref) -> int | None:
    """1-based number of the item a model means: a number, '#2', 'step 2', or (part of) its text."""
    s = str(ref or "").strip()
    if not s:
        return None
    if m := re.fullmatch(r"(?:#|step\s*|item\s*|madde\s*|adım\s*)?(\d{1,3})\.?", s, re.I):
        n = int(m.group(1))
        return n if 1 <= n <= len(current) else None
    import difflib
    key = re.sub(r"\W+", " ", s.lower()).strip()
    best, score = None, 0.0
    for i, t in enumerate(current, 1):
        c = re.sub(r"\W+", " ", t["content"].lower()).strip()
        r = 1.0 if key and (key in c or c in key) else difflib.SequenceMatcher(None, key, c).ratio()
        if r > score:
            best, score = i, r
    return best if score >= 0.8 else None


def todo_intent(spec: dict, body, current: list[dict]):
    """Every shape a model uses to tick its list, turned into advance / done / start (the call is changed in place;
    returns the body to use). The calculator, Google and Playwright runs sent {"id": 2, "status": "completed"},
    {"content": "<item>", "status": "completed"}, {"completed": [2]}, {"status": "done"} and a single item object as
    the body: none matched, every call answered "No change" and nemotron called todo 117 times in 66 turns."""
    if not current:
        return body
    obj = None
    if isinstance(body, str) and body.strip():
        try:
            from ..tools.agent_tools import loose_json
            obj = loose_json(body)
        except ValueError:
            obj = None
    # one object (or a list of objects) that names existing items with a status = ticks, not a new plan
    objs = [obj] if isinstance(obj, dict) and not (obj.get("items") or obj.get("todos")) else (
        obj if isinstance(obj, list) and obj and all(isinstance(o, dict) for o in obj) else [])
    # The body is an update only when every object in it names an item the list already has (a new plan that shares
    # a word or two with the old one is still a new plan).
    if objs and not all(any(o.get(k) not in (None, "") for k in ("id", "index", "item", "number", "num", "n", "step",
                                                                   "position", "task", "no", "completed", "tick"))
                        or _item_no(current, o.get("content") or o.get("title") or o.get("text") or "")
                        for o in objs):
        return body
    src = [spec] + objs
    done, start, used_body = [], [], False
    for o in src:
        status = str(o.get("status") or o.get("state") or "").strip().lower()
        ref = next((o[k] for k in ("id", "index", "item", "number", "num", "n", "step", "position", "task", "no")
                    if o.get(k) not in (None, "")), None)
        if ref is None and o is not spec:
            ref = o.get("content") or o.get("title") or o.get("text")
        nums = [n for n in (_item_no(current, r) for r in (ref if isinstance(ref, list) else [ref])) if n] if ref is not None else []
        if nums and status in _DONE_WORDS:
            done += nums
        elif nums and status in _START_WORDS:
            start += nums[:1]
        elif not nums and status in _DONE_WORDS and o is spec:
            spec["advance"] = True  # "status": "completed" alone: the item in progress is finished
        for k in ("completed", "complete", "finished", "finish", "tick", "check", "mark_done", "done_items", "checked"):
            v = o.get(k)
            if v not in (None, "", False, [], "false"):
                vals = v if isinstance(v, list) else re.split(r"[,;]\s*", str(v)) if not isinstance(v, bool) else []
                done += [n for n in (_item_no(current, x) for x in vals) if n]
        if o is not spec and (nums or any(k in o for k in ("completed", "complete", "tick", "mark_done"))):
            used_body = True
    if objs and len(objs) == len(current) and all(isinstance(o.get("content"), str) for o in objs) and not used_body:
        return body  # a whole list with statuses: the normal new-list path handles it
    if objs and used_body and len(objs) < len(current):
        body = ""  # the body was the update, not a plan
    elif objs and used_body and all(_item_no(current, o.get("content") or "") for o in objs):
        body = ""  # the same items again with new statuses: applied as ticks below
    if done:
        prev = spec.get("done")
        spec["done"] = list(dict.fromkeys(([prev] if prev and not isinstance(prev, list) else prev or []) + done))
    if start and "start" not in spec:
        spec["start"] = start[0]
    return body


def todo_noop(run, text: str) -> ToolResult:
    """A todo call that changed nothing. Twice in a row: the list is closed for the task (the app ticks it from the
    work done and at the final answer) and the model is told to move on - it never loops on the list again."""
    run.todo_noops = getattr(run, "todo_noops", 0) + 1
    if run.todo_noops >= 2 and not getattr(run, "factory", False):  # the factory stages stay the model's to tick
        run.todo_closed = True
        return ToolResult(True, "No change again. The to-do list is now closed for this task and the app updates it "
                          "itself. Do not call todo again: continue with the next real step using the other tools, or "
                          "if everything is done, write the final answer now.")
    return ToolResult(True, text)


STUCK_WARN = 4  # failed tool rounds in a row: every 4th one the model is told to change the approach (never stopped)


# Tools that only read or look things up: several of them in one turn can run at the same time.
PARALLEL_SAFE = {"research", "web_search", "fetch_url", "read_file", "list_dir", "search_code", "symbols", "impact",
                 "read_document", "web_screenshot", "places", "my_location", "ask_model", "list_models", "use_skill", "mcp",
                 "stock_photo", "inspect_media"}


# An item about one kind of file, named by its language instead of a file name ("CSS stilleri", "JavaScript işlevleri")
TODO_KIND = {e: re.compile(p, re.I) for es, p in (
    (("css", "scss", "sass", "less"), r"\b(?:css|scss|sass|stil|style)"),
    (("js", "mjs", "jsx", "ts", "tsx"), r"\b(?:javascript|js|typescript|ts|script)\b|i[şs]lev|fonksiyon|function"),
    (("html", "htm"), r"\bhtml\b|sayfa\s*yap[ıi]s|page\s*structure|markup|i[çc]erik\s*yap"),
    (("py",), r"\bpython\b"), (("php",), r"\bphp\b"), (("sql",), r"\bsql\b|veritaban|database|tablo"),
) for e in es}
TODO_DOC = {"pdf": ("pdf",), "docx": ("word", "docx"), "pptx": ("sunum", "powerpoint", "pptx", "slayt", "slide", "presentation"),
            "xlsx": ("excel", "xlsx", "tablo", "spreadsheet"), "html": ("html", "web"),
            "any": ("rapor", "report", "belge", "document", "doküman")}


SCRIPT_EXTS = {".py", ".js", ".mjs", ".ts", ".sh", ".ps1", ".bat", ".php", ".rb", ".go", ".pl"}


def _named_document_formats(text: str) -> set[str]:
    words = set(re.findall(r"\w+", text.casefold()))  # not `tokens`: that is the token-count module
    return {kind for kind, aliases in TODO_DOC.items() if kind != "any" and words.intersection(aliases)}


# Y6: words that make a to-do item a real test (a verify / check word alone does not)
TODO_TEST_WORDS = re.compile(r"test|dene|[çc]al[ıi][şs]t[ıi]r|\brun\b|\bexecute\b|\bdemo\b|taray[ıi]c|browser", re.I)
TODO_RUN = re.compile(r"[çc]al[ıi][şs]t[ıi]r|test|dene|do[ğg]rula|kontrol|\b(?:run|execute|verify|check|demo)\b", re.I)


# A server / emulator started with `start` finishes the item that says so ("php -S ... sunucusunu başlat")
TODO_START = re.compile(r"ba[şs]lat|sunucu|server|serve|start|launch|emülatör|emulator|localhost", re.I)


TODO_FIX = re.compile(r"d[üu]zelt|onar|gider|iyile[şs]tir|\bfix|repair|debug|resolve|improve|polish", re.I)
TODO_BROWSER = re.compile(r"taray[ıi]c|browser|ekran|g[öo]rsel|\bui\b|aray[üu]z|oyna|play", re.I)

TODO_FILE = re.compile(r"[\w./\\-]+\.(?:[a-z]{1,5})\b", re.I)
# Items about collecting information, and the read-only tools whose successful result proves them
TODO_GATHER = re.compile(r"topla|bilgi(leri|sini)?\s*(al|oku|getir|[çc]ek)|ara[şs]t[ıi]r|incele|oku\b|bul\b|gather|collect|"
                         r"research|look\s*up|find\b|read\b|fetch", re.I)
BROWSER_ACTS = {"browser_click", "browser_type", "browser_batch", "browser_form", "browser_key",
                # Playwright MCP's own action tools (the browser engine when it is connected)
                "browser_press_key", "browser_fill_form", "browser_select_option", "browser_hover", "browser_drag",
                "browser_file_upload"}
BROWSER_PAGE_SWITCHES = {"navigate", "navigate_back", "tabs", "back", "forward", "close"}
BROWSER_BAD = re.compile(r"console error|failed request|\bHTTP [45]\d\d\b|\b(?:404|500) (?:Not Found|Internal)|Uncaught|"
                         r"stopped:|not on the page|is hidden|Traceback", re.I)
PAGE_BAD = re.compile(r"console error|failed request|\bHTTP [45]\d\d\b|\b(?:404|500) (?:Not Found|Internal)|Uncaught|"
                      r"Traceback", re.I)
# Items about a test suite / build (pytest, npm test ...): a browser click never proves those
TEST_CMD_WORDS = re.compile(r"pytest|unit\s*test|birim\s*test|npm\s+test|jest|vitest|build|derle|lint", re.I)
LOOKUP_TOOLS = {"hardware_info", "system_info", "software_info", "mobile_info", "research", "web_search", "fetch_url",
                "read_document", "read_file", "list_dir", "search_code", "places", "recall"}
INVENTORY_TOOLS = {"system_info", "hardware_info", "software_info", "mobile_info"}


def _inventory_tools(item: dict) -> set[str]:
    """The lookup tools an item names ("Sistem genel bakışını al (system_info)", "web_search ile araştır")."""
    return LOOKUP_TOOLS.intersection(re.findall(r"\w+", item["content"].casefold()))


def _reconcile_inventory(run: "Run", changes: int) -> bool:
    """An item that names its lookup tools is done when those tools have run: it is ticked at once, in place. Only
    already-ticked items were verified before, so "… al (system_info)" stayed open 0/5 through a whole hardware report
    and every item closed together at the end (2026-12-09)."""
    observed = run.__dict__.get("lookup_reads", set())
    changed = False
    for item in run.todos:
        if item.get("verify") == "verified" and item["status"] == "completed":
            continue
        required = _inventory_tools(item)
        if (required and required <= observed and item_kind(item) not in ("build", "test", "fix", "run")
                and not item.get("paths") and not item.get("check")):
            if item["status"] != "completed":
                item["status"] = "completed"
                run.auto_ticked += 1
            item.update(verify="verified", verified_at=changes, lasting=True,
                        proof=", ".join(sorted(required)) + ": ok")
            changed = True
    return changed

def item_kind(t: dict) -> str:
    """What a to-do item is: the model's own label (todo kind=build/run/test/fix/research/doc/other) - it read the
    request, in whatever words and language. Only a list without labels (an old chat, a model that skipped them) is
    read from its words, as before; that guessing was the source of most wrong ticks and wrong nudges (2026-12-06)."""
    if k := t.get("kind"):
        return k
    c = t.get("content") or ""
    if TODO_FIX.search(c) and not TODO_BROWSER.search(c):
        return "fix"
    if TODO_BROWSER.search(c):
        return "test"
    if TODO_START.search(c) and not re.search(r"test|dene|do[ğg]rula|verify|check|kontrol", c, re.I):
        return "run"
    if TODO_RUN.search(c):
        # Y6: "dosyaları doğrula" / "verify the files" alone is a look at the work, not a test to run
        return "test" if TODO_TEST_WORDS.search(c) else "other"
    if TODO_GATHER.search(c) and not TODO_FILE.search(c) and not re.search(
            r"yaz|olu[şs]tur|haz[ıi]rla|write|create|make|build", c, re.I):
        return "research"
    return "build"


def asks_test(run, request: str, words: re.Pattern, methods=("browser", "command")) -> bool:
    """Use an explicit verification method before interpreting older plain-text plans."""
    items = run.todos or []
    if any(item.get("check") in methods for item in items):
        return True
    unspecified = [item for item in items if not item.get("check")]
    if any(item_kind(item) == "test" for item in unspecified):
        return True
    if any(item.get("check") for item in items) or (items and all(item.get("kind") for item in items)):
        return False
    return bool(words.search(request or ""))


def browser_only(t: dict) -> bool:
    """A test item that says it is checked in the browser (a test command's result does not prove it)."""
    if t.get("check"):
        return t["check"] == "browser"
    return item_kind(t) == "test" and bool(TODO_BROWSER.search(t.get("content") or "")) \
        and not TEST_CMD_WORDS.search(t.get("content") or "")


def browser_provable(t: dict) -> bool:
    """A test item a browser session can prove (not "run the unit tests": pytest / jest results prove those)."""
    return browser_only(t)


WORK_KINDS = {"file", "edit", "command", "process", "document", "image_gen", "video_gen", "video_edit", "speech", "photo"}


def work_done(run: "Run") -> int:
    """Finished real actions so far (files, commands, documents, media): a to-do claim is backed by one of these."""
    return sum(1 for s in run.steps if s.get("status") == "done" and s.get("kind") in WORK_KINDS)


def reconcile_written(run, changes: int) -> None:
    """Verify named outputs against successful writes under a single project directory."""
    written = getattr(run, "written_names", set())
    for idx, item in enumerate(run.todos):
        if (item.get("check") in ("browser", "command", "document") or item.get("document_paths")
                or item_kind(item) not in ("build", "doc", "fix")):
            continue
        if item.get("stage") and item["status"] != "completed" and any(
                t["status"] != "completed" for t in run.todos[:idx]):
            # Plan 3 (2026-12-09): an App Factory stage is ticked by its files only in its turn - a README written
            # early completed "Release" before stages 2-7. Its files wait; the stage ticks when the ones before it
            # are done (this runs again on every write and every todo call).
            continue
        explicit = item.get("paths") or item.get("document_paths")
        targets = {Path(x.replace("\\", "/")).as_posix() for x in explicit or TODO_FILE.findall(item["content"])}
        if not targets:
            continue
        roots = {""}
        if not explicit:
            first = min(targets)
            roots.update(p[:-len(first)] for p in written if p.endswith("/" + first))
        matches = [prefix for prefix in roots if all(prefix + t in written for t in targets)]
        if len(matches) == 1:
            paths = sorted(matches[0] + t for t in targets)
            if item["status"] == "completed" and item.get("verify") == "verified" and item.get("proof_paths") == paths:
                continue
            if item["status"] != "completed":
                run.auto_ticked += 1
            item.update(status="completed", verify="verified", verified_at=changes, lasting=True,
                        proof=", ".join(paths), proof_paths=paths)
        elif matches and item.get("proof_paths") and all(p in written for p in item["proof_paths"]):
            # The same names written again under another folder (evren wrote todo/index.html, then a stray copy at
            # the root): the files that proved the item still exist, so it stays done. A second copy is not a reason
            # to reopen three finished items (web_app ended "open to-dos 4/7" with every file in place).
            continue
        elif item.pop("proof_paths", None):
            item.pop("proof", None)
            item.update(status="pending", verify="stale", lasting=False)


def reconcile_documents(run: "Run", ctx: ToolContext, changes: int) -> bool:
    """Keep document checks tied to the latest verdict for each requested output."""
    results = {Path(path): result for path, result in ctx.doc_results.items()}
    updated = False
    for item in run.todos:
        targets = item.get("paths") if item.get("check") == "document" and item.get("paths") else item.get("document_paths")
        proven_paths = item.get("proof_paths") or []
        if not targets and proven_paths and all(Path(path) in results for path in proven_paths):
            targets = item["document_paths"] = proven_paths
            updated = True
        if not targets:
            continue
        from ..verification.core import made
        has_passed = all(made(results.get(Path(path), {}).get("status")) for path in targets)
        if has_passed and (item.get("verify") != "verified" or item["status"] != "completed"):
            if item["status"] != "completed":
                run.auto_ticked += 1
            item.update(status="completed", verify="verified", verified_at=changes, lasting=True,
                        proof="Document made: " + ", ".join(targets))
            updated = True
        elif not has_passed and item.get("verify") == "verified":
            item.update(verify="stale", lasting=False)
            item.pop("proof", None)
            updated = True
    return updated


def track_failed_edit(run: "Run", name: str, args: dict, res: ToolResult) -> None:
    """Files whose LAST edit attempt failed and that no later write or edit changed (run.failed_edits: path -> why).
    The final answer can then not call them done: evren claimed a five-module rename finished while the edits of
    pricing.py and README.md had failed again and again (night run 2026-12-08). Kept by path, never by words."""
    if name not in ("edit_file", "write_file"):
        return
    path = str((res.data or {}).get("path") or (args or {}).get("path") or "").replace("\\", "/").strip()
    if not path:
        return
    failed = getattr(run, "failed_edits", None)
    if failed is None:
        failed = run.failed_edits = {}
    data = res.data or {}
    if res.ok and not data.get("left_over") or data.get("noop") and not data.get("left_over"):
        failed.pop(path, None)  # written, edited, or the new text is really there with nothing of the old left
    elif name == "edit_file":
        first = next((ln for ln in (res.output or "").splitlines() if ln.strip()), "")
        failed[path] = first[:200]


def _auto_todo(run: "Run", name: str, args: dict, res: ToolResult, changes: int = 0) -> None:
    """Keeps the live to-do list in step with what really happened, also when a model forgets to tick it: a written
    file ticks the item that names it, a successful command the item about running/testing; the next item starts."""
    track_failed_edit(run, name, args, res)
    if res.ok and (res.data or {}).get("changed") is not False and (
            name in {"write_file", "edit_file", "make_doc", "run", "start"} or
            (res.data or {}).get("assertions")):
        run.todo_closed = False
        run.todo_noops = 0
    if res.ok and (assertions := (res.data or {}).get("assertions")):
        matched = False
        for item in run.todos:
            expected = item.get("expected_text")
            target_url = item.get("browser_url")
            if item.get("check") == "browser" and expected and any(
                    a.get("text") == expected and (not target_url or a.get("page_url") == target_url)
                    for a in assertions):
                if item["status"] != "completed":
                    run.auto_ticked += 1
                item.update(status="completed", verify="verified", verified_at=changes,
                            proof=f"{name}: {expected}" + (f" on {target_url}" if target_url else ""))
                matched = True
        if matched:
            _advance_todo(run)
    if res.ok and name.removeprefix("browser_") in BROWSER_PAGE_SWITCHES and not (
            name == "browser_tabs" and args.get("action") in (None, "", "list")):
        run.__dict__["browser_ok"] = 0
        run.__dict__["browser_claimed"] = {}
    if name == "browser_batch":
        completed = (res.data or {}).get("completed_actions")
        if completed is None:
            completed = re.findall(r"(?m)^\d+\. (\w+):", res.output or "")
        last_switch = max((i for i, action in enumerate(completed) if action in BROWSER_PAGE_SWITCHES), default=-1)
        if last_switch >= 0:
            run.__dict__["browser_ok"] = 0
            run.__dict__["browser_claimed"] = {}
        interaction_steps = {"click", "type", "select", "key", "check", "form", "fill", "press"}
        batch_acts = sum(action in interaction_steps for action in completed[last_switch + 1:])
        total_acts = batch_acts + sum(action in interaction_steps for action in completed[:last_switch + 1])
    if name in BROWSER_ACTS and res.ok:
        # Counted with or without a to-do list: interacted() needs it (a batch of only snapshots / waits is no action)
        n = total_acts if name == "browser_batch" else 1
        run.__dict__["browser_acts"] = run.__dict__.get("browser_acts", 0) + n
    if name in BROWSER_ACTS:
        # A browser test is proven by the page itself: a click / typing / batch on the page that went through with no
        # console error, failed request or server error in its result. Two such actions verify the item about testing
        # in the browser. EVREN clicked Add, the checkbox and Delete, reloaded - all fine - and the item stayed open:
        # the app then sent it back "to finish", and it invented a CSS problem that did not exist.
        # Kept with or without a list: a list written (or ticked) after the test still gets this proof.
        out = res.output or ""
        # Only the PAGE's own errors undo the proof; a stale ref or a missed target ("stopped: ... not on the page")
        # is the tool use failing - the clean actions before it still count (Nemotron's tested to-do app stayed
        # "unverified" because one stale-ref stop wiped three clean clicks).
        page_bad = bool(PAGE_BAD.search(out))
        acts = batch_acts if name == "browser_batch" \
            else (1 if res.ok and not BROWSER_BAD.search(out) else 0)
        previous = run.__dict__.get("browser_ok", 0) if run.__dict__.get("browser_at") == changes else 0
        if page_bad or run.__dict__.get("browser_at") != changes:
            run.__dict__["browser_claimed"] = {}
        run.__dict__["browser_ok"] = 0 if page_bad else previous + acts
        if acts and not page_bad:
            run.__dict__["browser_at"] = changes
        bad = page_bad or not acts
    if name == "todo":
        return
    if name in BROWSER_ACTS:
        if not bad and run.__dict__["browser_ok"] >= 2:
            cand = [t for t in run.todos if t["status"] != "completed" or t.get("verify") != "verified"]
            # "Tarayıcıda test et ve hataları düzelt" is a browser test too: clean actions on the page are its proof
            # (the "fix" word kept it open while EVREN clicked through the whole app, 2026-12-06)
            cand = [t for t in cand if browser_provable(t) and not t.get("expected_text")]
            t = next((x for x in cand if x["status"] == "in_progress"), None) or next(
                (x for x in cand if x["status"] == "completed"), None) or _next_open(run, cand)
            claimed = run.__dict__.setdefault("browser_claimed", {})
            actions = run.__dict__["browser_ok"]
            if t is not None and (t["content"] in claimed or actions - max(claimed.values(), default=0) >= 2):
                t.update(verify="verified", verified_at=changes, proof=f"browser: {run.__dict__['browser_ok']} actions ok, no page errors")
                claimed.setdefault(t["content"], actions)
                if t["status"] != "completed":
                    t["status"] = "completed"
                    run.auto_ticked += 1
                _advance_todo(run)
        return
    data = res.data or {}
    if (data.get("verification") or {}).get("committed") is False:
        # A failed replacement kept the previous artifact on disk.
        return
    invalid = name == "delete_file" and res.ok or (
        name in ("write_file", "edit_file", "make_doc") and
        (data.get("verification") or {}).get("status") in {"FAIL", "FAILED"})  # PARTIAL = notes only: the file is there
    if invalid:
        path = Path(str(data.get("path") or args.get("path") or "").replace("\\", "/")).as_posix()
        invalidated = {written for written in run.written_names if Path(written) == Path(path)}
        if invalidated:
            run.written_names.difference_update(invalidated)
            reconcile_written(run, changes)
            _advance_todo(run)
        return
    if not res.ok or data.get("changed") is False:
        return
    if name in LOOKUP_TOOLS:
        if name in INVENTORY_TOOLS:
            run.__dict__.setdefault("inventory_reads", set()).add(name)
        run.__dict__.setdefault("lookup_reads", set()).add(name)
        if _reconcile_inventory(run, changes):
            _advance_todo(run)
        if any(name in _inventory_tools(item) for item in run.todos):
            return
        # "Bilgisayarın donanım bilgilerini topla" with a successful hardware_info: the tool result is the proof.
        # The item being worked on (or the last one the model ticked without proof) is verified; the model's own
        # tick was shown as "unverified" next to a result everyone could see.
        cand = [t for t in run.todos if item_kind(t) == "research" and t.get("verify") != "verified"
                and not _inventory_tools(t)]
        t = next((x for x in cand if x["status"] == "in_progress"), None) or next(
            (x for x in reversed(cand) if x["status"] == "completed"), None) or _next_open(run, cand)
        # (T2: the next research item closes with the lookup that does its work, also when the model never marked it
        # in progress - the Trendyol research was done while its item stayed open.)
        if t is not None:
            t.update(verify="verified", verified_at=changes, proof=f"{name}: ok", lasting=True)  # a file change later does not undo a lookup
            if t["status"] != "completed":
                t["status"] = "completed"
                run.auto_ticked += 1
            _advance_todo(run)
        return
    open_items = [t for t in run.todos if t["status"] != "completed"]
    hit = None
    path = str((res.data or {}).get("path") or (args or {}).get("path") or "")
    if path and name in ("write_file", "edit_file", "make_doc"):
        base = Path(path).name.lower()
        relative = Path(path.replace("\\", "/")).as_posix()
        verification = (res.data or {}).get("verification") or {}
        from ..verification.core import made
        if (verification and not made(verification.get("status"))) or (not verification and re.search(
                r"SYNTAX ERROR|does not parse|JavaScript error", res.output or "", re.I)):
            run.written_names.discard(relative)
            reconcile_written(run, changes)
            _advance_todo(run)
            return  # a file that does not parse yet (its first part of several, or broken) is not a finished item

        run.written_names.add(relative)
        previous = run.auto_ticked
        reconcile_written(run, changes)
        if run.auto_ticked != previous:
            _advance_todo(run)
        hit = None
        open_items = [t for t in run.todos if t["status"] != "completed"
                      and not t.get("paths") and not TODO_FILE.search(t["content"])]
        ext = Path(path).suffix.lower().lstrip(".")
        words = TODO_DOC.get(ext, ()) + TODO_DOC["any"]
        if name == "make_doc":
            matching = []
            for t in run.todos:
                if (t.get("check") in ("browser", "command") or t.get("paths")
                        or TODO_FILE.search(t["content"]) or item_kind(t) not in ("build", "doc")):
                    continue
                formats = _named_document_formats(t["content"])
                if formats == {ext} and t.get("document_paths", [relative]) == [relative]:
                    matching.append(t)
            if len(matching) == 1:
                hit = matching[0]
            elif not matching:
                hit = next((t for t in open_items if t.get("check") not in ("browser", "command")
                            and item_kind(t) in ("build", "doc")
                            and any(w in t["content"].lower() for w in TODO_DOC["any"])
                            and not any(w in t["content"].lower() for fmt, aliases in TODO_DOC.items()
                                        if fmt != "any" for w in aliases)), None)
        if name == "make_doc" and made(verification.get("status")):
            # make_doc read the file back and the verification engine passed it: that IS the proof. The item that
            # made it is verified, and so is an item about checking that document ("PDF dosyasını okuyup doğrula"),
            # which stayed open and made the app report "not finished: open to-dos 1/3" after a verified PDF.
            proof = f"make_doc {Path(path).name}: {verification.get('status')}"
            if hit is None:
                # T2: the verified document closes the item that asked for it in the same step - one that names its
                # format among others ("DOCX ve PDF raporu"), or the build/doc item being worked on. On 7 December a
                # DOCX passed its check while "DOCX raporunu oluştur" was still reported open (1/5).
                plain = [t for t in run.todos if t["status"] != "completed" and not t.get("paths")
                         and t.get("check") not in ("browser", "command") and item_kind(t) in ("build", "doc", "other")]
                hit = next((t for t in plain if ext in _named_document_formats(t["content"])
                            and t.get("document_paths", [relative]) == [relative]), None) \
                    or next((t for t in plain if t["status"] == "in_progress"
                             and not (_named_document_formats(t["content"]) - {ext})), None)
            for t in run.todos:
                c = t["content"].lower()
                formats = _named_document_formats(c)
                about_doc = base in c or (formats == {ext} if formats else any(w in c for w in words))
                # Y6 made "PDF dosyasını okuyup doğrula" a look at the work ("other"), not a test to run: for a
                # document, that look is exactly what make_doc's read-back did, so it closes too.
                document_check = t.get("check") == "document" or (
                    not t.get("check") and not browser_only(t) and (item_kind(t) == "test" or (
                        item_kind(t) == "other" and re.search(r"do[ğg]rula|verify|check|kontrol|oku|incele|review",
                                                              c, re.I))))
                if t is hit or (about_doc and document_check and not t.get("paths")
                                and t.get("document_paths", [relative]) == [relative]):
                    t.update(verify="verified", verified_at=changes, proof=proof,
                             document_paths=[relative], lasting=True)
                    if t is not hit and t["status"] != "completed":
                        t["status"] = "completed"
                        run.auto_ticked += 1
            if not hit or hit["status"] == "completed":
                _advance_todo(run)
                return
        elif not hit and name == "write_file":  # "write report.html" while the file is called rapor.html
            hit = next((t for t in open_items if t["status"] == "in_progress"
                        and any(w in t["content"].lower() for w in words)), None)
        if name == "write_file":
            # "CSS stilleri (modern, responsive)" / "JavaScript işlevleri (ekle, sil)" name no file: the file of that
            # kind, written whole (it parses), is that item's work. The item being worked on, or the next one right
            # after it. Left to the model they stayed open and the app wrote "not finished 3/6" under a working app.
            kind = TODO_KIND.get(Path(path).suffix.lower().lstrip("."))
            if kind:
                fits = [t for t in open_items if item_kind(t) == "build" and kind.search(t["content"])
                        and not TODO_FILE.search(t["content"])]
                other = next((t for t in fits if t["status"] == "in_progress"), None) or _next_open(run, fits)
                if other is not None and other is not hit:
                    if hit is None:
                        hit = other
                    else:  # app.js closes "files (index.html, style.css, app.js)" AND "JavaScript işlevleri"
                        other["status"] = "completed"
                        run.auto_ticked += 1
            if hit is None and Path(path).suffix.lower() in SCRIPT_EXTS:
                # T2: a script written whole (it parses) is the work of the single build item in progress that names
                # no file and lists no several parts ("veri toplama betiğini yaz"): it closes with the write.
                hit = next((t for t in open_items if t["status"] == "in_progress" and item_kind(t) == "build"
                            and not re.search(r",|\bve\b|\band\b|&", t["content"], re.I)), None)
        # (earlier items still in progress stay so: only the model or a check closes them, never the app's guess)
    elif name == "start":
        # Only the item being worked on now: any successful command ("php -v") used to tick the first open item that
        # mentions running / testing, even item 6 while item 1 was still in progress, so the list showed later steps
        # finished out of order.
        # A started server only finishes an item about starting it; "test in the browser and fix the errors" was ticked
        # the moment `python -m http.server` ran, while the testing and fixing had not begun. An item that also asks
        # to fix / debug, or to check in the browser, is never closed by a command: only the model knows it is done.
        # A command that is not a check (php -v, pip install, python main.py) ticks nothing: a passing check does,
        # through evidence_todo, with the engine's proof.
        def fits(t: dict) -> bool:
            return item_kind(t) == "run"
        candidates = [t for t in run.todos if fits(t) and t.get("verify") != "verified"]
        hit = next((t for t in candidates if t["status"] == "in_progress"), None) \
            or next((t for t in candidates if t['status'] == 'completed'), None) or _next_open(run, candidates)
        data = res.data or {}
        status = data.get("http_status")
        if data.get("listening") and status is not None and (status == 0 or status >= 500 or not data.get("http_bytes")):
            # The port answers but the site does not work (5xx, no answer, an empty page): not done (finding C,
            # 2026-12-16 - the Server stage was ticked while every page failed). The start result says why.
            return
        if hit and data.get("listening"):
            hit.update(verify="verified", verified_at=changes, lasting=True,
                       proof=f"process {data['process_id']} accepted a connection"
                             + (f", its first page answered HTTP {status}" if status else ""))
        elif data.get("listening") is False:
            return
    if not hit:
        return
    hit["status"] = "completed"
    run.auto_ticked += 1
    _advance_todo(run)


def browser_proof_on_tick(run: "Run", changes: int | None = None) -> None:
    """The model ticks the browser-test item AFTER testing (often the whole list at once, at the end): the clean
    actions already on record are its proof. Nemotron 550B clicked through its to-do app in four clean batches, then
    ticked all five items together - the test item showed "unverified" next to a real test (2026-12-06)."""
    proof = run.__dict__.get("browser_ok", 0)
    verified_at = run.__dict__.get("browser_at", 0)
    if proof < 2 or (changes is not None and verified_at != changes):
        return
    candidates = [t for t in run.todos if t["status"] == "completed" and not t.get("verify")
                  and not t.get("expected_text") and browser_provable(t)]
    if len(candidates) == 1:
        item = candidates[0]
        claimed = run.__dict__.setdefault("browser_claimed", {})
        if item["content"] not in claimed and proof - max(claimed.values(), default=0) < 2:
            return
        item.update(verify="verified", verified_at=verified_at, proof=f"browser: {proof} actions ok, no page errors")
        claimed.setdefault(item["content"], proof)
        run.todos = [dict(t) for t in run.todos]
        _emit(run, "todos", todos=run.todos)


def _next_open(run: "Run", cand: list):
    """The first pending candidate right after the work in progress: every item before it is done or the one being
    worked on now (a vague in-progress item such as "combine the files" must not block the proof for the next step,
    but item 6 is never ticked while items 4 and 5 are untouched)."""
    seen_open = 0
    for t in run.todos:
        if t["status"] == "completed":
            continue
        if t in cand and t["status"] == "pending":
            return t
        seen_open += 1
        if t["status"] != "in_progress" or seen_open > 1:
            return None
    return None


def _advance_todo(run: "Run") -> None:
    if not any(t["status"] == "in_progress" for t in run.todos):
        nxt = next((t for t in run.todos if t["status"] == "pending"), None)
        if nxt:
            nxt["status"] = "in_progress"
    run.todos = [dict(t) for t in run.todos]
    _emit(run, "todos", todos=run.todos)


def evidence_todo(run: "Run", check, changes: int, root: Path | None = None) -> None:
    """A check (test, type check, linter) ran: the engine's own proof for the list. Passed: the item in progress
    that is about running / testing / checking is ticked and marked verified (with the file-change count it saw,
    so a later change makes it stale); an item the model had already ticked and that the check is about is
    verified too. Failed: the item in progress (or the last ticked check item) is marked failed - the model's tick
    stays its claim, the list shows the failure next to it."""
    if not run.todos or check is None or check.state not in ("PASSED", "FAILED"):
        return
    # test items a command can prove (a browser test is proven in the browser), and fix items (a passing check after
    # the fix verifies it; the model still ticks it)
    about = [t for t in run.todos
             if (item_kind(t) in ("test", "fix") or t.get("check") == "command")
             and t.get("check") != "document" and not browser_only(t)]
    if check.runner in ("verified-build", "gradle-build", "project-build"):
        return
    if check.runner == "verified-test":
        from ..tools.task_proof import stages
        if any(p.get("missing") for p in check.proofs):
            return
        checked = {target.rsplit("|", 1)[-1] for target in check.targets}
        about = [t for t in about if stages(t.get("content", "")) <= checked]
    if check.checked_file is not None:
        # A scoped syntax check cannot complete a general test or a different file's check.
        about = [t for t in about if root is not None and len(paths := t.get("paths") or []) == 1
                 and (root / paths[0]).resolve() == check.checked_file.resolve()]
    cur = next((t for t in about if t["status"] == "in_progress"), None)
    claimed = [t for t in about if t["status"] == "completed"]
    target = cur or (claimed[-1] if claimed else None)
    if target is None:
        return
    target.pop("command_check", None)
    if check.state == "PASSED":
        # Plan 34 (2026-12-09): a passing run clears every item an earlier failure of the same tests marked (the
        # pass went to the item in progress; the test item the model had ticked stayed "failed" and the list showed
        # "1/5" at the end of a task whose tests passed). todo_states asks the evidence itself in any case.
        for t in about:
            if t is not target and t.get("verify") == "failed":
                t.pop("verify", None)
                t.pop("failed_check", None)
        target.pop("failed_check", None)
        target.update(verify="verified", verified_at=changes, proof=check.command[:160])
        if check.checked_file is not None:
            target["command_check"] = check.t
        if target["status"] != "completed" and (item_kind(target) == "test" or target.get("check") == "command"):
            target["status"] = "completed"
            run.auto_ticked += 1
    else:
        target.update(verify="failed", proof=check.command[:160], failed_check=check.t)
        target.pop("verified_at", None)
    _advance_todo(run)


# Plain to-do states (T1, 2026-12-09): the verified / unverified / failed / stale labels are gone from the UI and from
# what the model reads every turn. Items that produce documents or browse the web read as "unverified" and sent the
# model back to re-check work that was done. The engine still keeps its proof fields internally to tick items.
TODO_STATES = ("pending", "in_progress", "completed")


def _changed_since(run: "Run", at: int, changes: int) -> bool:
    """A file a check may depend on changed after change number `at` (documents and media written later - a
    README, a report - do not make a test or browser check out of date). Unknown paths count as a change."""
    from .evidence import affects_checks
    changed = getattr(getattr(run, "evidence", None), "changed", None)
    if changed is None or len(changed) < changes:
        return True
    return any(affects_checks(p) for p in changed[at:changes])


def todo_states(run: "Run", changes: int) -> list[dict]:
    """Each item with its plain state: pending, in_progress or completed. Only an item whose own check FAILED is
    open again (a real gap); there is no "unverified" or "stale" state any more (T1)."""
    out = []
    # Plan 34 (2026-12-09): an item is open again only while the failure that marked it is still an open failure
    # of the evidence (the same rule as the status block): a later passing run of the same tests, or a one-off
    # command a later run replaced, closes it - the item and the status line never disagree.
    ev = getattr(run, "evidence", None)
    if getattr(run, "proofs", None):
        from ..tools.task_proof import refresh
        refresh(run.proofs)
    still = [c for c in ev.open_failures() if not superseded_failure(run, c)] if ev is not None else []
    open_ts = {c.t for c in still}
    for t in run.todos:
        t = dict(t)
        state = t.get("status") or "pending"
        if t.get("verify") == "failed" and state == "completed" and (
                t.get("failed_check") is None and still or t.get("failed_check") in open_ts):
            state = "pending"
        if getattr(run, "proofs", None):
            from ..tools.task_proof import unmatched
            if unmatched(run.proofs, t):
                state = "pending"
                t["verify"] = "pending"
                t.pop("proof", None)
        t["state"] = state if state in TODO_STATES else "pending"
        out.append(t)
    return out


def deliverables_ready(run: "Run", ctx: ToolContext, request: str, answer: str, root: Path | None) -> bool:
    """The work of the task is on disk and nothing the engine checked is failing (T3): real work was done, no check
    or edit failed and stayed failed, no document failed its verification and no promised file is missing. Open
    to-do items are then bookkeeping the model forgot, not missing work."""
    if not (work_done(run) or run.__dict__.get("inventory_reads") or getattr(ctx, "doc_results", None)):
        return False
    ev = getattr(run, "evidence", None)
    from ..tools.task_proof import gaps
    if gaps(run) or (ev is not None and ev.open_failures()):
        return False
    if getattr(run, "failed_edits", None):
        return False
    # PARTIAL is warnings only (a read-back difference): the document is made (2026-12-09)
    if any((r or {}).get("status") == "FAILED" for r in (getattr(ctx, "doc_results", None) or {}).values()):
        return False
    if root is not None and answer:
        try:
            from .checks import missing_deliverables
            if missing_deliverables(request or "", answer, root, run.started):
                return False
        except Exception:  # noqa: BLE001 - when unsure, the items stay open
            return False
    return True


def superseded_failure(run: "Run", check) -> bool:
    """T4: a failed one-off command (recognised by its output only: `python -c "import os ..."`) that a later passing
    run replaced (`python rapor_olustur.py` passed afterwards) is history, not a gap still open."""
    checks = getattr(getattr(run, "evidence", None), "checks", None) or []
    if not any(str(t).startswith("cmd:") for t in check.targets) and check.runner != "tests":
        return False
    later = checks[checks.index(check) + 1:] if check in checks else []
    return any(c.state == "PASSED" for c in later)


def rebuilt_sources(ctx: ToolContext) -> set[str]:
    """Sources of documents that were rebuilt and passed: a failed edit of such a source is no longer a gap (the
    document was made again from a good source and passed its check)."""
    out = set()
    from ..verification.core import made
    for r in (getattr(ctx, "doc_results", None) or {}).values():
        if made((r or {}).get("status")) and r.get("source"):
            out.add(Path(str(r["source"]).replace("\\", "/")).as_posix().lstrip("./").lower())
    return out


def side_document(path: str, request: str, ctx: ToolContext) -> bool:
    """T4: an extra copy nobody asked for (report_v2.docx) next to a document of the same kind that passed."""
    name = Path(str(path).replace("\\", "/")).name.lower()
    if name and name in (request or "").lower():
        return False
    ext = Path(name).suffix
    from ..verification.core import made
    return any(Path(str(p)).suffix.lower() == ext and Path(str(p)).name.lower() != name
               and made((r or {}).get("status"))
               for p, r in (getattr(ctx, "doc_results", None) or {}).items())


def explained_in_answer(item: dict, answer: str) -> bool:
    """T4: the answer already speaks about this open item (most of its words are in it): listing it again under
    "not finished" only repeats what the user just read."""
    words = {w for w in re.findall(r"\w{4,}", (item.get("content") or "").casefold())}
    if not words or not answer:
        return False
    have = set(re.findall(r"\w{4,}", answer.casefold()))
    return len(words & have) / len(words) >= 0.7


def _norm(p) -> str:
    return str(p).replace("\\", "/").lstrip("./")


def untouched_todos(run: "Run", changed: list[str]) -> list[dict]:
    """Open items of the list that name files of which none was written in this task."""
    done = {_norm(p) for p in changed or []}
    out = []
    for t in run.todos:
        named = [_norm(p) for p in t.get("paths") or []]
        if t.get("status") != "completed" and named and t.get("kind") not in ("run", "test", "research") \
                and not t.get("check") and not any(
                p == d or p.endswith("/" + d) or d.endswith("/" + p) for p in named for d in done):
            out.append(t)
    return out


def settle_open_todos(run: "Run", changed: list[str] | None = None) -> int:
    """Closes the open items silently (the work is on disk, see deliverables_ready). Returns how many.
    changed: the files this task wrote. An item naming files of which none was written stays open: 120B ended a rename
    on a plan ("I will change Pricing.java, Cart.java...") with no edit, and the app ticked the whole list (2026-12-21)."""
    n = 0
    for t in run.todos:
        if t.get("status") != "completed":
            from ..tools.task_proof import unmatched
            if unmatched(getattr(run, "proofs", {}), t):
                continue
            if changed is not None and t in untouched_todos(run, changed):
                continue
            t["status"] = "completed"
            if t.get("verify") == "failed":
                t.pop("verify", None)
            n += 1
    if n:
        run.auto_ticked += n
        run.todos = [dict(t) for t in run.todos]
        _emit(run, "todos", todos=run.todos)
        # the safety net, on record: how many items only this end-of-task close ticked (a list that lagged shows here)
        log = run.__dict__.setdefault("todo_log", [])
        if len(log) < 60:
            log.append({"t": round(time.time(), 3), "settled_at_end": n})
    return n


# Calls that write a file: several in one turn run at the same time when each writes a different file.
PARALLEL_WRITE = {"write_file", "edit_file", "make_doc"}


def _job_path(job) -> str:
    a = job[1] if isinstance(job[1], dict) else {}
    return str(a.get("path") or "").replace("\\", "/").lower()


def _mcp_server(job) -> str:
    a = job[1] if job and isinstance(job[1], dict) else {}
    return str(a.get("server") or "").lower() if job and job[0] == "mcp" else ""


def _job_files(job, root=Path(".")) -> set:
    """Every file a call touches: its path and the source it reads (make_doc source=). A make_doc reading the .md that
    a write_file of the same reply writes ran at the same moment, read the half-written file and said 'No content'."""
    a = job[1] if isinstance(job[1], dict) else {}
    paths = set()
    for key in ("path", "source"):
        if isinstance(a.get(key), str) and a[key]:
            path = root / a[key]
            try:
                path = path.resolve()
            except (OSError, ValueError, RuntimeError):
                pass  # the tool reports an invalid path through its normal error channel
            paths.add(path)
    return paths


async def _run_jobs(run: "Run", ctx: ToolContext, jobs: list, offer, limits: dict, malformed: bool = False) -> list:
    """Runs one turn's tool calls. With parallel work on, consecutive read/lookup calls run together (results keep
    the call order); anything that changes files or runs commands runs alone, in order."""
    out: list = [None] * len(jobs)
    parallel = limits.get("parallel_tools", True)
    # The to-do update of a reply goes first: sent next to four lookups it was applied after them and the list on
    # screen lagged a whole turn behind (2026-12-09). Its result stays in its own place in the answer order.
    for k, job in enumerate(jobs):
        if job is not None and job[0] == "todo" and len(jobs) > 1:
            out[k] = await _exec(run, ctx, *job, offer)
            _auto_todo(run, job[0], job[1], out[k], len(ctx.files_changed))
    i = 0
    while i < len(jobs):
        job = jobs[i]
        if out[i] is not None:  # done above (the to-do update)
            i += 1
            continue
        if job is None:
            out[i] = ToolResult(False, "Malformed tool call.") if malformed else None
            i += 1
            continue
        group = [i]
        if parallel and (job[0] in PARALLEL_SAFE or job[0] in PARALLEL_WRITE):
            paths = _job_files(job, ctx.root)
            wrote = job[0] in PARALLEL_WRITE
            while len(group) < 8 and group[-1] + 1 < len(jobs) and jobs[group[-1] + 1] and out[group[-1] + 1] is None:
                nxt = jobs[group[-1] + 1]
                # A look at something written earlier in the same reply (write a page, then screenshot it) waits for
                # the write: run together, the screenshot found no file yet.
                if nxt[0] in PARALLEL_SAFE and wrote and nxt[0] in ("web_screenshot", "read_file", "list_dir",
                                                                     "search_code", "read_document"):
                    break
                if _mcp_server(nxt) and _mcp_server(nxt) in {_mcp_server(jobs[k]) for k in group}:
                    # Two calls to one MCP server (playwright: one browser page) at the same moment raced each
                    # other - navigate and read the console of a page not loaded yet. One server, one call at a time.
                    break
                next_paths = _job_files(nxt, ctx.root)
                if nxt[0] in PARALLEL_SAFE and not (nxt[0] == "read_file" and next_paths & paths):
                    paths.update(next_paths)
                    group.append(group[-1] + 1)
                elif nxt[0] in PARALLEL_WRITE and _job_path(nxt) and not (next_paths & paths):
                    paths.update(next_paths)
                    wrote = True
                    group.append(group[-1] + 1)
                else:
                    break
        if any(jobs[k][0] == "system_info" and (jobs[k][1] or {}).get("fields") is None
               and str((jobs[k][1] or {}).get("part") or "summary").lower() in ("summary", "") for k in group):
            ctx.__dict__["sysinfo_overview"] = True  # hardware_info in the same reply then skips the overview part
        if len(group) == 1:
            out[i] = await _exec(run, ctx, *job, offer)
        else:
            res = await asyncio.gather(*(_exec(run, ctx, *jobs[k], offer) for k in group), return_exceptions=True)
            for k, r in zip(group, res):
                out[k] = r if isinstance(r, ToolResult) else ToolResult(False, f"{type(r).__name__}: {r}")
        if ctx.__dict__.get("sysinfo_overview") and any(
                jobs[k][0] == "system_info" and not (isinstance(out[k], ToolResult) and out[k].ok) for k in group):
            # plan 5 (2026-12-09): set before the calls run (hardware_info in the same reply needs it), kept only when
            # the overview really came back - a failed system_info left hardware_info without its overview part
            ctx.__dict__.pop("sysinfo_overview", None)
        for k in group:
            _auto_todo(run, jobs[k][0], jobs[k][1], out[k], len(ctx.files_changed))
            # what was really read: the base of later fact checks. F4-5: a native MCP call keeps its own name here
            # (github__get_file_contents) - routed to mcp only when it runs - so MCP results never counted.
            if out[k].ok and (jobs[k][0] in EVIDENCE_TOOLS or ("_" in jobs[k][0] and jobs[k][0] not in TOOLS
                                                                and mcp_route(jobs[k][0], {}, ""))):
                ctx.evidence |= registry_figures(out[k].output)
                record_figures(ctx, out[k].output or "")
                # whole numbers too (18475): a document may write them with a thousands dot (18.475)
                ctx.__dict__.setdefault("evidence_ints", set()).update(
                    re.findall(r"(?<![\d.,])\d{4,9}(?![\d.,])", out[k].output or ""))
                ctx.sourced = True
        if reconcile_documents(run, ctx, len(ctx.files_changed)):
            _advance_todo(run)
        i = group[-1] + 1
    turns = getattr(run, "perf", {}).get("turns", [])
    audit = turns[-1].get("tool_offer") if turns else getattr(run, "tool_offer", None)
    if audit and "offered" in audit:
        for job, result in zip(jobs, out):
            name = job[0] if job else ""
            known = name in audit["offered"] or name in audit["filtered"]
            audit["calls"].append({"tool": name if known else "unknown", "offered": name in audit["offered"],
                                   "ok": bool(result and result.ok), "cached": bool(result and
                                   (result.data or {}).get("cached_read"))})
    # The last result of the turn carries the list's state (the model sees where the plan stands every turn).
    if (line := todo_line(run)) and out and isinstance(out[-1], ToolResult) and jobs[-1] and jobs[-1][0] != "todo":
        out[-1] = ToolResult(out[-1].ok, out[-1].output + line, out[-1].data)
    return out


ERR_LINE = re.compile(r"Uncaught|console\]|console error|SyntaxError|TypeError|ReferenceError|is not a valid", re.I)
SRC_EXT = {".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".html", ".htm", ".php", ".css"}


def locate_page_error(output: str, root) -> str:
    """A page error quotes a piece of code ('li button:has(text("x"))' is not a valid selector): find that code in the
    project's own files and say file:line. EVREN wrote that selector into script.js, read the error as "the browser
    does not support :has()" and made seven edits that never touched the line (2026-12-06)."""
    if not root or not ERR_LINE.search(output):
        return ""
    frags = []
    for line in output.splitlines():
        if not ERR_LINE.search(line):
            continue
        for q in re.findall(r"'([^'\n]{6,200})'|`([^`\n]{6,200})`", line):
            s = next(x for x in q if x)
            # the runtime text has the values filled in: also its part up to the first quote / value
            for f in (s, re.split(r"[\"'$]", s)[0]):
                f = f.strip()
                # not a bare name ('querySelector', 'Document') or an address / file name: those are everywhere
                if len(f) >= 6 and f not in frags and not re.fullmatch(r"\w+|https?://\S+|[\w.-]+\.\w{2,4}", f):
                    frags.append(f)
    if not frags:
        return ""
    base = Path(root)
    hits, seen = [], 0
    for p in base.rglob("*"):
        if seen > 300 or len(hits) >= 3:
            break
        if p.suffix.lower() not in SRC_EXT or any(x in p.parts for x in ("node_modules", ".git", "dist", "build", "vendor")):
            continue
        seen += 1
        try:
            if p.stat().st_size > 400_000:
                continue
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, ln in enumerate(lines, 1):
            if any(f in ln for f in frags):
                hits.append(f"{p.relative_to(base).as_posix()}:{i}: {ln.strip()[:200]}")
                break
    if not hits:
        return ""
    return ("[App note] The code this error quotes is in your own files - fix THAT line (the error is in the code, "
            "not in the browser):\n" + "\n".join(hits))


def call_key(ctx, name: str, args: dict, body: str) -> str:
    """One key for a call however it was written (Sorun 48): for a command, slashes, quotes, spaces and a leading
    `cd X &&` make no difference - a model got past "not run again" by turning / into a backslash."""
    text = (body or "").strip()
    if name not in ("run", "start"):
        return f"{name}:{json.dumps(args, sort_keys=True, ensure_ascii=False, default=str)}:{text}"
    rest = {k: v for k, v in args.items() if k not in ("command", "cwd", "timeout", "notify")}
    line = text or str(args.get("command") or "")
    cwd = str(args.get("cwd") or getattr(ctx, "shell_cwd", "") or ".")
    if m := re.match(r"""(?is)^\s*cd\s+(?:/d\s+)?("[^"]+"|'[^']+'|[^\s;&|]+)\s*(?:&&|;)\s*(.+)$""", line):
        cwd, line = str(Path(cwd) / m.group(1).strip("'\"")), m.group(2)
    flat = lambda s: re.sub(r"\s+", " ", re.sub(r"[\"']", "", s.replace("\\", "/"))).strip()  # noqa: E731
    try:
        where = (Path(ctx.root) / cwd).resolve().as_posix()
    except (OSError, ValueError, TypeError):
        where = flat(cwd)
    return f"{name}:{json.dumps(rest, sort_keys=True, ensure_ascii=False, default=str)}:{where}:{flat(line)}"


async def _exec(run: Run, ctx: ToolContext, name: str, args: dict, body: str,
                allowed: set[str] | None = None) -> ToolResult:
    """Run a tool call; a call that keeps failing with the same error (a model stuck in a loop) is stopped."""
    from .progress import state_fingerprint
    def attempt_key():
        payload = json.dumps([args, body], sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(payload.encode()).digest(), state_fingerprint(ctx.root, ctx.files_changed)
    if name in run.blocked and run.blocked[name] == attempt_key():
        return ToolResult(False, "This call failed three times on the same files. Change the arguments, fix the cause, or try a different tool.")
    # One reply generating calls in a loop (write images/gallery1.jpg ... gallery45.jpg, each refused): after the same
    # kind of failure 4 times in this turn, or 30 calls in one turn, the rest is skipped without running or tracing.
    turn_calls = run.turn_counts.get(run.turn_idx, 0) + 1
    run.turn_counts = {run.turn_idx: turn_calls}
    sig_hits = {k: v for k, v in run.turn_fail_sigs.items() if k[0] == run.turn_idx}
    if turn_calls > 30 or any(v >= 4 and k[1] == name for k, v in sig_hits.items()):
        return ToolResult(False, "Skipped: this reply repeated the same failing call (or made more than 30 calls); "
                                 "nothing more of it was run. Read the last error and do ONE different step.")
    # Media tools made in a loop (menu_card1.jpg ... menu_card27.jpg, each a new AI image taking seconds to minutes):
    # every call succeeds and has new arguments, so nothing else sees it. A page needs a handful; past the cap the
    # model is told to use what it has.
    if (name in PLAN_GATED and not run.todos and allowed is None
            and len(parts := request_steps(ctx.goal or "")) >= 3):
        # Seed the visible plan and execute the requested action in this turn.
        run.todos_auto = True
        run.todos = [{"content": c, "status": "in_progress" if i == 0 else "pending"} for i, c in enumerate(parts)]
        _emit(run, "todos", todos=run.todos)
    if name not in ("todo", "read_file", "list_dir", "search_code", "edit_file"):
        # The same call with only a number changing (menu_card1.jpg, menu_card2.jpg ... gallery45.jpg): a counting
        # loop of a weak model, whatever the tool. Six are allowed, then it is stopped.
        pattern = f"{name}:" + re.sub(r"\d+", "#", json.dumps(args, sort_keys=True, ensure_ascii=False, default=str)
                                      + (body or ""))  # all of it: page1..page10.html share their first lines
        if re.search(r"\d", json.dumps(args, ensure_ascii=False, default=str)):
            # Sorun 48: only calls that really differ count. The same build run again after each fix has a number in
            # it too, and was told it was "a counting loop".
            kinds = run.__dict__.setdefault("counted_calls", {}).setdefault(pattern, set())
            kinds.add(call_key(ctx, name, args, body))
            run.counted[pattern] = len(kinds)
            if run.counted[pattern] > 6:
                return ToolResult(False, f"Not run: {name} was already called 6 times with only a number changing "
                                         "(file1, file2, ...) and everything else the same - that is a counting loop. "
                                         "Reuse what you made and go on with the next step of the plan.")
    if (cap := MEDIA_CAP.get(name)) is not None:
        run.media_calls[name] = run.media_calls.get(name, 0) + 1
        if run.media_calls[name] > cap:
            return ToolResult(False, f"Not run: {name} was already used {cap} times in this task - that is enough. "
                                     "Reuse the images already made (the same picture may appear on several cards), "
                                     "and go on with the next step of the plan.")
    if name in ("run", "start"):
        # The exact command that already failed twice with the same error is not run a third time (a weak model sent
        # the same broken sqlite3 "..." line nine times): the result cannot change, only the route can.
        ckey = call_key(ctx, name, args, body)
        prev = run.outcomes.get(ckey)
        if prev and prev[1] >= 2 and prev[2] is False:
            hint = error_playbook(prev[3]) if prev[3] else ""
            return ToolResult(False, "Not run again: this exact command already failed "
                                     f"{prev[1]} times with the same error (shown above), and no file was changed since "
                                     "(another spelling of it is the same command; after an edit it runs normally). Change the route, not the "
                                     "flags: " + (hint or "another tool, a script file run with its interpreter, or "
                                     "check the assumption that failed."))
    if run.tools_off:  # no failure count closes the tools (user: no circuit breaker); only a pure repeat loop does
        return ToolResult(False, "Tools are closed for this task (the same failures kept coming back). Nothing was run. "
                                 "Write the answer now: what was done, the exact error that blocks the rest, and what "
                                 "the user can do (a missing program, a permission, another source).")
    if run.folder_snap and not run.folder_snap.done() and name not in READ_ONLY:
        try:  # the "before" picture must be complete before anything can change a file
            await asyncio.shield(run.folder_snap)
        except Exception:
            pass
    t = time.monotonic()
    waited0 = float(ctx.__dict__.get("approval_ms", 0.0))  # time the user took on approval cards (registry.gate)
    from ..verification import engine as verifier
    try:
        prep = await verifier.prepare(ctx, name, args, body)
    except Exception:  # noqa: BLE001 - no "before" picture: the verifier says what it could not check
        prep = None
    res = await _run_tool(run, ctx, name, args, body, allowed)
    if name == "use_skill" and res.ok:
        res = skill_tools_opened(run, res)
    # The Verification Engine: what the tool claims is checked against what really happened (file on disk, edit in
    # place, exit code, git state, picture / media opens, page report). A FAILED check makes the call a failure.
    res = await verifier.apply(ctx, name, args, body, res, prep)
    if name.startswith("browser_") or name == "web_screenshot":
        try:
            if where := await asyncio.to_thread(locate_page_error, res.output or "", ctx.root):
                res = ToolResult(res.ok, res.output + "\n\n" + where, res.data)
        except Exception:  # noqa: BLE001 - a hint only
            pass
    # The wait for the user's approval is not the tool's own time: counted in it, one make_doc read as 130 s of work
    # (2026-12-09). It is kept apart (perf approval_ms) and shown on the step.
    waited = float(ctx.__dict__.get("approval_ms", 0.0)) - waited0
    run.perf["approval_ms"] = run.perf.get("approval_ms", 0.0) + waited
    run.perf["tools"].append({"name": name, "ms": max(0.0, (time.monotonic() - t) * 1000 - waited), "ok": res.ok,
                              "sig": hashlib.sha1(call_key(ctx, name, args, body).encode()).hexdigest()[:12],
                              "t0": t, "t1": time.monotonic(),  # F4-8: when it ran, for the wall-clock tool time
                              **({"approval_ms": round(waited)} if waited >= 1 else {})})
    if waited >= 1 and isinstance(res.data, dict):
        res.data = {**res.data, "approval_wait_ms": round(waited)}
    # Different calls failing one after another (unzip a file that is not there, list, unzip again...) are a loop too:
    # the per-error count above never sees two equal errors. Make the model change the approach, then stop it.
    # Counted per model turn: ten write_file calls of one turn refused for the same mistake (photos written as text)
    # are one wrong idea, and pausing every tool for it left the model unable to use the right tool.
    ckey = call_key(ctx, name, args, body)
    # FINDINGS2 E3a (2026-12-11): every `run` that is not a plain read counts as a state change, and a state change
    # set every other command's repeat count back to 0. A batch of nine curl calls, run 13 times byte for byte, reset
    # one another each time, so "Not run again" never fired. What changes nothing does not reset the others: a call
    # that failed, or one that gave exactly the result it gave before (the same GET, the same restart output).
    _prev_own = run.outcomes.get(ckey)
    _same_again = name in ("run", "start") and bool(_prev_own) and _prev_own[0] == hashlib.sha1(
        re.sub(r"\d{2}:\d{2}:\d{2}|\b\d{9,}\b|process_id=\w+", "", res.output).encode()).hexdigest()
    if changes_state(name, args, body) and res.ok and not _same_again:
        # Something was changed since (a daemon restarted, a config edited): the same status poll giving the same
        # answer afterwards is news ("still not running"), not a loop - counted again from 1. A run polled `ruflo
        # task status` between restarts and `daemon stop` itself got "same result 4 times" and a debug turn.
        for k, v in list(run.outcomes.items()):
            if k != ckey:
                run.outcomes[k] = (v[0], 0, *v[2:])
        if name in ("edit_file", "write_file"):  # the same build after an edit is no counting loop (Sorun 48)
            for p in [p for p in run.counted if p.split(":", 1)[0] in ("run", "start") or is_browser_tool(p.split(":", 1)[0])]:
                run.counted.pop(p, None)
                run.__dict__.get("counted_calls", {}).pop(p, None)
    if name in ("run", "start", "browser_check", "web_screenshot", "edit_file", "read_file", "browser_snapshot"):
        # The same call giving the same result again and again (run create_db.php / read the .db, 15 times): each
        # one "succeeds", so no failure counter sees the loop. The third identical result is turned into a failure.
        digest = hashlib.sha1(re.sub(r"\d{2}:\d{2}:\d{2}|\b\d{9,}\b|process_id=\w+", "", res.output).encode()).hexdigest()
        prev = run.outcomes.get(ckey)
        count = prev[1] + 1 if prev and prev[0] == digest else 1
        run.outcomes[ckey] = (digest, count, res.ok, res.output[-1500:])
        if count >= 3:
            # A call that WORKED the same way again: "work out why the result is not what you expect" told evren
            # that its passing `python -m shop.cli` was wrong, and it re-read five files and re-ran it ten more times
            # hunting an error fixed long before. A working result is confirmed, not questioned.
            note = (f"This exact call has now worked {count} times with the same result: it is confirmed, and running "
                    "it again will show nothing new. If this output is what the step needs, the step is done - go on "
                    "with the next open item (or write the final answer); if something in it is still wrong, change "
                    "the code first." if res.ok else
                    f"This exact call has now given the same result {count} times: repeating it changes nothing. Work "
                    "out why the result is not what you expect (a script name run alone may only open the file - run "
                    "it with its interpreter, e.g. php create_db.php; a file may be written somewhere else; the error "
                    "may be in another file), say it in one line, then do something different.")
            res = ToolResult(res.ok, res.output + f"\n\n[App note] {note}",
                             # the command itself worked: a loop, not a failure - the final answer must not be held
                             # as "the last command failed" (a status poll repeated 6 times was)
                             {**(res.data or {}), "repeat_ok": True} if res.ok else res.data)
    if not res.ok:
        sig = (run.turn_idx, name, re.sub(r"[\w./\\-]+\.\w{1,5}\b|\d+", "#", res.output)[:160])
        run.turn_fail_sigs = {k: v for k, v in run.turn_fail_sigs.items() if k[0] == run.turn_idx}
        run.turn_fail_sigs[sig] = run.turn_fail_sigs.get(sig, 0) + 1
        res = recurring_error(run, name, args, body, res)
        res = hand_doc_script(run, name, args, body, res)
        res = edit_fail_note(run, name, args, res)
    bumped = False
    # Sorun 19 (2026-12-09): the app's own refusals (a repeat not run again, a skipped / refused call, a document
    # refused for a stand-in) are not the model failing a tool: they never count towards "you are stuck".
    app_refusal = not res.ok and bool(re.match(r"\s*(Not run again|Skipped|Refused|Not generated|Not written)",
                                               res.output or ""))
    if res.ok:
        run.fail_streak = 0
    elif app_refusal:
        pass
    elif run.fail_turn != run.turn_idx:
        run.fail_streak += 1
        run.fail_turn, bumped = run.turn_idx, True
    if bumped and run.fail_streak % STUCK_WARN == 0:
        res = ToolResult(False, res.output + f"\n\n[App note] {run.fail_streak} tool calls in a row failed: you are stuck. "
                         "Do not repeat or slightly vary the same step. Read the error text, say its cause in one "
                         "line, then take a DIFFERENT route: the exact paths list_dir showed, download with fetch_url "
                         "save=..., install or use the missing program, another source. Never overwrite a project "
                         f"file you could not read. If you do not know the cause, web_search the exact error line first.", res.data)
    # Reading tools are never switched off: without read_file a model "checked" a file by overwriting it.
    # Nor the tools every project needs: write_file switched off after three refused photo writes left a weak model
    # unable to write any file at all.
    if not res.ok and name not in ("run", "start", "read_file", "list_dir", "search_code", "read_document",
                                   "write_file", "edit_file", "todo"):
        # The same error on the same code (the content of the task's files is part of the key): fix -> check again
        # -> still an error is debugging, and switching the checking tool off after 3 rounds of it stopped the fix.
        raw_out = res.output.split("\n\n[App note]", 1)[0]  # the tool's own error, without the app's notes
        attempt = attempt_key()
        key = (name, attempt, raw_out[:200])
        run.failures[key] = run.failures.get(key, 0) + 1
        if run.failures[key] >= 3:
            run.blocked[name] = attempt
            res = ToolResult(False, res.output + "\nThis call failed three times. Use the error above to change the arguments or fix the cause.", res.data)
    return res


def _merge_team_calls(calls: list[dict]) -> list[dict]:
    """Models often send each team part as its own parallel 'team' call: run them as one team instead."""
    teams = [c for c in calls if c["name"] == "team" and isinstance(c.get("arguments"), dict)]
    if len(teams) < 2:
        return calls
    members = []
    for c in teams:
        a = c["arguments"]
        members += a["members"] if isinstance(a.get("members"), list) else [a] if a.get("task") else []
    first = teams[0]
    return [({**c, "arguments": {"members": members}} if c is first else {**c, "merged": True}) if c in teams else c
            for c in calls]


# Tools that need the internet (a browser / fetch on localhost does not: see _needs_net)
NET_TOOLS = {"web_search", "research", "places", "my_location", "stock_photo", "generate_image", "generate_video",
             "animate_image", "mcp_search", "text_to_speech", "ask_model"}
URL_TOOLS = {"fetch_url", "browser_navigate", "web_screenshot"}
LOCAL_URL = re.compile(r"^(?:https?://)?(?:localhost|127\.|0\.0\.0\.0|\[::1\]|[\w.-]+\.(?:localhost|test)\b)|^file:", re.I)


def _needs_net(name: str, args: dict) -> bool:
    if name in NET_TOOLS:
        return True
    if name in URL_TOOLS:
        url = str(args.get("url") or args.get("href") or "")
        return bool(url) and not LOCAL_URL.search(url.strip())
    return False


async def _hold_offline(run: Run) -> bool:
    """This computer is offline: wait (a live step, the user can stop the task) until it is back. True when back."""
    from .. import netwatch
    sid = _step(run, "retry", "offline", "running", "", data={"attempt": 1, "until_online": True})
    t0 = time.monotonic()
    back = await netwatch.wait_online(run.cancel)
    _step(run, "retry", "offline", "done", "", step_id=sid,
          data={"attempt": 1, "until_online": True, "seconds": int(time.monotonic() - t0)})
    return back


async def _run_tool(run: Run, ctx: ToolContext, name: str, args: dict, body: str,
                    allowed: set[str] | None = None) -> ToolResult:
    """Runs one tool call. A call that needs the internet while this computer is offline waits for the connection
    instead of failing: a failed web search used to go into the model's history as "nothing found" and the repeat
    guard then refused the same search once the connection was back."""
    from .. import netwatch
    net = _needs_net(name, args)
    if net and not netwatch.is_online() and not await _hold_offline(run):
        return ToolResult(False, "Not run: this computer is offline and the task was stopped.")
    res = await _run_tool_once(run, ctx, name, args, body, allowed)
    if name == "todo":
        # todo is the live list, not a step, so its calls were missing from the trace: a factory run ended at 2/8
        # ticked with "all 8 stages done" in the answer and three failed todo calls nobody could see.
        log = run.__dict__.setdefault("todo_log", [])
        if len(log) < 60:
            log.append({"t": round(time.time(), 3), "args": {k: str(v)[:120] for k, v in (args or {}).items()},
                        "body": str(body or "")[:300], "ok": res.ok, "out": str(res.output or "")[:200]})
        if res.ok:
            browser_proof_on_tick(run, len(ctx.files_changed))
    from .task_record import sending
    if net and not res.ok and not sending(name, args) and netwatch.looks_like_network(res.output) and not await netwatch.check_now():
        run.seen.discard(f"{name}:{json.dumps(args, sort_keys=True, ensure_ascii=False)}:{(body or '').strip()}"
                         f"@{getattr(run, 'ctx_epoch', 0)}")
        if await _hold_offline(run):
            res = await _run_tool_once(run, ctx, name, args, body, allowed)
    return res


def mcp_route(name: str, args: dict, body: str):
    """An MCP server's tool called by its own name ("github/search_repositories", "github__search_repositories",
    "github.search_repositories") instead of through mcp: the app answered "Unknown tool", the model concluded the
    GitHub tools were off and fell back to web searches. Routed to mcp when that server is connected."""
    m = re.fullmatch(r"([\w-]+?)(?:/|__|\.|:)([\w.-]+)", name or "")
    if not m:
        return None
    try:
        from .. import mcp_client
        servers = set(mcp_client.servers_cfg() or {})
    except Exception:  # noqa: BLE001
        return None
    server = next((s for s in servers if s.lower() == m.group(1).lower()), None)
    if not server:
        return None
    inner = {k: v for k, v in (args or {}).items() if k != "_raw"}
    arguments = body.strip() if body and body.strip().startswith("{") else json.dumps(inner, ensure_ascii=False)
    return "mcp", {"server": server, "tool": m.group(2), "arguments": arguments}, ""


def _query_words(q: str) -> frozenset:
    return frozenset(w for w in re.findall(r"\w+", q.lower()) if len(w) > 1 or w.isdigit())


def near_duplicate_search(run, query: str) -> str | None:
    """The third search that is only a reshuffle of earlier ones ("AI IQ 300 GitHub", "AI IQ 300 model GitHub",
    "GitHub AI IQ 300 model repository"...: seven in a row, the same results each time) is not sent: the model gets
    told to change the route. Word sets overlapping 60 % or more count as the same search."""
    words = _query_words(query)
    if not words:
        return None
    same = sum(1 for w in run.queries if len(words & w) / len(words | w) >= 0.6)
    run.queries.append(words)
    if same < 2:
        return None
    hint = ""
    if "github" in words or "repo" in words or "repository" in words:
        hint = (" For GitHub use the GitHub route instead: `gh search repos \"<name>\" --limit 10`, `gh repo view "
                "<owner>/<repo>`, or fetch_url https://api.github.com/search/repositories?q=<name> (skill github).")
    return ("Not searched: this is the same search as earlier ones with the words reshuffled, and those found nothing "
            "new. Change the route (another source, a site's own search or API, a different angle) or answer with what "
            "the results above show and say what could not be found." + hint)


PATH_ALIASES = ("file_path", "filepath", "filePath", "file_name", "filename", "fileName", "file", "target_file",
                "output_path", "output", "out", "dest", "destination")


def path_alias(name: str, args: dict) -> dict:
    """A tool that takes `path` called with another name for it (write_file file_path=..., filename=...): the call
    failed with "Missing required argument 'path'" while the step title already showed the file (nemotron)."""
    spec = TOOLS.get(name)
    if not spec or "path" not in spec.params or str(args.get("path") or "").strip():
        return args
    for k in PATH_ALIASES:
        if k not in spec.params and isinstance(args.get(k), str) and args[k].strip():
            out = {kk: vv for kk, vv in args.items() if kk != k}
            out["path"] = args[k].strip()
            return out
    return args


# Tools whose body is JSON by design (a list, a timeline, an MCP tool's own arguments): never split into arguments.
JSON_BODY_TOOLS = {"mcp", "google", "todo", "team", "edit_video", "browser_batch", "save_catalog", "browser_form",
                   "write_file", "make_doc"}


def _json_body_args(name: str, args: dict, body: str) -> tuple[dict, str]:
    """<tool name="wsl_env" action="db">{"name": "shop"}</tool>: the arguments written as a JSON object in the body.
    The tool got an empty name, refused "letters, digits and _ only" and the model renamed the database four times
    (nemotron, live). Lifted only when every key is one of the tool's own arguments."""
    spec = TOOLS.get(name)
    s = (body or "").strip()
    if not spec or name in JSON_BODY_TOOLS or not s.startswith("{") or not s.endswith("}") or not spec.params:
        return args, body
    try:
        obj = json.loads(s)
    except ValueError:
        return args, body
    if not isinstance(obj, dict) or not obj or not set(obj) <= set(spec.params) or set(obj) == {spec.main}:
        return args, body
    lifted = {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v)
              for k, v in obj.items() if v is not None}
    main = lifted.pop(spec.main, "") if spec.main else ""
    return {**lifted, **args}, main


def _unwrap_args(name: str, args: dict, body: str) -> tuple[dict, str]:
    """A call whose body is '<arguments>{"owner": ..}</arguments>' (nemotron, every GitHub call in a row): the wrapper
    goes. A JSON object inside becomes the tool's arguments, except for mcp / google, whose body is that JSON. Values
    that are only the wrapper's opening tag (fetch_url url="<arguments>") are dropped."""
    from ..tools.agent_tools import unwrap_arg
    spec = TOOLS.get(name)
    if (spec and not (body or "").strip() and isinstance(args.get("body"), str) and args["body"].strip()
            and "body" not in (spec.params or {})):
        # A native call that named the tool's text "body" ({"action": "run", "body": "mysql ..."}): the tool saw no
        # body and refused "needs the bash command as the body" (Nemotron 3.5 30B, wsl_env, live).
        args = dict(args)
        body = args.pop("body")
    args, body = _json_body_args(name, args, body)
    inner = unwrap_arg(body or "")
    if inner is body or not isinstance(inner, str):
        return args, body
    args = {k: v for k, v in args.items() if not re.fullmatch(r"\s*</?(arguments?|parameters?|args?)\b[^>]*>?\s*", str(v))}
    from .continuity import TINY_ARGS
    if name in TINY_ARGS and inner.startswith("{"):  # short-argument tools only: a file body stays a file body
        try:
            obj = json.loads(inner)
        except ValueError:
            obj = None
        if isinstance(obj, dict):
            return {**{k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict))
                       else str(v) for k, v in obj.items()}, **args}, ""
    return args, inner


async def _run_tool_once(run: Run, ctx: ToolContext, name: str, args: dict, body: str,
                         allowed: set[str] | None = None) -> ToolResult:
    from ..tools import pw_bridge
    if routed := pw_bridge.alias(name, args, body):  # browser_key / browser_wait ... -> Playwright MCP's own tool
        name, args, body = routed
    if name not in TOOLS and (routed := mcp_route(name, args, body)):
        name, args, body = routed
    if name not in TOOLS:
        return ToolResult(False, f"Unknown tool '{name}'. Available: {', '.join(TOOLS)}")
    args = path_alias(name, args)
    if allowed is not None and name not in allowed and not run.restricted:
        # The model knows the tool from the capability map and called it before opening its group: open the group
        # and run the call, instead of an error that made it give up ("I have no text-to-speech tool"). A skill's
        # tools: list only narrows what is offered, so a tool outside it runs too (permissions still apply).
        run.unlocked |= {g for g, names in GROUP_TOOLS.items() if name in names}
        allowed = None
    if allowed is not None and name not in allowed:
        if run.soft_gate:
            return ToolResult(False, f"Tool '{name}' is not open yet: this request looked like a question. If the user "
                                     "really asks for work (files, commands, a fix), call need_tools groups=\"files\" "
                                     "first and then this tool; otherwise answer in chat.")
        return ToolResult(False, f"Tool '{name}' is not available for this request (the user asked a question; "
                                 "answer in chat, and only change files when asked).")
    if "_raw" in args:
        return ToolResult(False, "Invalid JSON arguments for this tool call. Send a valid JSON object.")
    args, body = _unwrap_args(name, args, body)
    from ..tools.registry import invalid_call
    if issue := invalid_call(name, args, body):
        return ToolResult(False, issue)
    if name in ("run", "start") and (note := root_scan_note(run, str(args.get("command") or body or ""))):
        return ToolResult(False, note)
    # The same read-only call twice in one task (a model looping over the same page) is answered from memory.
    key = f"{name}:{json.dumps(args, sort_keys=True, ensure_ascii=False)}:{body.strip()}"
    # Only while the earlier result is still whole in the conversation: once results were shortened (ctx_epoch), the
    # same call is the model getting back what it lost, not a loop (it was refused and re-read style.css forever).
    seen_key = f"{key}@{getattr(run, 'ctx_epoch', 0)}"
    if name in REPEAT_GUARD and seen_key in run.seen:
        run.repeats += 1
        return ToolResult(True, "You already ran this exact call in this task; its result is above. Do not repeat it: "
                                "use what you have, try a different source, or give the answer now.", {"changed": False})
    if name in ("web_search", "research") and (msg := near_duplicate_search(run, str(args.get("query") or body or ""))):
        run.repeats += 1
        return ToolResult(False, msg)
    fs_key = None
    if name in ("list_dir", "read_file"):
        # Observe the actual target also when an editor or another program changed it outside the task.
        fs_key = f"{key}#{run.fs_epoch}@{getattr(run, 'ctx_epoch', 0)}"
        from ..tools.registry import _path
        try:
            st = _path(ctx, args.get("path") or ".").stat()
            fs_key += f":{st.st_mtime_ns}:{st.st_ctime_ns}:{st.st_size}:{st.st_ino}"
        except (OSError, ValueError):
            fs_key = None
        if name == "read_file":
            epoch = getattr(run, "ctx_epoch", 0)
            if getattr(ctx, "read_epoch", None) != epoch:
                ctx.read_epoch, ctx.read_snapshots = epoch, {}
            if str(args.get("full", "")).lower() in ("1", "true", "yes"):
                fs_key = None
            elif fs_key is not None and fs_key in run.seen:
                return ToolResult(False, f"{args.get('path', body)} unchanged. read_file full=true to expand.",
                                  {"cached_read": True})
        if fs_key is not None and fs_key in run.seen:
            return ToolResult(False, "Same call as before and nothing was written or run since, so the result is the same "
                                     "as above. Use the exact paths that result showed (they are from the working "
                                     "folder), or do the next step (write, run, start) now.")
    elif name in ("write_file", "edit_file", "delete_file", "run", "start", "stop", "mcp", "google", "make_doc",
                  "edit_video", "fetch_url"):  # fetch_url / google can save a download
        run.fs_epoch += 1
    if name == "need_tools":  # opens tool groups for the next turns (no trace step: it is bookkeeping)
        raw_groups = args.get("groups") or body or ""
        if isinstance(raw_groups, list):
            wanted = raw_groups
        else:
            raw_groups = str(raw_groups).strip()
            try:
                wanted = json.loads(raw_groups) if raw_groups.startswith("[") else raw_groups.split(",")
            except json.JSONDecodeError:
                wanted = raw_groups.split(",")
        groups = {str(g).strip().lower() for g in wanted}
        registered = set(TOOLS)
        available = ctx.tool_groups if ctx.tool_groups is not None else {
            g: names & registered for g, names in GROUP_TOOLS.items() if names & registered}
        ok = groups & available.keys()
        if run.soft_gate and (groups & {"files", "work", "all", "code", "run"} or ok):
            # The model decided this "question" is real work: every tool comes back from the next turn on.
            run.soft_gate, run.gate_lifted = False, True
            run.unlocked |= ok
            return ToolResult(True, "All work tools (write_file, edit_file, run, start, ...) are available from your next "
                                    "step" + (f", plus {', '.join(sorted(ok))}" if ok else "") + ". Go on with the work.")
        if not ok and groups & {"files", "work", "all", "code", "run"}:
            # the work tools are already offered (no read-only limit): nothing to open, not an error
            return ToolResult(True, "The work tools (write_file, edit_file, run, start, ...) are already available: "
                                    "go on with the work.")
        if not ok:
            return ToolResult(False, f"Unknown or unavailable group. Choose from: {', '.join(available)}, files.")
        run.unlocked |= ok
        names = sorted(set().union(*(available[g] for g in ok)))
        return ToolResult(True, f"Opened {', '.join(sorted(ok))}: {', '.join(names)} can be called from now on.")
    if name == "todo":  # shown as the live task list, not as a trace step
        spec = dict(args)
        if "arguments" in spec:
            return ToolResult(False, "Invalid todo arguments. Send items, done, start, add or advance directly.")
        if isinstance(body, str) and body.strip().startswith("{"):
            try:
                spec.update(json.loads(body))
            except ValueError:
                pass
        elif isinstance(body, str) and re.match(r"^\s*(?:advance|done|start|add)\s*[=:]", body, re.I):
            # <tool name="todo">advance=true</tool>: the short update written as the body
            spec.update({k.lower(): v.strip().strip("\"'") for k, v in
                         re.findall(r"(advance|done|start|add)\s*[=:]\s*(\[[^\]]*\]|\"[^\"]*\"|'[^']*'|[^\s,;]+)", body, re.I)})
            if isinstance(spec.get("add"), str) and spec["add"].startswith("["):
                try:
                    spec["add"] = json.loads(spec["add"])
                except ValueError:
                    spec["add"] = [spec["add"].strip("[]")]
            body = ""
        ticked = bool(re.search(r"[1-9]", str(spec.get("done", ""))) or re.search(r"[1-9]", str(spec.get("start", "")))
                      or str(spec.get("advance", "")).strip().lower() in ("true", "1", "yes"))
        if run.todo_closed and not ticked:
            # The model kept calling todo without changing anything: the list is the app's from here on. A real
            # tick (done / advance / start) is still applied (plan 36, 2026-12-09): refusing it left the list at
            # "1/5" while the work went on, and the model redid finished steps.
            return ToolResult(True, "The to-do list is closed for this task (it is updated by the app now). Do not call "
                              "todo again: do the next real step with the other tools, or write the final answer.")
        before = json.dumps(run.todos, ensure_ascii=False)
        body = todo_intent(spec, body, run.todos)
        # Native calls send every field, empty ones too (advance=false, done=[], start=0, add=[] beside a new list):
        # those keys used to make the call a "short update", so the new list was dropped and an item called "[]"
        # appeared (nemotron: "the todo list seems to be getting reset"). Only fields that say something count.
        for k in ("advance", "done", "start", "add"):
            v = str(spec.get(k, "")).strip().lower()
            if k in spec and (v in ("", "[]", "none", "null", "false", "0", "no")
                              or (k == "start" and not re.search(r"[1-9]", v))):
                spec.pop(k)
        from ..tools.agent_tools import loose_json
        try:
            listed = loose_json(body) if isinstance(body, str) and body.strip() else None
        except ValueError:
            listed = None
        if isinstance(listed, dict):
            listed = listed.get("items") or listed.get("todos")
        if listed:  # a whole list: a new plan, never patched by the other fields of the same call
            for k in ("advance", "done", "start", "add"):
                spec.pop(k, None)
        elif isinstance(body, str) and re.fullmatch(r"\s*(?:\[\s*\]|null|none)?\s*", body, re.I):
            body = ""
        if run.todos and not body.strip() and not ({"advance", "done", "start", "add"} & spec.keys()):
            # Nothing to change: the list as it is, instead of "The list is empty" (the model then believed its
            # list was gone and retyped it again and again).
            from .continuity import todo_board
            return todo_noop(run, f"No change. The to-do list as the app keeps it: {todo_board(run)}. Tick an "
                             "item with done=[its number] or advance=true; do not retype the list.")
        if run.auto_ticked and str(spec.get("advance", "")).lower() in ("true", "1", "yes"):
            # The app already ticked the item the model just finished (a command / file named it): its "advance"
            # means that one, so it must not finish the next item too (step 2 showed done before it started).
            spec.pop("advance")
            if not ({"done", "start", "add"} & spec.keys()):
                spec["add"] = []  # still a short update: the list stays as the app moved it
        run.auto_ticked = 0
        if (not run.todos and {"advance", "done", "start"} & spec.keys() and not spec.get("items")
                and not (isinstance(body, str) and body.strip())):
            # ticking a list that does not exist: "The list is empty" made a model resend done=[1,2] turn after turn
            return ToolResult(True, "There is no to-do list in this task, so there is nothing to tick. Do not call "
                              "todo again: go on with the work; when it is finished and its checks pass, give the "
                              "final answer (name a failure only if a tool result showed one).")
        if listed and getattr(run, "factory", False) and run.todos and isinstance(listed, list):
            # App Factory: the eight stages are the list. A model that retyped them in its own words made a second
            # copy under the first stage (9 items, the stage board out of step; nemotron 550B, live). Its list only
            # says how far it got: the leading finished items tick the same number of stages.
            from ..tools.agent_tools import STATUS_ALIASES
            if len(listed) != len(run.todos):
                return todo_noop(run, "App Factory already has a fixed stage list. Update it by stage number "
                                 "with done=[number], or use advance=true for the current stage.")
            st = [STATUS_ALIASES.get(str((x or {}).get("status", "") if isinstance(x, dict) else "").lower(),
                                     str((x or {}).get("status", "") if isinstance(x, dict) else "").lower())
                  for x in listed]
            n = next((i for i, s in enumerate(st) if s != "completed"), len(st))
            spec = {"done": list(range(1, min(n, len(run.todos)) + 1))} if n else {}
            if n < len(run.todos):
                spec["start"] = n + 1
            spec = spec or {"add": []}
            body = ""
        if getattr(run, "factory", False) and run.todos and spec.get("add"):
            return todo_noop(run, "App Factory keeps its stage list fixed. Do the extra work within the "
                             "current stage, then update it with advance=true or done=[number].")
        if (patched := todo_patch(run.todos, spec)) is not None:  # advance / done / start / add: no retyped list
            body = json.dumps(patched, ensure_ascii=False)
        res = await TOOLS[name].fn(ctx, args, body)
        if res.ok:
            todos = [dict(t) for t in res.data["todos"]]
            submitted_statuses = [item["status"] for item in todos]
            previous = {t["content"].strip().casefold(): t for t in run.todos}
            for item in todos:
                old = previous.get(item["content"].strip().casefold(), {})
                if "stage" in old:
                    item["stage"] = old["stage"]
                requirements = ("paths", "check", "kind", "expected_text", "browser_url")
                for key in requirements:
                    if key in old:
                        item.setdefault(key, old[key])
                if all(item.get(k) == old.get(k) for k in requirements):
                    item.update({k: old[k] for k in ("verify", "verified_at", "proof", "lasting", "proof_paths",
                                                    "document_paths", "command_check", "failed_check") if k in old})
                    if old.get("status") == "completed":
                        item["status"] = "completed"
                elif old:
                    item["status"] = "pending"
            # A new list in the middle of a task (the next phase) used to replace the old one: its items vanished and
            # the total was unclear. Items of the earlier list the new one does not repeat stay at the top (in
            # progress ones count as done: the model moved on), the new items follow.
            import difflib
            if run.todos_auto:
                # The app's stand-in list (from the request / the written plan) gives way to the model's own list:
                # merging the two showed the same steps twice in two languages.
                run.todos_auto = False
            elif run.todos:
                norm =lambda c: re.sub(r"\W+", " ", c.lower()).strip()  # noqa: E731
                new_keys = [norm(t["content"]) for t in todos]

                def repeated(c: str) -> bool:  # the same item, perhaps reworded a little
                    k = norm(c)
                    kw = set(k.split())
                    return any(k == n or k in n or n in k or difflib.SequenceMatcher(None, k, n).ratio() >= 0.8
                               or (kw and len(kw & set(n.split())) / len(kw | set(n.split())) >= 0.5)
                               for n in new_keys)
                kept = [dict(t) for t in run.todos if not repeated(t["content"])]
                if any(t["status"] in ("in_progress", "completed") for t in todos):
                    # The model moved on to its new list: an older item still "in progress" no longer is. Left as it
                    # was, it stayed the one item in progress and the model's own was pushed back to pending, so
                    # "Next:" kept naming the old item (big test 2026-12-08, B22). It waits; the checks still decide
                    # whether its work was done.
                    for t in kept:
                        if t["status"] == "in_progress":
                            t["status"] = "pending"
                if kept:
                    todos = (kept + todos)[:40]
            # One item in progress at a time, the first open one the model marked; the others wait.
            first = next((i for i, t in enumerate(todos) if t["status"] == "in_progress"), None)
            for i, t in enumerate(todos):
                if t["status"] == "in_progress" and i != first:
                    t["status"] = "pending"
            if first is None and any(t["status"] == "completed" for t in todos):
                nxt = next((t for t in todos if t["status"] == "pending"), None)
                if nxt:
                    nxt["status"] = "in_progress"
            # What this call claims finished, and how much real work was done by then: if the file that should
            # deliver it is cut off before anything else finishes, the claim is taken back (see _salvage).
            was_done = {t["content"] for t in run.todos if t.get("status") == "completed"}
            run.todo_claims = {"items": [t["content"] for t in todos if t["status"] == "completed"
                                         and t["content"] not in was_done], "work": work_done(run)}
            run.todos = todos
            reconcile_written(run, len(ctx.files_changed))
            _reconcile_inventory(run, len(ctx.files_changed))
            reconcile_documents(run, ctx, len(ctx.files_changed))
            _emit(run, "todos", todos=run.todos)
            res.data["todos"] = run.todos
            if [item["status"] for item in run.todos] != submitted_statuses:
                done = sum(item["status"] == "completed" for item in run.todos)
                remaining = next((item["content"] for item in run.todos if item["status"] == "in_progress"),
                                 next((item["content"] for item in run.todos if item["status"] != "completed"), ""))
                next_step = f"Next: {remaining}. Keep going." if remaining else "All items are completed: give the final answer."
                res.output = f"To-do list updated ({done}/{len(run.todos)} completed). {next_step}"
            if json.dumps(run.todos, ensure_ascii=False) == before:
                if ticked:
                    # Plan 36: ticking an item the app had already ticked is the model agreeing, not a loop - it never
                    # counts towards closing the list
                    return res
                return todo_noop(run, res.output)
            run.todo_noops = 0
        return res
    # a label is plain text: "Bilgisayar Donanım Raporu</h1>" was shown as the step's title
    first_line = next((t for t in (re.sub(r"<[^>]*>?", " ", ln).strip() for ln in body.strip().splitlines()[:8]) if t),
                      "")[:120] if body.strip() else ""
    # call syntax is never a title: 'query="konu"' -> konu, a stray </tool or {"query": ...} -> its words
    if re.fullmatch(r'\s*(?:[a-zA-Z_]\w{0,20}\s*=\s*(["\'])[^"\']*\1\s*,?\s*)+', first_line):  # only pairs, not a
        first_line = re.sub(r'\b[a-zA-Z_]\w{0,20}\s*=\s*(["\'])(.*?)\1', r"\2", first_line)  # command's --x="y"
    first_line = re.sub(r'[{}\[\]]|"\w+"\s*:\s*|</?\w*$', " ", first_line) if re.match(r'\s*[{\[]\s*"\w+"\s*:', first_line) \
        else first_line
    first_line = re.sub(r"\s+", " ", first_line).strip(" \"',")
    argv = args.get("argv") if isinstance(args.get("argv"), list) else None
    words = next((str(args[k]) for k in ("query", "q", "topic", "command") if isinstance(args.get(k), str) and args[k].strip()), "")
    if words:
        words = re.sub(r'^\s*(?:query|q)\s*[=:]\s*(["\']?)(.*?)\1\s*$', r"\2", words.strip().splitlines()[0])[:120]
    label = args.get("path") or args.get("url") or args.get("id") or first_line or words or \
        (" ".join(map(str, argv))[:120] if argv else name)
    if name == "team":  # never the raw JSON of the members
        from .team import parse_members
        label = " · ".join(str(m.get("title") or "?")[:40] for m in parse_members(body.strip() or args.get("members"))
                           if isinstance(m, dict))[:160] or name
    elif name == "mcp":
        label = f"{args.get('server', '?')}/{args.get('tool', '?')}"
    elif name == "google":  # "GET gmail/v1/users/me/messages" - the API and path, not the whole long URL
        u = re.sub(r"^https://(?:www\.)?", "", str(args.get("url") or "")).replace(".googleapis.com", "")
        label = f"{str(args.get('method') or 'GET').upper()} {u.split('?')[0][:110]}"
    elif name == "save_catalog":
        label = f"{args.get('kind', 'skills')}/{args.get('name') or ''}".rstrip("/")
    elif name == "web_screenshot":
        label = args.get("url") or first_line or name
        if label.lower().startswith("file:"):  # a local page: its name, not the user's full folder path
            label = re.sub(r"^.*[\\/]", "", label.split("?")[0]) or label
    elif is_browser_tool(name):
        label = _browser_label(name, args, body)
    kind = TOOL_TITLES.get(name) or ("browser" if is_browser_tool(name) else name)
    from ..tools.web_tools import DOWNLOAD_STEP, download_request
    downloading = name == "fetch_url" and download_request(args, body)
    sid = _step(run, kind, label, "running", data={"tool": name, **({"downloading": True} if downloading else {}), "args": {} if name == "team" else args,
                                                   # the command shown while it runs (its progress bar finds its process by it)
                                                   **({"command": redact(body)[:6000]} if name in ("run", "start") and body else {}),
                                                   # a check of a background job: its bar shows under this step
                                                   **({"process_id": str(args.get("id") or body or "").strip()[:40]}
                                                      if name == "process" and (args.get("id") or body) else {})})
    ctx.step_id = sid
    try:
        from ..tools.shell_tools import CALL_SCOPE
        from .task_record import invoke
        scope_token = CALL_SCOPE.set(allowed)
        token = DOWNLOAD_STEP.set(sid if downloading else None)
        try:
            res = await invoke(run, ctx, name, args, body, TOOLS[name].fn)
        finally:
            DOWNLOAD_STEP.reset(token)
            CALL_SCOPE.reset(scope_token)
    except PermissionError as e:
        res = ToolResult(False, f"DENIED: {e}")
    except KeyError as e:
        # a missing argument, or a value of another shape than the tool expects (an object where a list goes:
        # "Missing required argument: 0" alone sent a model guessing)
        res = ToolResult(False, f"Missing required argument {e}, or a value has the wrong shape (e.g. an object "
                                f"where a list is expected). Check the tool's description of each field.")
    except Exception as e:  # tool bugs are reported back to the model
        res = ToolResult(False, f"{type(e).__name__}: {e}")
    if name in REPEAT_GUARD and res.ok:
        run.seen.add(seen_key)
    if fs_key is not None and res.ok:
        run.seen.add(fs_key)
    res.output = redact(res.output)  # stored API keys never reach the model or the trace
    if name in ("run", "start") and (url := OPENS_URL.search(f"{body}\n{args.get('argv') or ''}")):
        # Exit code 0 here only means a browser window opened: the model used to report this as "downloaded and
        # installed". Say plainly what really happened.
        res.output += (f"\n[App note: this only opened {url.group(1)} in the user's own web browser. Nothing was "
                       "downloaded, installed or checked by it. Download with Invoke-WebRequest -OutFile / curl.exe -o "
                       "or install with a package manager, and never claim otherwise.]")
    if name == "ask_model" and res.data.get("model"):
        label = res.data["model"]
    if name == "remember" and res.data.get("scope"):
        label = res.data["scope"]
    if not res.ok and name in ("write_file", "edit_file"):
        # What the model really sent goes into the trace (argument names and the start of the text): the benchmark
        # found 98 refused file calls whose cause could not be read afterwards.
        res.data = {**res.data, "received": {"keys": sorted(args), "chars": len(body or ""),
                                             "body": redact(body or "")[:300]}}
    detail = (body or res.output) if name == "write_file" and res.ok else res.output if name == "write_file" else res.data.get("diff") or res.output if name == "edit_file" else res.output
    if downloading and not res.ok:
        res.data["download_failed"] = True
    _step(run, kind, label, "done" if res.ok else "error", detail,
          data={"tool": name, "args": {} if name == "team" else args, **res.data, "output": res.output[:4000],
                **({"command": redact(body)[:6000]} if name in ("run", "start") and body else {})}, step_id=sid)
    return res


# The user asks for something to be run or measured (not only written): printed code is not an answer.
# A run that only looks (status, list, logs, version, existence checks, reading a file) changes nothing.
READ_RUN = re.compile(r"^\s*(?:start-sleep[^;]*;\s*|sleep\s+\d+\s*[;&]+\s*)?(?:get-content|gc|type|cat|more|less|head|tail|"
                      r"ls|dir|gci|get-childitem|get-item|test-path|resolve-path|select-string|sls|grep|rg|findstr|echo|"
                      r"write-output|start-sleep|sleep|timeout(?:\.exe)?\s+/t|get-command|gcm|where(?:\.exe)?|which|get-process|get-service|tasklist|netstat|"
                      r"git\s+(?:status|log|diff|show|branch)|[\w.@/-]+(?:\s+[\w-]+)?\s+(?:status|list|ls|show|info|"
                      r"--version|-v|-V|--help|-h|help|logs?|get|doctor)\b(?!\s*\S*\s*(?:--fix|--set)))", re.I)
STATE_TOOLS = {"write_file", "edit_file", "delete_file", "move_file", "start", "stop", "make_doc", "mcp_add",
               "browser_click", "browser_type", "browser_fill", "google"}


from .ledger import error_sig  # noqa: E402 - the same signature the chat ledger stores for earlier tasks


def edit_fail_note(run: Run, name: str, args: dict, res: ToolResult) -> ToolResult:
    """F8 (benchmark 2026-12-10): 25 failed edits of two small files in one task. From the 4th failed edit of one file
    (and every 2nd after it) the way out is said plainly - one complete write_file of it. A direction, never a block or
    a step ceiling (no debug circuit breaker: the user's rule of 2026-11-18)."""
    if res.ok or name != "edit_file" or not (path := str((args or {}).get("path") or "").replace("\\", "/").strip()):
        return res
    fails = getattr(run, "edit_fail_count", None)
    if fails is None:
        fails = run.edit_fail_count = {}
    fails[path] = fails.get(path, 0) + 1
    if fails[path] >= 4 and fails[path] % 2 == 0:
        return ToolResult(False, res.output + f"\n\n[App note] {fails[path]} edits of {path} failed in this task. "
                          f"Stop editing it in pieces: read_file {path} once, then send the WHOLE corrected file with "
                          "ONE write_file call (keep every part that is right).", res.data)
    return res


def _second_opinion(run: Run) -> str:
    """Sorun 36: the same cause three times over. One bounded look by another model, when the user's pool has one and
    the budget allows it; a single local model gets the way out that needs nobody else."""
    if run.__dict__.get("second_opinion"):
        return "If this route fails too, stop trying variants: report what was measured and what blocks the step."
    run.__dict__["second_opinion"] = True
    used = getattr(run, "budget", None) or {}
    used = used if isinstance(used, dict) else {}
    offered = (getattr(run, "tool_offer", None) or {}).get("offered") or []
    if "ask_model" in offered and not (used.get("cap") and used.get("used", 0) > used["cap"] * 0.8):
        return ("You may get ONE second opinion for this: ask_model with the exact error and the lines it names (no "
                "keys or private data), asking only for the cause. Check its answer yourself before you use it.")
    return ("Use a different tool or a known working recipe for this step (a minimal example that runs, then the real "
            "file). If it is still blocked, report the results you have and the exact block.")


def recurring_error(run: Run, name: str, args: dict, body: str, res: ToolResult) -> ToolResult:
    """The same error coming back after changes ("fixed" three times, the same error each time) is a fix that does not
    reach the cause. Nothing is stopped or switched off for it (the user's rule: every error is shown and worked on,
    no circuit breaker); the model is told plainly that its fixes miss, what it already tried, and how to find the
    cause - from the 3rd time on, and again every 3 more. An error an earlier task of the chat also hit is named too."""
    sig = error_sig(res.output)
    if len(sig) < 8:
        return res
    e = run.err_sigs.setdefault(sig, {"n": 0, "tries": []})
    e["n"] += 1
    e["tries"].append(f"{name} {(body or json.dumps(args, ensure_ascii=False, default=str))[:90]}".strip())
    e["tries"] = e["tries"][-6:]
    notes = []
    if e["n"] == 1 and sig in run.prior_errs:
        notes.append(f"This same error also stopped task {run.prior_errs[sig]} of this chat: what was done then did not "
                     "remove it. Look for its cause first instead of repeating that fix.")
    target = str((res.data or {}).get("path") or (args or {}).get("path") or "")
    if e["n"] == 2 and target:
        # Y12: the same error in the same file a second time - one clear instruction instead of more general notes
        line = re.search(r"line (\d+)", res.output or "")
        notes.append(f"Same error in {target} again. read_file {target}"
                     + (f" lines={max(1, int(line.group(1)) - 5)}-{int(line.group(1)) + 5}" if line else "")
                     + ", fix exactly the line the error names with edit_file (old= copied from the file), "
                       "then run it once. Do not rewrite the whole file.")
    if e["n"] >= 3 and e["n"] % 3 == 0:
        tried = "\n".join(f"  - {t}" for t in e["tries"][:-1])
        notes.append(f"This error has come back {e['n']} times in this task, after your changes. Your fixes are not "
                     f"reaching its cause. Already tried:\n{tried}\nBefore the next change: read the whole error and "
                     "the exact file and line it names; say the root cause in one sentence; change THAT. If the cause is "
                     "unclear, search the exact error message (web_search) or add a check that prints the failing value. "
                     "Keep working on it - just not the same way.")
        if hint := error_playbook(res.output):
            notes.append(hint)
        notes.append(_second_opinion(run))
    if not notes:
        return res
    return ToolResult(False, res.output + "\n\n[App note] " + "\n".join(notes), res.data)


# Y11 (2026-12-09): a PDF / Word file built by hand with a script (fpdf, reportlab, python-docx, docx, pdfkit ...)
# instead of make_doc. Its Turkish letters fail on the core fonts and the model spends many turns on fonts.
DOC_SCRIPT = re.compile(r"\b(?:fpdf2?|FPDF|reportlab|canvas\.Canvas|SimpleDocTemplate|from\s+docx\b|import\s+docx\b|"
                        r"Document\(\)|pdfkit|weasyprint|xhtml2pdf|jsPDF|pdfmake|docx\.Document)\b")
FONT_ERROR = re.compile(r"FPDFUnicodeEncodingException|outside the range of characters supported by the font|"
                        r"'latin-?1' codec can't encode|UnicodeEncodeError.*(?:latin|cp125)|Undefined font|"
                        r"TTFError|Can't open file .*\.ttf|font.*not (?:found|registered)|"
                        r"Not a recognized TrueType font", re.I)


# A recursive walk of a whole drive (Get-ChildItem C:\ -Recurse, dir /s D:\, find / -name, where /r C:\): minutes of
# disk reading to find something the app already knows (P1-11, 2026-12-09: a model searched C:\ for a "make_doc"
# program while make_doc was a tool).
ROOT_SCAN = re.compile(
    r"(?:get-childitem|\bgci\b|\bls\b|\bdir\b)\b[^|;&\n]*?(?:(?:-path\s+)?['\"]?[a-z]:\\?['\"]?(?=\s|$)[^|;&\n]*-r(?:ecurse)?\b"
    r"|-r(?:ecurse)?\b[^|;&\n]*?\s['\"]?[a-z]:\\?['\"]?(?=\s|$))"
    r"|\bdir\b[^|;&\n]*?(?:/s\b[^|;&\n]*?\s[a-z]:\\?(?:[^\\\s]*[.*][^\\\s]*)?(?=\s|$)|\s[a-z]:\\?\s[^|;&\n]*?/s\b)"
    r"|\bwhere(?:\.exe)?\s+/r\s+[a-z]:\\?(?=\s|$)"
    r"|\bfind\s+/(?:\s|$)|\bfind\s+/mnt/[a-z]/?(?:\s|$)", re.I)


def root_scan_note(run: Run, command: str) -> str:
    """A whole-drive recursive search is refused once with better routes; the same command again runs (the user may
    really want it)."""
    if not command or not ROOT_SCAN.search(command):
        return ""
    seen = run.__dict__.setdefault("root_scans", set())
    key = re.sub(r"\s+", " ", command.strip().lower())
    if key in seen:
        return ""
    seen.add(key)
    return ("[App note] Not run: this searches a whole drive recursively, which takes minutes and reads every file. "
            "To find an app tool, read the capability map or call need_tools; to find a program, use `where name` / "
            "`Get-Command name` or software_info; to find files, search the project folder or a known folder (e.g. "
            "the user's Documents). If a whole-drive search is really what the user asked for, run the same command "
            "again and it will run.")


def skill_tools_opened(run: Run, res: ToolResult) -> ToolResult:
    """use_skill loaded a skill: the groups of the tools it lists open from the next turn on (P0-1). Without this the
    docs skill told the model to call make_doc while make_doc was not among the tools offered. A request that looked
    like a question is real work once the model loads a skill with work tools: the read-only limit is lifted, as
    need_tools does."""
    skill = catalog.skills().get(str((res.data or {}).get("skill") or ""))
    listed = catalog.uses(skill)
    if not listed:
        return res
    opened = groups_of(listed) - run.unlocked
    run.unlocked |= groups_of(listed)
    if run.soft_gate and listed - set(READ_ONLY):
        run.soft_gate, run.gate_lifted = False, True
    if not opened:
        return res
    names = sorted(set().union(*(GROUP_TOOLS[g] for g in opened)) & set(TOOLS))
    return ToolResult(True, res.output + f"\n\n[App note] Opened for this skill: {', '.join(names)} - call them "
                      "directly from your next step.", res.data)


def hand_doc_script(run: Run, name: str, args: dict, body: str, res: ToolResult) -> ToolResult:
    """The first failure of a hand-written PDF / DOCX script: one plain pointer to make_doc (it writes PDF / DOCX /
    PPTX / XLSX with full Turkish text and verifies the file), with the font cause named when it is a font error.
    Once per task, so it never turns into a loop of notes."""
    if name not in ("run", "start", "write_file") or run.__dict__.get("doc_script_noted"):
        return res
    code = (body or "") + "\n" + " ".join(str(v) for v in (args or {}).values())
    if not DOC_SCRIPT.search(code) and not DOC_SCRIPT.search(res.output or ""):
        return res
    run.__dict__["doc_script_noted"] = True
    run.unlocked |= groups_of({"make_doc"})  # the note names make_doc: it must be callable from the next turn (P0-2)
    font = bool(FONT_ERROR.search(res.output or ""))
    why = ("The error is a FONT error: the built-in PDF fonts (Helvetica / Arial core) have no Turkish letters "
           "(ç ğ ı İ ö ş ü). " if font else "")
    return ToolResult(False, res.output + "\n\n[App note] " + why + "Do not build PDF / Word files with a script: "
                      "write the content as HTML or Markdown and call make_doc path=<file.pdf|.docx> source=<that "
                      "file> - it embeds a Unicode font, keeps every Turkish letter and verifies the result. (Only "
                      "if you must keep the script: register a TTF with Turkish glyphs, e.g. DejaVuSans.ttf, with "
                      "add_font / pdfmetrics.registerFont and use it for every text.)", res.data)


def changes_state(name: str, args: dict | None, body: str) -> bool:
    if name in STATE_TOOLS:
        return name != "google" or str((args or {}).get("method") or "GET").upper() != "GET"
    if name == "run":
        cmd = (body or str((args or {}).get("command") or "") or " ".join(map(str, (args or {}).get("argv") or []))).strip()
        return bool(cmd) and not all(READ_RUN.match(part) for part in re.split(r"\s*(?:;|&&|\|\|)\s*", cmd) if part.strip())
    return False


RUN_ASK = re.compile(r"[çc]al[ıi][şs]t[ıi]r|\brun\b|execute|test\s*e[td]|dene\b|[öo]l[çc]|measure|benchmark|sonucu?\s*s[öo]yle",
                     re.I)


RUN_ASK = _extend(RUN_ASK, "run")


# "as Markdown / an .md file": the answer goes into a .md file, which opens in the editor (Monaco).
MD_WORDS = re.compile(r"markdown|\.md\b|\bmd\s*(dosya|olarak|format|file|çıktı)|\bmd\b\s*$", re.I)


OPENS_URL = re.compile(r"(?:Start-Process|\bstart\b|explorer(?:\.exe)?|\bopen\b|xdg-open|rundll32\s+url\.dll\S*)"
                       r"[\s\"',\[]+(?:-FilePath\s+)?[\"']?(https?://[^\s\"']+)", re.I)


async def _close_visible_browser(run: Run) -> None:
    """A visible browser window this task used is closed when the task ends (it used to stay open on the desktop).
    The profile keeps sign-ins; another task still using the window keeps it open. A hidden one is left to idle out."""
    from ..tools.browser import AGENT
    used = any(is_browser_tool((s.get("data") or {}).get("tool")) or s.get("kind") == "team" for s in run.steps)
    others = any(r is not run and any(is_browser_tool((s.get("data") or {}).get("tool")) for s in r.steps)
                 for r in RUNS.values())
    if used and AGENT.running() and not AGENT.headless and not others and not AGENT.lock.locked():
        try:
            await AGENT.close()
        except Exception:
            pass


def _readable(data: dict) -> str:
    """A tool's side note (policy decision, approval, background process, model error) as plain lines for the
    trace; the structured data stays in the step's data field, never shown as raw JSON."""
    op = data.get("op") or {}
    what = " ".join(str(x) for x in (op.get("tool"), op.get("path") or op.get("command") or op.get("url")) if x)
    lines = [
        what,
        data.get("command") and f"{data.get('shell') or ''} $ {data['command']}".strip(),
        data.get("category") and f"({data['category']})",
        data.get("action") and str(data["action"]).upper(),
        "; ".join(map(str, data.get("reasons") or [])),
        data.get("model") and f"{data['model']}: {data.get('error') or ''}".rstrip(": "),
    ]
    return "\n".join(l for l in lines if l)
