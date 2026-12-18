"""The system prompt of a task: rules, capabilities, tools, skills and agents to choose from, the chat's opened abilities, and @mentions.

Split out of orchestrator.py (round 2026-11-20); every name here is re-exported there."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .. import sessions, tokens, workspace
from ..config import load_settings
from ..llm import router
from ..tools.symbols import project_map
from ..tools.registry import tools_prompt
from ..tools.browser_tools import is_browser_tool
from . import catalog, ledger

# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from typing import TYPE_CHECKING
if TYPE_CHECKING:  # annotations only (runstate imports this module's neighbours)
    from .runstate import Run  # noqa: F401
from .prompts import HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, CHAT_NOTE, ABILITY_ASK, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, RULE_TOPICS, SCREENSHOT_RULE, ENV_SECTION, WORKDIR_LINE, rule_topics, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import plan_steps, request_steps, request_parts, error_playbook, NOT_FOUND, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, SMALL_TALK, ACTION, WORK, QUESTION, CORE_TOOLS, WEB_WORDS, GROUP_TOOLS, GROUPED, GROUP_WORDS, tool_groups, STRONG_BROWSER, BROWSER_WORDS, CODE_NOT_RUN, HOWTO, SHELL_FENCES, FENCE, CMD_START, fenced_commands, is_small_talk, FILE_NAME, CURRENT_INFO, needs_research, is_knowledge_question, ANNOUNCE, PROMISE, is_promise, is_announcement, FILE_CLAIM, ACTION_ECHO, CHANGE_REQUEST, CHANGE_CLAIM, FILE_EDIT_ASK, FILE_REF, DELIVER_VERB, DELIVERABLES, CLAIMED_FILE, _shown_files, tool_hint, missing_deliverables, FOREIGN_SCRIPT, TRANSLATE_HINT, LATIN_LANGS, CONTINUE_WORDS, wrong_language, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401
from .continuity import _short_desc  # noqa: F401


# What a chat has opened and used so far (tool groups, skills), kept in its record: the next task of the same chat
# starts with them, so the model does not spend a round trip opening the same group or loading the same skill again.
ABILITIES = "abilities.json"


ABILITY_TASKS = 6  # a group not used for this many tasks closes again (its definitions cost tokens every turn)


# KV plan 1.1 (2026-12-10): the line between the chat-wide part of the system prompt and the task context. A local
# server reuses its KV cache only for the prompt's unchanged START; the history comes after the system message, so a
# task context inside it (clock, file tree, ledger, memory, plan...) made the CPU read the whole history again at
# every new task. split_prompt cuts here: the chat-wide part stays the system message, the task context travels with
# the task's own request (see with_task_context).
TASK_SPLIT_MARK = "\x1e[task context]\x1e"
TASK_CONTEXT_HEAD = "[Context for this request - from the app, not from the user]"
# B3 (2026-12-10): sections after the split mark that stay the same for the whole chat (this computer, the user's
# rules, the environment without its clock). Split, they move to the end of the system message, so a new task re-reads
# ~420 fewer tokens; not split, the mark is dropped and the prompt is byte for byte as before. Memory notes stay in the
# task context: the app adds task events to them as they happen.
STABLE_MARK = "\x1d"
_STABLE_SPAN = re.compile("\x1d(.*?)\x1d(?:\n\n)?", re.S)
_CLOCK_SPAN = re.compile("\x1c(.*?)\x1c", re.S)


def stable(section: str) -> str:
    return STABLE_MARK + section + STABLE_MARK


def clocked(date: str) -> str:
    """The clock inside a stable section: kept in place when not split, moved to the task context when split."""
    return "\x1c" + date + "\x1c"


def _plain(text: str) -> str:
    return _CLOCK_SPAN.sub(r"\1", text.replace(STABLE_MARK, ""))


def split_prompt(text: str, split: bool) -> tuple[str, str]:
    """(chat-wide system text, task context). Not split: the whole prompt as before, the marks removed."""
    static, mark, task = text.partition("\n\n" + TASK_SPLIT_MARK)
    if not mark:
        return _plain(text), ""
    task = task.lstrip("\n")
    if not split:
        return _plain(static + ("\n\n" + task if task else "")), ""
    moved = _STABLE_SPAN.findall(task)
    clock = [c for sec in moved for c in _CLOCK_SPAN.findall(sec)]
    moved = [_CLOCK_SPAN.sub("given in the request's context", sec) for sec in moved]
    rest = _STABLE_SPAN.sub("", task).strip("\n")
    if clock:
        # F4-11: the clock last - it changes every minute, and everything after it is read fresh by a prefix cache
        rest = (rest + "\n\n" if rest else "") + "# Date\n" + clock[0]
    return "\n\n".join([static] + moved), rest


def split_mode(local: bool) -> bool:
    """Settings > context.task_context: "all" (default), "local" (local servers only) or "off" (the whole prompt in
    the system message, as before). F4-11 (2026-12-13): "all" is the default - cloud prompt caches reuse only an
    unchanged start too (NVIDIA: a change in the first ~8.7K tokens gave 0 cached tokens; OpenAI, DeepSeek, Gemini,
    Z.ai, Groq...: prefix caches), and with the file tree / opened rules in the system message every task of a cloud
    chat read its whole history again."""
    mode = str((load_settings().get("context") or {}).get("task_context") or "all")
    return mode == "all" or (mode == "local" and local)


def with_task_context(messages: list[dict], user_msg: dict | None, at: int, task: str) -> list[dict]:
    """The outgoing messages with the task context put in front of the task's own request (a copy: the stored
    conversation is untouched). Placed there, it never moves for the rest of the task, and everything before it - the
    chat-wide system text and the earlier conversation - is the same prefix as in the previous task."""
    if not task:
        return messages
    i = next((k for k, m in enumerate(messages) if m is user_msg), -1) if user_msg is not None else -1
    if i < 0 and 0 <= at - 1 < len(messages) and messages[at - 1].get("role") == "user":
        i = at - 1
    if i < 0:  # the request was folded into a summary: the latest user message carries it (it was silently lost)
        i = next((k for k in range(len(messages) - 1, -1, -1) if messages[k].get("role") == "user"), -1)
    if i < 0:
        return messages
    m = messages[i]
    c = m.get("content")
    block = f"{TASK_CONTEXT_HEAD}\n{task}\n[End of context]\n\n"
    if isinstance(c, str):
        new = {**m, "content": block + c}
    elif isinstance(c, list):
        new = {**m, "content": [{"type": "text", "text": block}] + list(c)}
    else:
        return messages
    return messages[:i] + [new] + messages[i + 1:]


def _abilities_load(session_id: str) -> dict:
    try:
        d = json.loads((sessions.path(session_id, create=False) / ABILITIES).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _abilities_open(mem: dict) -> dict:
    """{"groups": [...], "skills": [...]} still fresh for the next task."""
    n = int(mem.get("task") or 0)
    groups = [g for g, at in (mem.get("groups") or {}).items() if g in GROUP_TOOLS and n - int(at) < ABILITY_TASKS]
    return {"groups": groups, "skills": [k for k in (mem.get("skills") or [])][-6:]}


def _abilities_save(run: "Run") -> None:
    try:
        mem = _abilities_load(run.session["id"])
        n = int(mem.get("task") or 0) + 1
        used = {(s.get("data") or {}).get("tool") for s in run.steps if s.get("status") == "done"}
        groups = dict(mem.get("groups") or {})
        for g, names in GROUP_TOOLS.items():
            if g in ("project", "mcp"):
                continue  # always on when available
            if names & used:  # really used (opened but never called does not stay open)
                groups[g] = n
        skills = [k for k in (mem.get("skills") or [])]
        for st in run.steps:
            if st.get("kind") == "skill" and st.get("status") == "done" and st.get("title") and st["title"] not in skills:
                skills.append(str(st["title"])[:60])
        from ..config import atomic_write
        atomic_write(sessions.path(run.session["id"]) / ABILITIES,
                     json.dumps({"task": n, "groups": {g: at for g, at in groups.items() if n - int(at) < ABILITY_TASKS},
                                 "skills": skills[-12:]}, ensure_ascii=False))
    except (OSError, ValueError, TypeError):
        pass


def _parse_mentions(text: str) -> tuple[str | None, list[str], str]:
    """'@tester' selects an agent role, '/webapp' loads a skill. Unknown names are left in the text. Several agents
    ("@coder write it, @debugger check it"): the first is the role, the others' instructions join in (see
    _extra_agents)."""
    agents, skills = catalog.agents(), catalog.skills()
    found, used = [], []
    def select(match):
        prefix, name = match.groups()
        entries, selected = (agents, found) if prefix == "@" else (skills, used)
        if name not in entries:
            return match.group()
        if name not in selected:
            selected.append(name)
        return ""
    clean = re.sub(r"(?<!\S)([@/])([\w-]+)(?=\s|$)", select, text)
    role = found[0] if found else None
    return role, used, clean.strip() or text


BROWSER_GUIDE = (
    "# Browser agent\n"
    "browser_* tools open a real, visible browser window (its own profile keeps the user's sign-ins between tasks) "
    "to act on a website like a person: browser_navigate opens a page and returns it as a tree of elements with "
    "refs ([e12]); browser_click/browser_type/browser_key/browser_form act on a ref; browser_snapshot/browser_find "
    "read the page again (always re-read after an action that changes the page, never assume it worked); "
    "browser_batch runs several predictable steps at once. Use them to test a site or local app as a real user "
    "would (fill a form, click through, check the result), or to work inside an app the user is signed into. Never "
    "try to solve a CAPTCHA or bot check: call browser_handoff - the user solves it in the window and the task "
    "continues by itself as soon as it is done. Never type a card number on a real site. Passwords and risky buttons "
    "(send/delete/publish/sign up): on the site the user's request names in Full access mode (e.g. 'sign me up on "
    "mysite.com with password X') do it directly with the details the user gave; elsewhere call browser_handoff "
    "and let the user do that part, then continue. Pop-ups and cookie banners are closed automatically (the page "
    "says '[Closed automatically: ...]'); if one still blocks the page, close it yourself with its close/X button "
    "or browser_key Escape (cookie banners: always the reject / necessary-only choice) and go on. For plain information (facts, prices, a page's text) prefer "
    "research/fetch_url/web_search; use browser_* only when the task needs real interaction with a page.")

# The same guide when Playwright MCP is the browser: its own tool names and arguments (the built-in names above do not
# exist then - a guide naming them sent models to tools they could not call).
BROWSER_GUIDE_MCP = (
    "# Browser agent (Playwright)\n"
    "browser_navigate opens a page (a file of the working folder works too: url=index.html) and returns its "
    "accessibility snapshot with refs ([ref=e12]). Act with browser_click target=e12, browser_type target=e12 "
    "text=..., browser_press_key key=Enter, browser_select_option, browser_fill_form; each answer shows the page after "
    "the action and any new console error. browser_batch runs several steps in one call: steps=[{\"tool\": "
    "\"browser_type\", \"target\": \"e2\", \"text\": \"Milk\"}, {\"tool\": \"browser_click\", \"target\": \"e3\"}]. "
    "browser_snapshot reads the page again; browser_console_messages lists console errors; browser_wait_for "
    "text=/textGone=/time= waits. A ref that is gone after your own delete/close click means that click WORKED. "
    "Test a local app as a real user would: add, edit, delete, check the result in the snapshot. Never solve a CAPTCHA "
    "or type a card number or a password on a real site: stop and ask the user. For plain information prefer "
    "research/fetch_url/web_search.")
BROWSER_GUIDE_MCP_LEAN = (
    "# Browser agent (Playwright)\n"
    "browser_navigate returns the page with refs; act with browser_click/browser_type target=<ref>, "
    "browser_press_key key=...; browser_batch steps=[...] for several steps; a ref gone after your delete click = it "
    "worked. Never solve a CAPTCHA or type cards/passwords: ask the user.")


def browser_guide(lean: bool) -> str:
    from ..tools import pw_bridge
    if pw_bridge.active():
        return BROWSER_GUIDE_MCP_LEAN if lean else BROWSER_GUIDE_MCP
    return BROWSER_GUIDE_LEAN if lean else BROWSER_GUIDE


TEAM_GUIDE = (
    "# Multi-model teamwork\n"
    "Other cloud models of the pool can work for you: {models}.\n"
    "- When the user asks for a team, group, several agents or several models (takım, ekip, grup, çoklu ajan, "
    "çoklu model...), use the team tool: every member is a real agent on its own model with file, command and "
    "document tools. Parts that need an earlier part's result get a later stage (stage 2, 3...); they receive the "
    "earlier reports and file names. Put the whole pipeline in ONE team call.\n"
    "- ask_model is only for a text answer from one other model (a review, an analysis, a second opinion).\n"
    "- Call other models only when the user asks for it (a team, several agents or models, parallel work, another "
    "model's opinion); otherwise do the task yourself. When a team is done YOU check its results (read the files, "
    "run the tests), merge or compare them and write the final answer.\n"
    "- Never do the members' parts yourself and call it teamwork. When you report, say which model did which "
    "part exactly as the tool results (and the [Tool actions ...] notes of earlier turns) list them.")


_TAG_WORDS = {"code": "code", "reasoning": "reasoning", "fast": "fast", "vision": "images", "long_context": "long context",
              "writing": "writing", "planner": "planner", "coder": "coder", "debugger": "debugger", "tester": "tester"}


def roster(model_id: str, via: str = "") -> str:
    """Who can work with whom, for every model of the app (local, cloud) and for a CLI main model (2026-12-17): the
    multi-model pool with its capability tags and agent roles, the subscription agents switched on, and which one of
    them is the model reading this. via: where a CLI finds these tools ("the 'aiiq' MCP server"), empty for the
    app's own models. Empty when there is neither a pool nor an agent. Settings only: stable between requests."""
    from .. import external_agents as ext
    from ..llm import router
    me = ext.main_agent(model_id)
    pool = [e for e in router.pool() if e["model"] != model_id]
    agents = [a for a in ext.enabled() if not (me and me[0] == a)]
    if not pool and not agents:
        return ""
    cfg = ext._cfg()
    lines = ["# Models and agents you can work with"]
    if me:
        lines.append(f"You are {ext.NAMES[me[0]]} ({me[1] or 'its default model'}), the lead of this chat.")
    else:
        lines.append(f"You are {model_id}, the lead of this chat" + (" (a local model: other local models cannot be "
                     "called, cloud pool models can)." if router.is_local(model_id) else "."))
    if pool:
        lines.append("Multi-model pool (cloud):")
        lines += [f"- {e['model']}" + (f" - {', '.join(_TAG_WORDS.get(x, x) for x in e['tags'])}" if e["tags"] else "")
                  for e in pool[:12]]
    if agents:
        lines.append("Subscription agents on this computer (the user's own plans):")
        lines += [f"- {a} = {ext.NAMES[a]}, model {(cfg.get(a) or {}).get('model') or 'its default'}" for a in agents]
    lines.append("Reach them with the team tool (several parts at once; each part's agent field: "
                 + ("a pool model id, " if pool else "") + ", ".join(agents or ["codex", "claude", "agy"])
                 + ("; empty = the best free pool model" if pool else "") + ")"
                 + (", ask_model (a text answer from one pool model; its model field names the one the user asked for)" if pool else "")
                 + ", list_models (live quota and measured speed of every model and agent, to choose by)"
                 + (" or external_agent (one subscription agent)" if agents else "")
                 + (f" - tools of {via}" if via else "") + ". "
                 "Call them only when the user asks for a team, several agents or models, parallel work or another "
                 "model's opinion, or when Multi-agent mode is on; otherwise do the task yourself. After a team YOU "
                 "check the results and say which member did which part, as the tool results list them.")
    return "\n".join(lines)


