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
from ..tools.registry import tools_prompt, tools_by_args
from ..tools.browser_tools import is_browser_tool
from . import catalog, context_delta, ledger

# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from typing import TYPE_CHECKING
if TYPE_CHECKING:  # annotations only (runstate imports this module's neighbours)
    from .runstate import Run  # noqa: F401
from .prompts import ONE_TRY, LOCAL_CORE, LOCAL_GOOGLE, LOCAL_PROTOCOL, LOCAL_PROTOCOL_OWN, OWN_FORMS, LOCAL_SKILLS, HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, SCREENSHOT_RULE, ENV_SECTION, WORKDIR_LINE, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import error_playbook, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, CORE_TOOLS, LOCAL_CORE_TOOLS, GROUP_TOOLS, GROUPED, FENCE, CMD_START, FILE_NAME, ACTION_ECHO, CLAIMED_FILE, FOREIGN_SCRIPT, LATIN_LANGS, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401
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
TASK_CONTEXT_HEAD = context_delta.HEAD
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


def _context_place(messages: list[dict], user_msg: dict | None, at: int) -> int:
    i = next((k for k, m in enumerate(messages) if m is user_msg), -1) if user_msg is not None else -1
    if i < 0 and 0 <= at - 1 < len(messages) and messages[at - 1].get("role") == "user":
        i = at - 1
    if i < 0:  # the request was folded into a summary: the latest user message carries it (it was silently lost)
        i = next((k for k in range(len(messages) - 1, -1, -1) if messages[k].get("role") == "user"), -1)
    return i


def context_part(messages: list[dict], user_msg: dict | None, at: int, task: str) -> str:
    """The task context as it is really sent: without what an earlier request of the conversation already gave."""
    i = _context_place(messages, user_msg, at) if task else -1
    return context_delta.block(task, messages[:i]) if i >= 0 else ""


def with_task_context(messages: list[dict], user_msg: dict | None, at: int, task: str) -> list[dict]:
    """The outgoing messages with the task context put in front of the task's own request (a copy: the stored
    conversation is untouched). Placed there, it never moves for the rest of the task, and everything before it - the
    chat-wide system text and the earlier conversation - is the same prefix as in the previous task."""
    if not task:
        return messages
    i = _context_place(messages, user_msg, at)
    if i < 0:
        return messages
    m = messages[i]
    c = m.get("content")
    block = context_delta.block(task, messages[:i])
    if not block:
        return messages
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
        if prefix == "@" and name not in agents and name in skills.old:  # an agent whose work a skill does now (@prompt-wizard)
            prefix = "/"
        entries, selected = (agents, found) if prefix == "@" else (skills, used)
        name = entries.old.get(name, name)
        if name not in entries and (prefix == "@" or not catalog.called(name)):
            return match.group()
        if name not in selected:
            selected.append(name)
        return ""
    clean = re.sub(r"(?<!\S)([@/])([\w-]+(?:/[\w-]+)?)(?=\s|$)", select, text)
    role = found[0] if found else None
    return role, used, clean.strip() or text


BROWSER_GUIDE = (
    "# Browser agent\n"
    "browser_* tools open a real, visible browser window (its own profile keeps the user's sign-ins between tasks) "
    "to act on a website like a person: browser_navigate opens a page and returns it as a tree of elements with "
    "refs ([e12]); browser_click/browser_type/browser_key/browser_form act on a ref or a label, browser_batch on many. "
    "Plan the whole flow first, then send it in ONE call: browser_batch for opening a page, filling, clicking, waiting for a text and going on; browser_form with url and submit for one form. Every call already returns the page after its last step, so never read a page again that you have just been shown, and never send one click or one field per reply. "
    "Use them to act on other people's sites and to see what the user asks you to look at (a site you built yourself is tested the way the working rules say: once, at the end), or to work inside an app the user is signed into. Never "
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
    "Never solve a CAPTCHA or type a card number on a real site: ask the user. A password the user gave for the site is typed there. For plain information prefer "
    "research/fetch_url/web_search.")
BROWSER_GUIDE_MCP_LEAN = (
    "# Browser agent (Playwright)\n"
    "browser_navigate returns the page with refs; act with browser_click/browser_type target=<ref>, "
    "browser_press_key key=...; browser_batch steps=[...] for several steps; a ref gone after your delete click = it "
    "worked. Never solve a CAPTCHA or type cards: ask the user; a password the user gave for the site is typed there.")