def team_mode_note(members: list[str], lead: str, via: str = "") -> str:
    """Multi-agent mode (+ menu) for this request: split it over the chosen members, the lead excluded."""
    me = None
    from .. import external_agents as ext
    if m := ext.main_agent(lead):
        me = m[0]
    members = [x for x in members if x and x != lead and x != me][:6]
    who = (", ".join(members) + ". Put each one in a part's \"agent\" field and give every one of them a part when the "
           "work allows") if members else \
        "the multi-model pool and the enabled Codex / Claude Code / Antigravity agents (agent field: model id, codex, claude or agy)"
    return ("[Multi-agent mode: split this request into parts and hand them out with ONE team call"
            + (f" (the team tool of {via})" if via else "") + ": parts that "
            "can run at the same time share stage 1 and touch different files; a part that needs another's result gets "
            f"a later stage. Members: {who}. You lead and you are not a member: after the team, read every report and "
            "the files, check the result yourself (run / open / test), fix what is missing, then say which member did "
            "what.]")


_CLOCK: dict[str, tuple[float, str]] = {}


def _task_clock(session_id: str) -> str:
    """H1: the time in the system prompt is fixed for 30 minutes per chat, so a prompt rebuilt in the same task (a tool
    group added) keeps the same bytes and the provider's prompt cache still matches."""
    now = time.time()
    at, text = _CLOCK.get(session_id, (0.0, ""))
    if not text or now - at > 1800:
        text = time.strftime("%Y-%m-%d %H:%M (%A)")
        _CLOCK[session_id] = (now, text)
    return text