def browser_guide(lean: bool) -> str:
    from ..tools import pw_bridge
    if pw_bridge.active():
        return BROWSER_GUIDE_MCP_LEAN if lean else BROWSER_GUIDE_MCP
    return BROWSER_GUIDE_LEAN if lean else BROWSER_GUIDE


_TAG_WORDS = {"code": "code", "reasoning": "reasoning", "fast": "fast", "vision": "images", "long_context": "long context",
              "writing": "writing", "planner": "planner", "coder": "coder", "debugger": "debugger", "tester": "tester"}


def roster(model_id: str, via: str = "") -> str:
    """Who can work with whom, for every model of the app (local, cloud) and for a CLI main model (2026-12-17): the
    multi-model pool with its capability tags and agent roles, the subscription agents switched on, and which one of
    them is the model reading this. via: where a CLI finds these tools ("the 'aiiq' MCP server"), empty for the
    app's own models. Empty when there is neither a pool nor an agent. Settings and the slowly changing grades only
    (modelstats.brief): stable between requests."""
    from .. import external_agents as ext
    from ..cli_agents import REGISTRY
    from ..llm import modelstats, router

    def graded(text: str) -> str:
        return f" (measured: {text})" if text else ""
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
                  + graded(modelstats.brief(e["model"])) for e in pool[:12]]
    if agents:
        lines.append("Subscription agents on this computer (the user's own plans):")
        seen = ext.cached()
        for a in agents:
            row = seen.get(a) or {}
            named = (cfg.get(a) or {}).get("model") or row.get("default_model") or ""
            lines.append(f"- {a} = {ext.NAMES[a]}, model {named or 'its default'}"
                         + graded(modelstats.brief(f"{REGISTRY[a].pid}:{named}") or modelstats.brief("", REGISTRY[a].pid))
                         + (" - NOT signed in (the user signs in under Settings > Providers > Subscription agents)"
                            if row.get("signed_in") is False else ""))
    if any(" (measured: " in x for x in lines):
        lines.append("measured = how well its work of that kind held up here, 0-100; give a kind of work to the better one.")
    lines.append("Call them only when the user wants other agents or models on the task, or when Multi-agent mode is on; "
                 "otherwise do the task yourself. The tools" + (f" ({via})" if via else
                 # Described here but absent from the tool list, three of three 120B runs argued with themselves about
                 # it: one gave the team up, one guessed the fields and wrote the call twice (2026-12-22)
                 " (not in your tool list yet? need_tools groups=\"team" + (",external" if agents else "")
                 + "\" adds them, then call)") + ":")
    lines.append("- team: several parts at once, all in ONE call; each member is an agent with file and command tools. "
                 "agent = " + ("a pool model id, " if pool else "") + ", ".join(agents or ["codex", "claude", "agy"])
                 + ("; empty = the best free pool model" if pool else "")
                 + ". A part that needs another part's result names it in after.")
    if pool:
        lines.append("- ask_model: a text answer from one pool model (a review, a second opinion).")
    if agents:
        lines.append("- external_agent: one subscription agent, mode=read or write, wait=false for background work. "
                     "Never start their programs with run.")
    lines.append("- list_models: live quota and measured speed, to choose by.\n"
                 "Afterwards say which member did which part, "
                 "exactly as the tool results list them; never do a member's part yourself and call it teamwork.")
    return "\n".join(lines)


def _record(member: str) -> str:
    """What the app has measured of a team member, for the lead: " (measured: code 91, research 84)"; empty without a record."""
    from ..cli_agents import REGISTRY
    from ..llm import modelstats
    from .. import external_agents as ext
    key = member
    if member in REGISTRY:
        model = (ext._cfg().get(member) or {}).get("model") or ""
        key = f"{REGISTRY[member].pid}:{model}"
    rows = modelstats.best_kinds(key)[:4]
    text = ", ".join(f"{k} {g}" for k, g, _ in rows) or (modelstats.brief("", REGISTRY[member].pid) if member in REGISTRY else "")
    if pace := (modelstats.all_stats().get(key) or {}).get("tps"):
        text += (", " if text else "") + f"writes {round(pace)} tokens/s"
    return f" (measured: {text})" if text else " (no record yet)"


_CYCLE = ("what the app has opened, checked or made needs no second look. When the work does something (takes, stores, counts, sends) and nobody has tried that, " + ONE_TRY
          + ". The members hand their parts over to you; nothing goes back to them. In the end you go over the whole project: every file asked for is there "
          "and they fit together, and what is wrong you put right yourself; then you hand it over and say by name who did what")


def _who_made(ctx) -> str:
    """Who of the team made what in this chat before. The lead of a second task did not know it any more and did the work itself (2026-12-25)."""
    from . import lead_rule
    made: dict[str, dict[str, None]] = {}
    for m in lead_rule.start(ctx):
        for f in m.get("files") or []:
            f = f if isinstance(f, str) else str((f or {}).get("path") or "")
            if f and (ctx.root / f).is_file():
                made.setdefault(str(m.get("name") or m.get("agent") or m.get("model") or m.get("title")), {})[f] = None
    return ("\n[Who made what in this chat so far:\n" + "\n".join(f"- {n}: {', '.join(list(fs)[:14])}" for n, fs in list(made.items())[:8])
            + "\nA new wish is new work for the team, a small one too: it goes to whoever made the files it changes (their name in \"agent\"), with ONE team call as your first step. You hand out; at the end you go over "
              "the whole and put right yourself what is wrong.]") if made else ""


def team_mode_note(ctx, opts: dict, lead: str, via: str = "") -> str:
    text = _mode_note(ctx, opts, lead, via) + _who_made(ctx)
    if not opts.get("factory_mode"):
        return text
    after = "right after stage 1 (one short plan document, nothing else)"  # the factory's own order: two notes said two different first steps
    return text.replace("at once, as your first step", after).replace("as your first step", after)


def _mode_note(ctx, opts: dict, lead: str, via: str = "") -> str:
    """Multi-agent mode (+ menu, the office) for this request: the chosen members, the lead excluded. What the team tool must
    know of the choice stays with ctx (team.run_team)."""
    members = [str(x) for x in opts.get("team_members") or []]
    ctx.team_choice = members
    from .. import external_agents as ext
    if opts.get("team_people"):
        from .. import office_team
        if staff := office_team.usable(office_team.chosen(opts["team_people"], opts.get("team_as"), ctx.lang), lead):
            ctx.team_people = staff
            ctx.team_choice = [p["agent"] for p in staff] if all(p["agent"] for p in staff) else []
            can = {p["id"] for p in office_team.usable(office_team.people(), lead)}
            out = [f"{p['name']} ({'its program is switched off' if office_team._program(p['agent']) not in ext.enabled() else 'works with ' + p['agent'] + ', the model that leads this task: one cannot do both'})"
                   if office_team._program(p["agent"]) else f"{p['name']} (a model of this computer only leads)"
                   for p in office_team.people() if p.get("on", True) and p["id"] not in can]
            return _people_note(staff, bool(opts.get("team_all")), via) + office_team.others_here((getattr(ctx, "owner", "") or "").split(":")[0]) + \
                (f"\n[{', '.join(out)}: in the user's team, but not free for this task. When the user "
                 "named them, somebody else does the part and your answer gives that reason in plain words.]" if out else "")
    me = None
    from ..llm import router
    if m := ext.main_agent(lead):
        me = m[0]
    # a local model only leads. The lead's own model stays when the user ticked it: taken out, one model was left for four parts at once (15 tokens/s each, 2026-12-25)
    members = [x for x in members if x and x != me and not router.is_local(x)][:6]
    if not members:
        members = [e["model"] for e in router.pool() if e["model"] != lead][:6] + [a for a in ext.enabled() if a != me]
        who_all = "; ".join(x + _record(x) for x in members)
        members = []
    else:
        who_all = ""
    who = ("; ".join(x + (" (your own model, working as a member of its own)" if x == lead else "") + _record(x) for x in members) + ". Put each one in a part's \"agent\" field and give every one of them a part when the "
           # two models ticked: the lead made two parts, and one member had twelve pages to write one after the other (2026-12-25)
           "work allows. One model can do several parts at the same time, each as a member of its own: how many parts there are (up to six) follows from the work, not from the number of models. "
           "Parts of about the same size end together, so pages or modules that do not need each other's result are parts of their own") if members else \
        (who_all or "the multi-model pool and the enabled Codex / Claude Code / Antigravity agents") + " (agent field: model id, codex, claude or agy)"
    return ("[Multi-agent mode: split this request into parts and hand them out with ONE team call"
            + (f" (the team tool of {via})" if via else "") + ", as your first step. The members write the files, not you: what your rules say about writing the files of a work yourself does not count in this mode. Parts that "
            "can run at the same time touch different files; a part that needs another's result names it in \"after\". Nobody waits for common files: write "
            "the file plan first, in each part's \"files\" (every file has one owner; what it gives to the others, exact enough to be used unseen; which files it uses) and what belongs to no file in \"shared\", then all start together; name in \"skill\" the listed skill whose purpose is a part's goal, and set each part's \"kind\": give "
            f"a kind of work to the member with the better record in it, the part the others wait for to the quickest one with a good record, and the smallest part to the slowest writer: the user waits for whoever ends last. Members: {who}. " + _mcp_note().lstrip() + f" You lead and you are not a member: after the team, read every report; "
            f"{_CYCLE}.]")