def _system_prompt(role: str, root, session_id: str, project: dict | None, skill_names: list[str],
                   plan: str | None, native: bool, model: str = "", lang: str = "tr",
                   tools: set[str] | None = None, compact: bool = False,
                   extra_agents: list[str] | tuple = (), topics: frozenset = frozenset(), lean: bool = False,
                   request: str = "", chat_memory: dict | None = None, model_id: str = "") -> tuple[str, dict]:
    """tools: names offered this turn (None = all, empty = none). compact: short tool texts (small windows).
    lean: the short prompt for slow models (see WORK_RULES_LEAN). The order is: what never changes in a chat first
    (identity, rules, the capability index, the core tools), then what can change (tools of opened groups, the
    environment, state), so a local server re-reads only the tail when a group opens."""
    agents = catalog.agents()
    sizes: dict[str, int] = {}
    from .. import hostinfo
    # Static part first (the same for every chat on this model): identity, rules, capability map.
    parts = [SYSTEM_CORE.format(model=model, os_name=OS_NAME)]
    if tools is None or tools & WORK_TOOLS:
        rules = WORK_RULES_LEAN if lean else WORK_RULES
        if native:
            # 25c (2026-12-10): native calls carry edit_file's old / new as fields; the SEARCH/REPLACE wording is the
            # text protocol's and made native models put markers inside `old`.
            rules = rules.replace("(short exact SEARCH/REPLACE)", "(old = a few exact lines copied from the file, "
                                  "new = their replacement)")
        parts.append(rules)
        split = int((load_settings().get("agent") or {}).get("split_write_chars") or 0)
        if split > 0:  # Settings > Agent: the user wants very large files written in parts
            parts.append(f"- Files longer than ~{split:,} characters: write the first part with write_file, then each "
                         "next part with write_file append=true (continue exactly where the previous part ended).")
    # Rules picked by THIS request (topics, web tools offered) go after the static part, so a new task of the chat
    # keeps the cached prefix: placed here they changed the prompt's start, and a CPU model read all ~4.3K tokens of
    # it again at every task (91 s, 2026-12-09).
    request_rules = [(RULE_TOPICS_LEAN.get(k) if lean else None) or RULE_TOPICS[k][1]
                     for k in sorted(topics) if k in RULE_TOPICS] if (tools is None or tools & WORK_TOOLS) else []
    if tools is None or tools & WEB_TOOLS:
        request_rules.append(WEB_RULES)
    if (tools is None or "web_screenshot" in tools) and not lean:
        request_rules.append(SCREENSHOT_RULE)
    asks_abilities = bool(ABILITY_ASK.search(request or ""))
    if tools is None or "need_tools" in tools:
        parts.append(CAPABILITIES_LEAN if lean else CAPABILITIES)
    elif not tools and lean and not asks_abilities:
        parts.append(CHAT_NOTE)  # a greeting does not need the whole map; "what can you do?" gets it (below)
    elif not tools:
        # A conversation turn has no tools, but the model must know everything it can do (and say so when asked:
        # "neler yapabilirsin?" got a generic answer, and later requests were refused as impossible).
        parts.append(CAPABILITIES.replace(CAP_HEAD, "# What you can do (no tools in this reply; when the user asks "
                                          "for any of this, it is done with tools in the next request)"))
    # The specialist agents (roles): the user calls them with @name; team members can take these roles.
    roles = {k: v for k, v in agents.items() if k != DEFAULT_ROLE}
    if roles and not lean and (tools is None or not tools or "need_tools" in tools):
        # lean (local / slow models): left out - every token is re-read on a CPU (~30 tokens/s), and @name still works
        # Listed always (not only when the request says "agent"): the model itself may pick the specialist a part
        # of the job needs (team tool, role=name); the user can force one with @name.
        parts.append("# Agents (the user calls one with @name; you may give a part of the job to the specialist it "
                     "needs with the team tool, role=NAME - only when it clearly fits): "
                     + "; ".join(f"@{k} ({v.get('title_en') or v['title']})" for k, v in roles.items()))
    role_prompt = agents.get(role, agents.get(DEFAULT_ROLE, {})).get("prompt")
    base_prompt = agents.get(DEFAULT_ROLE, {}).get("prompt")
    if role == "debugger" and base_prompt and role_prompt and role_prompt != base_prompt:
        # Debugging is part of the task, not another agent: its guidance is added to the agent's own instructions.
        # Replacing them dropped the task's rules (deliverables, checks, finishing) in the middle of a fix.
        parts.append("# Instructions\n" + base_prompt + "\n\n# Debugging guidance (a command just failed)\n" + role_prompt)
    elif role_prompt:
        parts.append("# Instructions\n" + role_prompt)
    sizes["system"] = sum(map(tokens.count, parts))
    if tools is not None and not tools:
        sizes["tools"] = 0
    elif not native:
        # The core tools here (the same in every turn of a chat); tools of opened groups go to the end of the prompt.
        core = None if tools is None else (tools & CORE_TOOLS) or tools
        extra_tools = set() if tools is None else tools - core
        parts.append(TAG_PROTOCOL.format(tools=tools_prompt(core, compact or lean, lean)))
        from ..llm import families as _families
        if (fam := _families.resolve_id(model))["dialect"] not in ("", "tag"):
            # 25c: a family trained on its own call format (here on the text protocol: a local server, or native
            # calls switched off) mixed it into ours and its markup landed in files (FINDINGS item 1). One line,
            # naming the format it must not mix in.
            parts[-1] += (f"\nWrite every call in the <tool name=...> form above only - never your own call format "
                          f"({fam['text_format'] or fam['dialect']}) and never inside a file's content.")
        sizes["tools"] = tokens.count(parts[-1])
    else:
        sizes["tools"] = 0  # native tool definitions travel beside the prompt: counted once per turn
    # KV plan 1.1 (2026-12-10): what depends on THIS request goes after TASK_SPLIT (the task context), so the part
    # before it stays byte for byte the same for the whole chat and a local server reuses the chat's KV cache.
    late: list[str] = []
    if tools is None or "mcp" in tools:
        from .. import mcp_client
        if section := mcp_client.prompt_section(request):  # the request names servers / tools: per request
            late.append(section)
            sizes["tools"] = sizes.get("tools", 0) + tokens.count(section)
    from .. import connections as _conn
    if (tools is None or "google" in tools) and _conn.google_connected():
        # The google-* MCP servers list tools but refuse every call without Google's Developer Preview: the model
        # kept trying them and told the user to fix scopes. The REST tool works with the same sign-in.
        parts.append("Google account connected: for Gmail, Drive, Docs, Sheets, Calendar and Contacts use the "
                     "`google` tool (Google's REST APIs, always works; use_skill google gives the endpoints). google-* "
                     "MCP tools, when listed under MCP tools, work too. Put JSON bodies in the body argument. Account "
                     "data (mails, files, events) only ever comes from a tool result. 'Taslak / draft' mail = save it "
                     "as a Gmail draft right away - do not ask first, the draft is the request: google method=\"POST\" "
                     "url=\"https://gmail.googleapis.com/gmail/v1/users/me/drafts\" body={\"to\": .., \"subject\": .., "
                     "\"text\": ..} ('kendime / to me' = the account's own address, GET .../users/me/profile). Ask before sending mail, "
                     "deleting, sharing or creating calendar events.")
        sizes["tools"] = sizes.get("tools", 0) + tokens.count(parts[-1])
    # Every model knows the pool (with its tags) and the subscription agents, whatever tool group this request opened
    # (2026-12-17, user: "hem cli hem bulut ve yerel modeller birbirinden haberi olsun"); the team guide follows when
    # there is a pool, the agents' paths and sign-in state when one is switched on.
    if section := roster(model_id or model):
        parts.append(section)
        pool = [e["model"] for e in router.pool() if e["model"].partition(":")[2] != model][:12]
        if pool:
            parts.append(TEAM_GUIDE.format(models=", ".join(pool)))
        from .. import external_agents as _ext
        if ext_sec := _ext.prompt_section():
            parts.append(ext_sec)
        sizes["tools"] = sizes.get("tools", 0) + sum(tokens.count(x) for x in parts[-3:] if x)
    tail: list[str] = []  # what can change while a chat goes on: after everything static
    if not native and tools and extra_tools:
        tail.append("# More tools (opened for this request)\n" + tools_prompt(extra_tools, compact or lean, lean))
        sizes["tools"] = sizes.get("tools", 0) + tokens.count(tail[-1])
    if tools is None or any(is_browser_tool(t) for t in tools):  # only when a browser_* tool is actually offered
        tail.append(browser_guide(lean))
        sizes["tools"] = sizes.get("tools", 0) + tokens.count(tail[-1])
    # Skill discovery: the model sees every skill's purpose and loads a matching one with use_skill.
    available = {k: v for k, v in catalog.skills().items() if k not in skill_names}
    # Skill choice is the model's: every skill with its purpose, and the rule to load one only when the request's
    # GOAL needs it (trigger words loaded unrelated skills - a PDF about Android loaded mobile-app-test).
    # A strong model (nemotron-3-ultra) loaded no skill for a code review, a flowchart or git work, each the very
    # purpose of a listed skill: "use none" read as the default. The goal decides, both ways.
    choose = ("# Skills - you choose: when the request's GOAL is a listed skill's purpose (a code review, a diagram, git "
              "work, a sourced web report ...), call use_skill NAME first and follow it: it holds the tested steps and "
              "the expected output. If no skill's purpose is the goal, use none (a word in the request is not a reason). "
              "The user can also force one with /name.\n")
    if available and lean and (tools is None or "use_skill" in tools):
        # lean: the names only (they say the purpose: web-report, flowchart, code-review ...). The 30 descriptions
        # were ~640 tokens of every request, minutes of prompt reading per task for a CPU model.
        parts.append(choose + "Skills: " + ", ".join(available))
        sizes["skills"] = tokens.count(parts[-1])
    elif available and not lean and (tools is None or "use_skill" in tools or not tools):
        # F11 (FINDINGS3): 100 characters per purpose, not 160 - the first request of every task is read fresh
        # (982 -> ~720 tokens for 30 skills); the purpose stays in the first sentence, use_skill gives the rest.
        parts.append(choose + "\n".join(f"- {k}: {_short_desc(v, 100)}" for k, v in available.items()))
        sizes["skills"] = tokens.count(parts[-1])
    # Everything above is the same for every task of this chat (same model, role, protocol and core tools); from here
    # on it changes per request (opened tool groups, rules picked by the request, clock, files, ledger, plan...).
    parts.append(TASK_SPLIT_MARK)
    parts += late
    parts += tail
    if request_rules:
        parts += request_rules
        sizes["system"] += sum(map(tokens.count, request_rules))
    mem = chat_memory or {}
    if mem.get("groups") or mem.get("skills"):
        # What this chat already opened and used: the model does not ask for it again (no need_tools round trip).
        parts.append("# Already open in this chat\n"
                     + (f"Tool groups: {', '.join(sorted(mem['groups']))} (their tools are callable now). " if mem.get("groups") else "")
                     + (f"Skills used earlier: {', '.join(mem['skills'])} (load one again only if you need its text)."
                        if mem.get("skills") else ""))
        sizes["system"] += tokens.count(parts[-1])
    # Per chat / per day from here on.
    parts.append(stable(ENV_SECTION.format(os_line=hostinfo.os_line(), date=clocked(hostinfo.clean_text(_task_clock(session_id)) + f", time zone {hostinfo.tz_name()} - this is the real current date and time of this computer; never guess another year"))))
    workdir = WORKDIR_LINE.format(root=root, project=f"\nProject: {project['name']}" if project else "")
    if tools is None or tools & {"run", "start"}:  # the real OS build, shells and tool versions
        # the tool versions apart (F4-11): the toolchain adds ffmpeg / composer after start, which changed the
        # chat-wide part between the first tasks and lost the whole cached prefix
        parts.append(stable(hostinfo.prompt_section(short=lean, with_tools=False)))
        parts.append(hostinfo.tools_line(short=lean))
    parts.append(workdir)  # after the machine-wide lines: it names this chat (least shared last)
    sizes["system"] += sum(map(tokens.count, parts[-4:])) if tools is None or tools & {"run", "start"} else sum(map(tokens.count, parts[-2:]))
    # The user's lasting rules: global ones (Settings) and the project's AIIQ.md. Read once per task (stable prompt).
    # Headings inside the rule texts are flattened, so they cannot break the prompt's own sections.
    flat = lambda text: re.sub(r"(?m)^#+[ \t]*", "", text).strip()  # noqa: E731
    global_rules = flat(load_settings().get("rules") or "")
    # The folder's AIIQ.md: the project's, or (a chat without a project) the one in the chat's own folder, written in
    # the Environment panel's Instructions.
    project_rules = flat(workspace.read_rules(project) if project else workspace.read_folder_rules(root))
    if global_rules or project_rules:
        parts.append(stable("# Rules from the user (always follow them; they override the defaults above)"
                     + (f"\n## For every chat\n{global_rules[:workspace.RULES_MAX]}" if global_rules else "")
                     + (f"\n## For this {'project' if project else 'folder'} ({workspace.RULES_FILE})\n{project_rules}"
                        if project_rules else "")))
        sizes["project" if project_rules else "system"] = sizes.get("project" if project_rules else "system", 0) + tokens.count(parts[-1])
    from .. import environment as _env, memory as _memory
    if _env.auto_memory() or _memory.all_notes():
        if mem_block := _memory.prompt_block(project["id"] if project else None, lean,
                                             None if project else session_id):
            # not stable(): the app writes task events into memory as they happen, so it changes at almost every task
            # (live 2026-12-10) and would break the chat-wide prefix
            parts.append(mem_block)
            sizes["system"] += tokens.count(parts[-1])
    if project:
        parts.append("# Project files\n" + workspace.summarize_tree(root, 30 if lean else 60))
        code_map = "" if lean else project_map(root)  # lean: the symbols / search_code tools answer the same on demand
        if code_map:  # where things are defined: search_code / symbols / read_file lines=... go straight there
            parts[-1] += "\n\n# Code map (definitions per file)\n" + code_map
        sizes["project"] = sizes.get("project", 0) + tokens.count(parts[-1])
    elif root and (tools is None or tools & WORK_TOOLS):
        # A plain chat's working folder had no listing at all: models guessed the layout (models/product.py,
        # inventory/inventory.py for shop/*.py) and sent reads and edits to paths that never existed.
        tree = workspace.summarize_tree(root, 25 if lean else 40)
        if tree != "(empty)":
            parts.append("# Files in the working folder (real paths; use exactly these)\n" + tree)
            sizes["project"] = sizes.get("project", 0) + tokens.count(parts[-1])
    try:
        extra = _env.extra_folders(_env.owner_key(project, session_id))
    except Exception:  # noqa: BLE001
        extra = []
    if extra:  # Edit environment > Folders > Add: more folders this chat / project works in
        parts.append("# More folders of this environment (read and change files there with full paths)\n"
                     + "\n".join(f"- {f}" + (f" ({workspace.RULES_FILE}: {flat(workspace.read_folder_rules(Path(f)))[:600]})"
                                             if (Path(f) / workspace.RULES_FILE).is_file() else "") for f in extra))
        sizes["project"] = sizes.get("project", 0) + tokens.count(parts[-1])
    state = sessions.state_file(session_id)
    if led := ledger.view(session_id, lean):  # the app's own record of earlier tasks (env, files, servers, failures)
        parts.append(led)
        sizes["state"] = tokens.count(parts[-1])
    elif state.exists():  # chats from before the ledger (v0.18.7)
        parts.append("# Session state\n" + state.read_text(encoding="utf-8", errors="replace")[:900 if lean else 2000])
        sizes["state"] = tokens.count(parts[-1])
    skills = catalog.skills()
    skill_parts = [f"# Active skill /{s}: {skills[s]['title']} (the user invoked it for the latest request; "
                   f"apply these instructions to that request)\n{skills[s]['prompt']}" for s in skill_names if s in skills]
    skill_parts += [f"# Also invoked agents\n## @{a}: {agents[a]['title']} (do its part of the latest request)\n"
                    f"{agents[a]['prompt']}" for a in extra_agents if a in agents]
    parts += skill_parts
    sizes["skills"] = sizes.get("skills", 0) + sum(map(tokens.count, skill_parts))
    if plan:
        parts.append("# Plan to follow\n" + plan)
        sizes["plan"] = tokens.count(parts[-1])
    parts.append(language_rule(lang, lean))  # last, so it carries the most weight
    sizes["system"] += tokens.count(parts[-1])
    return "\n\n".join(parts), sizes