def _mcp_note(p: dict | None = None) -> str:
    """The connected MCP servers for the lead who hands work out: only when there are any."""
    from .. import mcp_client
    have = mcp_client.ready_servers()
    return (" Name in \"mcp\" the connected MCP servers a part works with (" + ", ".join(have[:20]) + "): what each does stands in your MCP list.") if have else ""


def _own_servers(names) -> str:
    """A person's MCP servers as the lead may count on them: a part was built on one that was not connected (2026-12-26)."""
    from .. import mcp_client
    names = list(names or [])
    on = mcp_client.servers_named(names)
    off = mcp_client.servers_unknown(names)
    return (f". MCP servers: {', '.join(on)}" if on else "") + (f". Not connected now: the MCP server {', '.join(off)} (do not plan with it; tell the user when the work needed it)" if off else "")


def _people_note(staff: list[dict], everyone: bool, via: str) -> str:
    """The same for a team of people the user named (the office)."""
    who = "\n".join(f"- {p['name']}" + (f", {p['job']}" if p.get("job") else "") + f": works with {p['agent'] or 'a pool model'}{_record(p['agent'])}"
                    + (f". Duties: {'; '.join(p['duties'])[:400]}" if p.get("duties") else "")
                    + (f". Skills: {', '.join(p['skills'])}" if p.get("skills") else "")
                    + _own_servers(p.get("mcp"))
                    + (f". {' '.join(p['note'].split())[:200]}" if p.get("note") else "") for p in staff)
    return ("[You lead the user's own team; you are not a member of it. Your first step is ONE team call"
            + (f" (the team tool of {via})" if via else "") + ", at once: \"agent\" holds only the person's name, the part goes to the person whose role it is. "
            "Divide the file tree so that all is ready soonest: what can be written side by side goes to different people, what would only wait for another file stays in one hand, the longest part goes to whoever writes fastest"
            + (", and everybody listed gets a part when the work allows. " if everyone else "; nobody has to get a part. ")
            + "Parts that run at the same time go to different people and different files. Every file has one owner in \"files\" with what it gives to the others; what belongs to no file stands in \"shared\", so nobody waits; "
            "\"after\" names only the part whose finished file or result is needed: the app starts the waiting one the moment those files are there and tells them. A part for testing only when the work does something that can go wrong. Set \"kind\", and \"skill\" when a listed one is made for the part." + _mcp_note()
            + " A task says what is wanted, not how it is written.\nThe team:\n" + who
            + "\nThe office tool calls a meeting when a choice is open, puts further tasks on the board and plans work for later."
            + "\nWhile they work you lead: the app brings you every part that ends; look at it against its task at once, send back what is wrong, and tell those it concerns what they need to know."
            + f"\nAfter the team, read the reports; {_CYCLE}.]")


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
                   extra_agents: list[str] | tuple = (), lean: bool = False,
                   request: str = "", chat_memory: dict | None = None, model_id: str = "",
                   environment_note: str = "") -> tuple[str, dict]:
    """tools: names offered this turn (None = all, empty = none). compact: short tool texts (small windows).
    lean: the short prompt for slow models (see WORK_RULES_LEAN). The order is: what never changes in a chat first
    (identity, rules, the capability index, the core tools), then what can change (tools of opened groups, the
    environment, state), so a local server re-reads only the tail when a group opens."""
    agents = catalog.agents()
    sizes: dict[str, int] = {}
    from .. import hostinfo
    # Static part first (the same for every chat on this model): identity, rules, capability map.
    # local: any request with tools on a model of this computer. Its static part never depends on the request (which
    # tools are offered, todo closed, read-only question, Google): what differs is said in the task context.
    local = lean and bool(model_id or model) and router.is_local(model_id or model)
    parts = [SYSTEM_CORE.format(model=model, os_name=OS_NAME)]
    if local:
        from .. import connections as _lc
        parts = [LOCAL_CORE.format(model=model, os_name=OS_NAME) + (LOCAL_GOOGLE if _lc.google_connected() else "")]
        split = int((load_settings().get("agent") or {}).get("split_write_chars") or 0)
        if split > 0:
            parts.append(f"- Files longer than ~{split:,} characters: write_file for the first part, then each next part "
                         "with write_file append=true.")
    elif tools is None or tools & WORK_TOOLS:
        rules = WORK_RULES_LEAN if lean else WORK_RULES
        if native:
            # 25c (2026-12-10): native calls carry edit_file's old / new as fields; the SEARCH/REPLACE wording is the
            # text protocol's and made native models put markers inside `old`.
            rules = rules.replace("(short exact SEARCH/REPLACE)", "(old = a few exact lines copied from the file, "
                                  "new = their replacement)")
        parts.append(rules)
        split = int((load_settings().get("agent") or {}).get("split_write_chars") or 0)
        if split > 0:  # Settings > Agent and security: the user wants very large files written in parts
            parts.append(f"- Files longer than ~{split:,} characters: write the first part with write_file, then each "
                         "next part with write_file append=true (continue exactly where the previous part ended).")
    # Rules that come with offered tools go after the static part, so a new task of the chat
    # keeps the cached prefix: placed here they changed the prompt's start, and a CPU model read all ~4.3K tokens of
    # it again at every task (91 s, 2026-12-09).
    request_rules = []
    if tools is None or tools & WEB_TOOLS:
        request_rules.append(WEB_RULES)
    if (tools is None or "web_screenshot" in tools) and not lean:
        request_rules.append(SCREENSHOT_RULE)
    if local:
        pass  # in LOCAL_CORE
    elif tools is None or "need_tools" in tools:
        parts.append(CAPABILITIES_LEAN if lean else CAPABILITIES)
    elif not tools:
        parts.append((CAPABILITIES_LEAN if lean else CAPABILITIES).replace(
            CAP_HEAD_LEAN if lean else CAP_HEAD, "# What you can do (no tools in this reply; when the user asks for any "
                                                 "of this, it is done with tools in the next request)"))
    # The specialist agents (roles): the user calls them with @name; team members can take these roles.
    roles = {k: v for k, v in agents.items() if k != DEFAULT_ROLE}
    if roles and not lean and (tools is None or not tools or "need_tools" in tools):
        # lean (local / slow models): left out - every token is re-read on a CPU (~30 tokens/s), and @name still works
        # Listed always (not only when the request says "agent"): the model itself may pick the specialist a part
        # of the job needs (team tool, role=name); the user can force one with @name.
        parts.append("# Agents (the user calls one with @name; you may give a part of the job to the specialist it "
                     "needs with the team tool, role=NAME - only when it clearly fits): "
                     + "; ".join(f"@{k} ({v.get('title_en') or v['title']})" for k, v in roles.items()))
    elif roles and (tools is None or not tools or "need_tools" in tools):  # lean: the names alone, so a slow model knows them too (1383)
        parts.append("# Agents (@name; a team member takes one with role=NAME): " + ", ".join(roles))
    role_prompt = agents.get(role, agents.get(DEFAULT_ROLE, {})).get("prompt")
    base_prompt = agents.get(DEFAULT_ROLE, {}).get("prompt")
    if role == "debugger" and base_prompt and role_prompt and role_prompt != base_prompt:
        # Debugging is part of the task, not another agent: its guidance is added to the agent's own instructions.
        # Replacing them dropped the task's rules (deliverables, checks, finishing) in the middle of a fix.
        parts.append("# Instructions\n" + base_prompt + "\n\n# Debugging guidance (a command just failed)\n" + role_prompt)
    elif role_prompt and not (local and role_prompt == base_prompt):
        parts.append("# Instructions\n" + role_prompt)
    sizes["system"] = sum(map(tokens.count, parts))
    if tools is not None and not tools and not local:
        sizes["tools"] = 0
    elif not native:
        # The core tools here (the same in every turn of a chat); tools of opened groups go to the end of the prompt.
        core = None if tools is None else (tools & (LOCAL_CORE_TOOLS if local else CORE_TOOLS)) or tools
        if local:
            core = set(LOCAL_CORE_TOOLS if local else CORE_TOOLS)
        extra_tools = set() if tools is None else tools - core
        from ..llm import families as _families
        fam = _families.resolve_id(model)
        own_form = OWN_FORMS.get(_families.own_form(model_id or model), "") if local else ""
        parts.append(LOCAL_PROTOCOL_OWN.format(examples=own_form, tools=tools_by_args(core)) if own_form else
                     (LOCAL_PROTOCOL if local else TAG_PROTOCOL).format(tools=tools_prompt(core, compact or lean, lean)))
        if fam["dialect"] not in ("", "tag") and not own_form:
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
    if local and not native and tools is not None and (off := sorted(core - tools)):
        late.append("No tools in this reply: answer in text." if not tools
                    else f"Not available for this request: {', '.join(off)}.")
    if tools is None or "mcp" in tools:
        from .. import mcp_client
        if section := mcp_client.prompt_section(request, brief=local):  # a tool picked with the chip: per request
            late.append(section)
            sizes["tools"] = sizes.get("tools", 0) + tokens.count(section)
    from .. import connections as _conn
    if (tools is None or "google" in tools) and _conn.google_connected():
        # The REST tool works with the same sign-in, also while Google refuses its own MCP servers
        # (mcp_client.google_refused says that next to them).
        (late if local else parts).append("Google account connected: for Gmail, Drive, Docs, Sheets, Calendar and Contacts use the "
                     "`google` tool (Google's REST APIs, always works; use_skill google gives the endpoints). google-* "
                     "MCP tools, when listed under MCP tools, work too. Put JSON bodies in the body argument. Account "
                     "data (mails, files, events) only ever comes from a tool result. 'Taslak / draft' mail = save it "
                     "as a Gmail draft right away - do not ask first, the draft is the request: google method=\"POST\" "
                     "url=\"https://gmail.googleapis.com/gmail/v1/users/me/drafts\" body={\"to\": .., \"subject\": .., "
                     "\"text\": ..} ('kendime / to me' = the account's own address, GET .../users/me/profile). Ask before sending mail, "
                     "deleting, sharing or creating calendar events.")
        sizes["tools"] = sizes.get("tools", 0) + tokens.count((late if local else parts)[-1])
    if tools is None or "browser" in tools or not local:
        from .. import social
        if accounts := social.note():
            (late if local else parts).append(accounts)
            sizes["tools"] = sizes.get("tools", 0) + tokens.count(accounts)
    # Every model knows the pool (with its tags) and the subscription agents, whatever tool group this request opened
    # (2026-12-17, user: "hem cli hem bulut ve yerel modeller birbirinden haberi olsun"). One section says who is there
    # and how each is called (2026-12-22: three sections said it three times, ~900 tokens of every first request).
    local_lean = lean and router.is_local(model_id or model)
    if local:
        # Who is there: names only, the same for every request (the team / external tools say the rest)
        from .. import external_agents as _ext
        pool = [e["model"] for e in router.pool() if e["model"] != (model_id or model)][:4]
        agents_on = [_ext.NAMES.get(a, a) for a in _ext.enabled()]
        if pool or agents_on:
            parts.append("Other models, only when the user asks for one: " + ", ".join(
                [f"{m} (team)" for m in pool] + [f"{a} (external)" for a in agents_on]) + ".")
            sizes["tools"] = sizes.get("tools", 0) + tokens.count(parts[-1])
    elif local_lean and (section := roster(model_id or model)):
        # A local model on a CPU reads its prompt at ~20 tokens/s (glm4.7-flash, 2026-12-22): the three team sections
        # were ~3400 characters, about 45 s before the first word of every task. It still knows who is there, in one
        # paragraph; the team tool's own description says the rest when it is used.
        from .. import external_agents as _ext
        pool = [e["model"] for e in router.pool() if e["model"] != (model_id or model)][:8]
        agents = [_ext.NAMES.get(a, a) for a in _ext.enabled()]
        parts.append("# Models and agents\nYou are a local model; cloud pool models"
                     + (f" ({', '.join(pool)})" if pool else "") + " can be asked with the team tool"
                     + (f"; subscription agents on this computer: {', '.join(agents)} (external tool)" if agents else "")
                     + ". Do the work yourself unless the user asks for them.")
        sizes["tools"] = sizes.get("tools", 0) + tokens.count(parts[-1])
    elif section := roster(model_id or model):
        parts.append(section)
        sizes["tools"] = sizes.get("tools", 0) + tokens.count(section)
    tail: list[str] = []  # what can change while a chat goes on: after everything static
    if not native and tools and extra_tools:
        tail.append("# More tools (opened for this request)\n"
                    + (tools_by_args(extra_tools) if own_form else tools_prompt(extra_tools, compact or lean, lean)))
        sizes["tools"] = sizes.get("tools", 0) + tokens.count(tail[-1])
    if tools is None or any(is_browser_tool(t) for t in tools):  # only when a browser_* tool is actually offered
        tail.append(browser_guide(lean))
        sizes["tools"] = sizes.get("tools", 0) + tokens.count(tail[-1])
    # Skill discovery: the model sees every skill's purpose and loads a matching one with use_skill.
    # All of them, also one the user just invoked: leaving it out changed the prompt's start, and every message after
    # it was read again. The invoked skill's text comes later, in the task context.
    available = dict(catalog.skills())
    # Skill choice is the model's: every skill with its purpose, and the rule to load one only when the request's
    # GOAL needs it (trigger words loaded unrelated skills - a PDF about Android loaded mobile-app-test).
    # A strong model (nemotron-3-ultra) loaded no skill for a code review, a flowchart or git work, each the very
    # purpose of a listed skill: "use none" read as the default. The goal decides, both ways.
    choose = ("# Skills - you choose: when the request's GOAL is a listed skill's purpose (a code review, a diagram, git "
              "work, a sourced web report ...), call use_skill NAME first and follow it: it holds the tested steps and "
              "the expected output. If no skill's purpose is the goal, use none (a word in the request is not a reason). "
              "The user can also force one with /name.\n")
    if available and local:
        parts.append(LOCAL_SKILLS + "; ".join(catalog.skill_list(short=True)))
        sizes["skills"] = tokens.count(parts[-1])
    elif available and lean and (tools is None or "use_skill" in tools):
        # lean: the names only (they say the purpose: web-report, flowchart, code-review ...). The 30 descriptions
        # were ~640 tokens of every request, minutes of prompt reading per task for a CPU model.
        parts.append(choose + "Skills: " + "; ".join(catalog.skill_list(short=True)))
        sizes["skills"] = tokens.count(parts[-1])
    elif available and not lean and (tools is None or "use_skill" in tools or not tools):
        # F11 (FINDINGS3): 100 characters per purpose, not 160 - the first request of every task is read fresh
        # (982 -> ~720 tokens for 30 skills); the purpose stays in the first sentence, use_skill gives the rest.
        parts.append(choose + "\n".join(f"- {x}" for x in catalog.skill_list()))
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
    env_start = len(parts) - 1
    if local or tools is None or tools & {"run", "start"}:
        from .. import places
        at = places.of_chat(project, session_id, root)
        parts.append(places.section(at, root) if at else stable(hostinfo.shell_line()))
        if not at and (here := hostinfo.here_line()):
            parts.append(here)
    parts.append(workdir)
    if environment_note:
        parts.append(environment_note)
    sizes["system"] += sum(map(tokens.count, parts[env_start:]))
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
        if mem_block := _memory.prompt_block(project["id"] if project else None, lean, session_id):
            # not stable(): the app writes task events into memory as they happen, so it changes at almost every task
            # (live 2026-12-10) and would break the chat-wide prefix
            parts.append(mem_block)
            sizes["notes"] = sizes.get("notes", 0) + tokens.count(parts[-1])
    if project:
        parts.append("# Project files\n" + workspace.summarize_tree(root, 30 if lean else 120))
        # lean (local, small windows): a short map; others: room for a whole small project's names and parameters
        code_map = project_map(root, 1800 if lean else 9000)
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
    skills = {s: k for s in skill_names if (k := catalog.called(s))}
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
