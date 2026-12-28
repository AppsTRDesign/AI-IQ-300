"""The task's conversation as models read it: older steps shortened (files read and unchanged stay whole), native calls shown in the tag protocol, token estimates, trimming and compression.

Split out of orchestrator.py (round 2026-11-20); every name here is re-exported there."""
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

from .. import db, sessions, tokens
from ..config import load_settings
from ..llm import router
from ..llm.providers import ProviderError
from ..tools.registry import TOOLS, clip
from . import context_delta
from .stream_parser import attrs

# Prompt texts and the intent/check rules live in their own modules; their names are re-exported here.
from .prompts import *  # noqa: F401,F403
from .checks import *  # noqa: F401,F403
from .prompts import HISTORY_MESSAGES, LOCAL_HISTORY, OS_NAME, SHELLS, SUMMARY_TAG, DEFAULT_ROLE, SYSTEM_CORE, CAP_HEAD, CAPABILITIES, WORK_TOOLS, WORK_RULES_LEAN, CAP_HEAD_LEAN, CAPABILITIES_LEAN, RULE_TOPICS_LEAN, BROWSER_GUIDE_LEAN, WEB_TOOLS, WORK_RULES, SCREENSHOT_RULE, ENV_SECTION, WEB_RULES, TAG_PROTOCOL  # noqa: F401
from .checks import error_playbook, LANG_NAMES, SCRIPTS, TR_CHARS, TR_WORDS, EN_WORDS, _CJK, _load_intents, INTENTS, intent_alt, _extend, _lang_rx, LANG_WORD_RX, _lang_counts, reply_language, CORE_TOOLS, GROUP_TOOLS, GROUPED, FENCE, CMD_START, FILE_NAME, ACTION_ECHO, CLAIMED_FILE, FOREIGN_SCRIPT, LATIN_LANGS, _LANG_FILES, ui_text, think_reply_reminder, language_rule  # noqa: F401
from .learning import _shown_tokens, real_size  # noqa: F401
from .runstate import ACTION_KINDS  # noqa: F401


OLD_STEP_MARK = "[older step shortened"


KEEP_RECENT = 6  # the latest messages of the task always go in full


def _short(text: str, head: int, tail: int, what: str) -> str:
    return f"{text[:head]}\n{OLD_STEP_MARK}: {len(text) - head - tail} characters of {what} left out to save context. " \
           f"You saw it whole when it ran and what you wrote from it then is right - run it again only for a detail " \
           f"your work so far does not have]\n{text[-tail:] if tail else ''}"


def _gone_body(text: str, path: str = "") -> str:
    """An old file body in the model's own earlier tool call. It used to keep its first 300 characters followed by the
    shortening note, and the model copied that shape into NEW files (real code, then the note): minutes of writing
    refused four times in one task. The whole body becomes one line that looks like no file at all, so there is no
    'content + note' pattern left to imitate (and a copied line is refused in a second)."""
    return (f"{OLD_STEP_MARK}: file body ({len(text)} characters) is on disk, not repeated here - read_file it before you say "
            f"what is in it{outline(path, text) if path else ''}]")


READ_TOOLS = {"read_file", "read_document"}


CHANGE_TOOLS = {"write_file", "edit_file", "delete_file"}


_RESULT_BLOCK = re.compile(r'(<result tool="([\w.-]+)" ok="(?:true|false)">\n)(.*?)(\n</result>)', re.S)


_READ_HEAD = re.compile(r"^\[([^\]\n]+?) (?:lines|satır) (\d+)-(\d+) of \d+")


_TAG_CALL = re.compile(r'<(?:tool\s+name="([\w.-]+)"|([a-z_]+))((?:\s+[\w.-]+\s*=\s*(?:"[^"\n]*"|\'[^\'\n]*\'))*)\s*/?>')


def _pkey(path: str) -> str:
    return str(path or "").replace("\\", "/").lstrip("./").lower()


def _kept_reads(messages: list[dict], first: int, budget: int) -> set:
    """Which read_file results stay whole when older steps are shortened: the newest read of each file (and range)
    that the task has not changed since, newest first, up to `budget` characters. Shortening every tool output after
    three turns took away the files the model had just read: it read style.css twelve times in 80 steps ("I need the
    class names again"), forgot, read again - the reading loop users saw in every long task."""
    if budget <= 0:
        return _Kept()
    changed: dict[str, int] = {}
    calls: dict[str, tuple[str, dict]] = {}
    reads: list[tuple[tuple, str, int]] = []  # (id, file key, size)
    for i in range(first, len(messages)):
        m = messages[i]
        for c in m.get("tool_calls") or []:
            a = c.get("arguments") if isinstance(c.get("arguments"), dict) else {}
            calls[c.get("id")] = (c.get("name"), a)
            if c.get("name") in CHANGE_TOOLS and a.get("path"):
                changed[_pkey(a["path"])] = i
        content = m.get("content") if isinstance(m.get("content"), str) else ""
        if m.get("role") == "assistant" and content:
            for t in _TAG_CALL.finditer(content):
                if (t.group(1) or t.group(2)) in CHANGE_TOOLS and (p := attrs(t.group(3)).get("path")):
                    changed[_pkey(p)] = i
        if m.get("role") == "tool" and m.get("name") in READ_TOOLS:
            name, a = calls.get(m.get("tool_call_id"), ("", {}))
            rng = json.dumps({k: v for k, v in a.items() if k != "path"}, sort_keys=True, default=str)
            reads.append(((i, None), f"{_pkey(a.get('path'))}#{rng}", len(content)))
        elif content.startswith("Tool results:") and i > first:
            prev = messages[i - 1].get("content") if isinstance(messages[i - 1].get("content"), str) else ""
            asked = [attrs(t.group(3)) for t in _TAG_CALL.finditer(prev or "") if (t.group(1) or t.group(2)) in READ_TOOLS]
            n = 0
            for j, b in enumerate(_RESULT_BLOCK.finditer(content, 0, content.rfind("</result>") + 9)):
                if b.group(2) not in READ_TOOLS:
                    continue
                head = _READ_HEAD.match(b.group(3))
                a = asked[n] if n < len(asked) else {}
                n += 1
                path = head.group(1) if head else a.get("path", "")
                rng = f"{head.group(2)}-{head.group(3)}" if head else json.dumps(
                    {k: v for k, v in a.items() if k != "path"}, sort_keys=True)
                reads.append(((i, j), f"{_pkey(path)}#{rng}", len(b.group(3))))
    keep, seen, used = _Kept(), set(), 0
    for rid, key, size in reversed(reads):
        path = key.split("#", 1)[0]
        if not path or key in seen or changed.get(path, -1) > rid[0] or used + size > budget:
            continue
        seen.add(key)
        used += size
        keep.add(rid)
    # Older copies of a read whose newest copy stays whole: shortening them takes nothing away from the model.
    keep.superseded = {rid for rid, key, _ in reads if key in seen and rid not in keep}  # type: ignore[attr-defined]
    return keep


class _Kept(set):
    superseded: set = set()


_WRITE_TAG = re.compile(r'<tool name="(?:write_file|make_doc)"([^>]*)>((?:(?!</tool>).){1500,})</tool>', re.S)


def _kept_writes(messages: list[dict], first: int, budget: int) -> set:
    """Which files the model wrote stay whole when older steps are shortened: the newest whole body of each file, newest
    first, up to `budget` characters, as (message, call id or position). Their bodies used to go first, at 6% of a 1M
    window: asked whether its pages load their style sheet, 120B answered yes from the outline of a header.php it had
    written itself without one (2026-12-24)."""
    keep, seen, used = set(), set(), 0
    if budget <= 0:
        return keep
    for i in range(len(messages) - 1, first - 1, -1):
        m = messages[i]
        for n, c in reversed(list(enumerate(m.get("tool_calls") or []))):
            a = c.get("arguments")
            if c.get("name") not in ("write_file", "make_doc") or not isinstance(a, dict) or not a.get("path"):
                continue
            size = sum(len(a[k]) for k in ("content", "body") if isinstance(a.get(k), str))
            if (p := _pkey(a["path"])) in seen or used + size > budget:
                continue
            seen.add(p)
            used += size
            keep.add((i, n))
        text = m.get("content")
        if m.get("role") == "assistant" and isinstance(text, str) and "<tool" in text:
            for n, t in reversed(list(enumerate(_WRITE_TAG.finditer(text)))):
                p = _pkey(attrs(t.group(1)).get("path"))
                if not p or p in seen or used + len(t.group(2)) > budget:
                    continue
                seen.add(p)
                used += len(t.group(2))
                keep.add((i, f"t{n}"))
    return keep


LOOKUP_TOOLS = {"read_file", "read_document", "list_dir", "search_code", "fetch_url", "use_skill", "web_search",
                "research"}  # results the model may need to get again once they were shortened


# The whole-file copy a failed edit carries ("Current content of X (copy SEARCH text exactly from here):"). It is a
# snapshot for the very next retry; older ones are out of date once the file changed and only fill the context:
# F5 (benchmark 2026-12-10) - 20+ failed edits of two small files left most of a 96K-token prompt as old copies.
FILE_COPY = re.compile(r"\nCurrent content of (\S+) \(copy SEARCH text exactly from here\):\n.*", re.S)


CARRY_HEAD = "[App note: your reasoning before the break]"  # = continuity.THINK_CARRY (no import cycle)


def drop_file_copy(body: str) -> str:
    """The failed edit's message without its file snapshot (marked, so it is done once and caches stay valid)."""
    m = FILE_COPY.search(body)
    if not m:
        return body
    return (body[:m.start()] + f"\n{OLD_STEP_MARK}: the copy of {m.group(1)} shown here is out of date - the file is in "
            "the later results; read_file it only for a part you edit]")


SHRINK_BATCH = 8  # cloud: the shortening window moves in steps of this many messages (see shrink_old_steps)


def shrink_old_steps(messages: list[dict], first: int, keep_reads: int = 0, memo: dict | None = None,
                     keep_writes: int = 0) -> int:
    """Every turn sends the whole task again, so each finished step made all later turns longer: whole files the
    model wrote (in its tool calls) and long tool outputs, read again on every call (19K -> 34K tokens in one task,
    minutes before the first token, dropped connections). Older steps keep their beginning and end; the last
    KEEP_RECENT messages stay complete. Done once per message (marked), so the shortened history stays the same
    from turn to turn (prompt caches keep working). Files the model read and has not changed since stay whole up to
    keep_reads characters (see _kept_reads), so it does not have to read them again. Returns how many lookup results
    (reads, listings, searches, pages, skills) were shortened now: the caller lets those calls run again."""
    end = len(messages) - KEEP_RECENT
    if memo is not None:
        # FINDINGS2 X2 (2026-12-11): moved one message per turn, the window rewrote one earlier message in every
        # request (a write_file body 2,697 -> 285 characters on 120B), so the provider's prompt cache ended there each
        # time. With a memo (the cloud: shortening runs every turn) the boundary moves only every SHRINK_BATCH
        # messages, and nothing is rewritten between two moves: a few turns of a slightly longer prompt that stays
        # cached, instead of a cache miss on every turn.
        end = first + max(0, end - first) // SHRINK_BATCH * SHRINK_BATCH
        if memo.get("end") == end:
            return 0
        memo["end"] = end
    kept = _kept_reads(messages, first, keep_reads)
    mine = _kept_writes(messages, first, keep_writes)
    lost = 0
    # How much of an old tool output stays: 1.1K characters on a small window, up to 16K on a large one (a 1M window
    # cut system_info to 1.1K; the model then thought it had "invented" the values and ran everything again).
    room = max(1100, min(16000, (keep_reads or 0) // 5))
    head, tail = int(room * 0.65), room - int(room * 0.65)
    for i, m in enumerate(messages[first:max(first, end)], first):
        content = m.get("content")
        if isinstance(content, str) and m.get("role") == "user" and content.startswith(CARRY_HEAD) \
                and OLD_STEP_MARK not in content and len(content) > 1200:
            # F6 (benchmark 2026-12-10): the reasoning carried over a broken request (9.5K characters: the model had
            # drafted whole files in it) stayed in every later request of the task. Once acted on, its start stays.
            m["content"] = _short(content, 900, 0, "your earlier reasoning (already acted on)")
            continue
        if isinstance(content, str) and m.get("role") == "tool" and m.get("name") in ("edit_file", "write_file") \
                and OLD_STEP_MARK not in content and FILE_COPY.search(content):
            m["content"] = drop_file_copy(content)  # F5, native path: the same old snapshot
            continue
        if isinstance(content, str) and content.startswith("Tool results:") and len(content) > 1800:
            # per result: a read that stays is left whole, the other outputs of the same turn are shortened
            def one(b: re.Match, _i=i) -> str:
                nonlocal lost
                j = one.n
                one.n += 1
                body = b.group(3)
                if OLD_STEP_MARK not in body and b.group(2) in ("edit_file", "write_file", "append_file") \
                        and FILE_COPY.search(body):
                    return b.group(1) + drop_file_copy(body) + b.group(4)  # F5: an old snapshot of a file
                if (_i, j) in kept or OLD_STEP_MARK in body:
                    return b.group(0)
                if b.group(2) in ("read_file", "read_document") and len(body) > 1500:
                    # F5: a read not kept is out of date (the file changed since) or over the read budget: shortened
                    # like the same read in a native tool message, not left whole because it is under `room`.
                    # FINDINGS2 step 7 (2026-12-11): an older copy of a file read again (and still whole in its
                    # newer read) is not lost. Counted, every repeat of one read shortened the copy before it, the
                    # context epoch moved on each turn, and 44 identical reads of api/server.py were never seen as a
                    # loop by the round guard (EVREN, l3_rest_api, until the 60-turn budget).
                    lost += (_i, j) not in kept.superseded
                    return b.group(1) + _short(body, 700, 400, "this tool output") + b.group(4)
                if len(body) <= room + 400:
                    return b.group(0)
                lost += b.group(2) in LOOKUP_TOOLS
                return b.group(1) + _short(body, head, tail, "this tool output") + b.group(4)
            one.n = 0
            if _RESULT_BLOCK.search(content):
                m["content"] = _RESULT_BLOCK.sub(one, content)
            elif OLD_STEP_MARK not in content:
                if len(content) > room + 400:
                    m["content"] = _short(content, head, tail, "this tool output")
                    lost += 1
            continue
        if isinstance(content, str) and len(content) > 1800 and OLD_STEP_MARK not in content:
            if m.get("role") == "tool":
                stale_read = m.get("name") in ("read_file", "read_document")  # a read not kept = the file changed since
                if (i, None) not in kept and (stale_read or len(content) > room + 400):
                    m["content"] = (_short(content, 700, 400, "this tool output") if stale_read
                                    else _short(content, head, tail, "this tool output"))
                    lost += m.get("name") in LOOKUP_TOOLS and (i, None) not in kept.superseded
            elif m.get("role") == "assistant":
                # tag protocol: file contents inside <tool name="write_file" ...>...</tool>
                spots = {t.start(): (i, f"t{n}") for n, t in enumerate(_WRITE_TAG.finditer(content))}
                m["content"] = re.sub(
                    r'(<tool name="(?:write_file|make_doc|edit_file)"[^>]*>)(.{1500,}?)(</tool>)',
                    lambda x: x.group(0) if spots.get(x.start()) in mine else x.group(1) + _gone_body(
                        x.group(2), attrs(x.group(1)[5:-1]).get("path", "")) + x.group(3),
                    content, flags=re.S)
        for n, c in enumerate(m.get("tool_calls") or []):
            args = c.get("arguments")
            if (i, n) in mine:
                continue
            if c.get("name") in ("write_file", "make_doc", "edit_file", "append_file") and isinstance(args, dict):
                for k in ("content", "body", "new", "new_string", "text"):
                    v = args.get(k)
                    if isinstance(v, str) and len(v) > 1500 and OLD_STEP_MARK not in v:
                        c["arguments"] = {**args, k: _gone_body(v, str(args.get("path") or ""))}
                        args = c["arguments"]
    return lost


TRAIL_MIN_WINDOW = 400_000  # models with at least this window get the earlier tasks' tool traffic back
TRAIL_WHOLE_CHARS = 200_000  # the least a big window gives the earlier tasks' tool traffic (~55K tokens)
TRAIL_MAX_CHARS = 2_400_000  # a task's tool traffic larger than this is not kept (the summary path takes over)


def trail_room(info: dict) -> int:
    """Characters of earlier tasks' tool calls and results a model gets again, not only the answers. A big window: all
    of it (before 2026-12-20 each new message started with the file names only, and a 1M model rewrote a 30-file site
    from memory it did not have). A smaller one: a share of its window. With none at all, a local model saw only its
    own finished answers and wrote the next one the same way: "I wrote and ran it, here is the output", twice in a
    row, with no tool called (glm4.7-flash, 2026-12-22)."""
    window = float(info.get("current") or 0)
    if window >= TRAIL_MIN_WINDOW:
        # a quarter of the window. A fixed 200,000 characters was 6% of a 1M window: after ten pages every file body of
        # the earlier messages was taken out at once, at 62K of 1,000,000 tokens (2026-12-24)
        return max(TRAIL_WHOLE_CHARS, int(window * 0.9))
    if not info.get("local") and window >= 100_000:
        return int(window * 0.9)
    # characters: about a third of the window. It was a tenth, so that a CPU has less to read: one task with long thoughts
    # was over it, and the next message knew the names of its files only (gpt-oss 20B, 2026-12-24). Left out, the start of
    # the request changes and is read again; kept, the server has it in its cache and reads nothing.
    return int(window * 1.2)


def _worked(msgs: list[dict]) -> list[dict]:
    """A task's traffic without the attempts that called nothing (an answer the app sent back with a note): kept, they
    are an example of answering without doing the work."""
    out: list[dict] = []
    for m in msgs:
        note = m.get("role") == "user" and str(m.get("content") or "").startswith("[App note")
        if note and out and out[-1].get("role") == "assistant" and not out[-1].get("tool_calls") \
                and not _CALL_TAG.search(str(out[-1].get("content") or "")):
            out.pop()
            continue
        out.append(m)
    return out


_CALL_TAG = re.compile(r"<(?:tool|tool_call|function_call|invoke)\b|```(?:tool|json)")


def _fitting(kept: dict[int, list[dict]], room: int) -> dict[int, list[dict]]:
    """The tasks (oldest first) whose traffic fits. Over the room, everything before the newest goes at once and the
    count starts again: the start of the request then stays the same for several tasks (a local server reads from the
    first changed character on)."""
    held: dict[int, list[dict]] = {}
    size = 0
    for i, tr in kept.items():
        n = len(json.dumps(tr, ensure_ascii=False))
        if n > room:  # one large task: its file bodies and long results shortened
            # its thoughts go first (they are what is least needed later), then the long bodies
            tr = [{k: v for k, v in m.items() if k not in ("reasoning", "think_back", "thinking_blocks")} for m in json.loads(json.dumps(tr))]
            n = len(json.dumps(tr, ensure_ascii=False))
        if n > room:
            shrink_messages(tr, keep_last=0, keep_writes=room // 2)
            n = len(json.dumps(tr, ensure_ascii=False))
        if size + n > room:
            held, size = {}, 0
        if n <= room:
            held[i], size = tr, size + n
    return held


def text_in_view(messages: list[dict], text: str) -> bool:
    """The whole text stands in the conversation the model reads now (a file it wrote or read, also in an earlier task)."""
    t = (text or "").replace("\r\n", "\n").strip()
    if not t:
        return False
    escaped = json.dumps(t, ensure_ascii=False)[1:-1]  # inside the JSON arguments of a native call
    for m in messages:
        if t in str(m.get("content") or "").replace("\r\n", "\n"):
            return True
        for c in m.get("tool_calls") or []:
            args = (c.get("function") or c).get("arguments")
            if escaped in (args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)):
                return True
    return False


def _trail_file(session_id: str, msg_id: int) -> Path:
    return sessions.path(session_id, create=False) / "trails" / f"{int(msg_id)}.json"


def save_trail(session_id: str, msg_id: int, model: str, msgs: list[dict]) -> None:
    """Keep a finished task's tool traffic (its messages after the user's request, without the final answer)."""
    try:
        rows = []
        for m in msgs:
            c = m.get("content")
            if isinstance(c, list):  # images are not kept: their text parts are
                c = "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
            rows.append({**m, "content": c if isinstance(c, str) else ""})
        while rows and rows[-1].get("role") == "assistant" and not rows[-1].get("tool_calls"):
            rows.pop()  # the answer itself is the stored message
        if not msg_id or not rows:
            return
        text = json.dumps({"model": model, "messages": rows}, ensure_ascii=False, default=str)
        if len(text) > TRAIL_MAX_CHARS:
            return
        f = _trail_file(session_id, msg_id)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    except (OSError, ValueError, TypeError):
        pass


def _trail(session_id: str, msg_id: int, model: str) -> list[dict]:
    """That task's tool traffic. Another model gets it too when both use function calling: a chat whose model was changed
    (by the user, or by the app at an empty quota) knew only the answers from then on, none of the files. A model that
    speaks another tool format does not: it would copy the wrong one."""
    try:
        d = json.loads(_trail_file(session_id, msg_id).read_text(encoding="utf-8"))
        rows = d["messages"] if isinstance(d.get("messages"), list) else []
    except (OSError, ValueError, KeyError, TypeError):
        return []
    if d.get("model") == model or not rows:
        return rows
    calls = [m for m in rows if m.get("tool_calls")]
    if not calls or any(_CALL_TAG.search(str(m.get("content") or "")) for m in rows if m.get("role") == "assistant") \
            or not router.native_tools(model, {}):
        return []
    # without what only the other model's server understands: its thoughts and its signed call fields
    return [{**{k: v for k, v in m.items() if k not in ("reasoning", "think_back", "thinking_blocks", "tool_calls")},
             **({"tool_calls": [{k: c[k] for k in ("id", "name", "arguments") if k in c} for c in m["tool_calls"]]}
                if m.get("tool_calls") else {})} for m in rows]


def _ended(meta: str | None) -> str:
    """Programs that stopped with that task: the model went on as if its server still answered (10 s of silence and a
    debugging turn at the start of the next task, 2026-12-24)."""
    if '"ended"' not in (meta or ""):
        return ""
    try:
        names = [n for s in json.loads(meta).get("steps") or [] for n in (s.get("data") or {}).get("ended") or []]
    except (ValueError, AttributeError, TypeError):
        return ""
    return f"\n\n[App note: stopped at the end of this task: {'; '.join(names[:4])}. Start it again when you need it.]" if names else ""


def _history(session_id: str, before_id: int | None = None, limit: int = HISTORY_MESSAGES,
             stepped: bool = False, sent: bool | None = None, trails: str = "",
             room: int = TRAIL_WHOLE_CHARS) -> list[dict]:
    """Messages after the last compression point, preceded by the stored summary. stepped: the window moves in
    steps (every chat, see KV plan 1.6); otherwise exactly the last `limit` messages, as before. trails: the model
    that asks, when it gets the earlier tasks' tool traffic, room: how much of it (trail_room)."""
    sess = db.query("SELECT summary, summary_upto FROM sessions WHERE id=?", (session_id,))
    summary, upto = (sess[0]["summary"], sess[0]["summary_upto"] or 0) if sess else (None, 0)
    # KV plan 1.6 (2026-12-10): the window moves in steps, not by one task at a time. A window that
    # dropped its oldest message at every task changed the start of the history (and the digest before it) every
    # time, so a local server read the whole history again at every new task. Stepped, it keeps `limit` to
    # `limit + step - 1` messages and moves by `step` at once: the prompt start stays the same for step/2 tasks.
    # Cloud chats too since 2026-12-22: a provider's prompt cache works the same way. From the 16th task on, a chat that
    # moved by one task had 1-34% of its history served from the cache instead of 100% (30 tasks: 229K characters read
    # again, stepped 59K).
    step = history_step(limit) if stepped else 1
    total = db.query("SELECT COUNT(*) AS c FROM messages WHERE session_id=? AND id>? AND id<? "
                     "AND role IN ('user','assistant')", (session_id, upto, before_id or 1 << 62))
    total = int(total[0]["c"]) if total else 0
    drop = (max(0, total - limit) // step) * step
    rows = db.query("SELECT id, role, content, meta FROM messages WHERE session_id=? AND id>? AND id<? "
                    "AND role IN ('user','assistant') ORDER BY id DESC LIMIT ?",
                    (session_id, upto, before_id or 1 << 62, total - drop)) if total - drop > 0 else []
    msgs = []
    kept = {r["id"]: tr for r in reversed(rows)
            if trails and r["role"] == "assistant" and (tr := _worked(_trail(session_id, r["id"], trails)))}
    if room < TRAIL_WHOLE_CHARS:
        kept = _fitting(kept, room)
    sizes = {i: len(json.dumps(tr, ensure_ascii=False)) for i, tr in kept.items()}
    over = sum(sizes.values()) - max(room, TRAIL_WHOLE_CHARS)
    last_answer = next((r["id"] for r in rows if r["role"] == "assistant"), None)  # rows are newest first
    for r in reversed(rows):
        content = r["content"] or ""
        if r["role"] == "assistant":
            if tr := kept.get(r["id"]):
                # The last task comes back whole (the work goes on from it); earlier ones lighter: the bodies of the
                # files they wrote become outlines and long results are clipped. The project map in the prompt says
                # what every file holds now, so nothing has to be guessed and the tokens stay low. While all of it is
                # small it stays as it was sent: rewritten at every message, the provider read the whole chat again
                # each time (EVREN, 2026-12-22: 11,136 of 21,624 tokens from its cache) and the meter fell on its own.
                # Over the room the oldest go first, and only as many as needed.
                if r["id"] != last_answer and over > 0:
                    tr = json.loads(json.dumps(tr))
                    shrink_messages(tr, keep_last=0)
                    over -= sizes[r["id"]] - len(json.dumps(tr, ensure_ascii=False))
                msgs.extend(tr)
            else:
                content += _action_log(r["meta"])
            content += _ended(r["meta"])
        elif (stepped if sent is None else sent) and (as_sent := _sent_request(r["meta"])):
            # the request as it went to the model (see save_sent_request): the start of the next one stays the same
            content = as_sent
        if content.strip():
            msgs.append({"role": r["role"], "content": content})
    if rows and (drop > 0 or (not stepped and len(rows) >= limit)):
        # Messages older than the window that no summary covers yet were simply left out: the model forgot them
        # without a trace (after 12 messages on a local model, 30 on a cloud one). They stay as a short digest until
        # the next summary takes them in (see _fold_overflow).
        older = db.query("SELECT role, content FROM messages WHERE session_id=? AND id>? AND id<? "
                         "AND role IN ('user','assistant') ORDER BY id DESC LIMIT ?",
                         (session_id, upto, rows[-1]["id"], OVERFLOW_DIGEST))
        # The user's own words nearly whole: the rules of the project stand there ("money is always in kurus, the code is
        # 3 letters and 4 digits"), and cut at 320 characters they were gone until the next summary (Bulgu 62). The
        # answers only as a line; when all of it is too long, the answers give way first.
        total, texts = (14000 if room >= TRAIL_WHOLE_CHARS else 7000), []
        for r in older:  # newest first
            if text := re.sub(r"\s+", " ", r["content"] or "").strip():
                texts.append((r["role"], text))
        for own, answer in ((1500, 320), (1500, 100), (600, 60), (320, 0)):
            lines = [f"{role.upper()}: {text[:cut]}{'…' if len(text) > cut else ''}" for role, text in texts
                     if (cut := own if role == "user" else answer)]
            if sum(map(len, lines)) <= total:
                break
        while sum(map(len, lines)) > total:
            lines.pop()  # the oldest
        if lines:
            msgs = [{"role": "user", "content": f"{DIGEST_TAG}\n" + "\n".join(reversed(lines))},
                    {"role": "assistant", "content": "OK."}] + msgs
    if summary:
        msgs = [{"role": "user", "content": f"{SUMMARY_TAG}\n{SUMMARY_RULE}\n{summary}"},
                {"role": "assistant", "content": "OK."}] + msgs
    return msgs


# Sorun 61: a summary in the user role was answered as if it were the new request, and an old state in it won over a
# later message.
SUMMARY_RULE = ("(Background, not a request. The user's newest message decides what to do now; where a later message "
                "or the file on disk differs from this summary, the later one is right.)")


def stored_stat(session_id: str, key: str):
    row = db.query("SELECT context_stats FROM sessions WHERE id=?", (session_id,))
    try:
        return json.loads(row[0]["context_stats"] or "{}").get(key) if row else None
    except (ValueError, AttributeError):
        return None


def stored_mark(session_id: str, model: str = "") -> list | None:
    """The chat's last request the provider counted: [model, our estimate, the real count, our estimate of its fixed
    part without the task context, the size of a whole task context with the working-memory map] (learning.real_size); None when there is none or
    it belongs to another model."""
    mark = stored_stat(session_id, "_mark")
    return mark if mark and len(mark) == 5 and (not model or mark[0] == model) else None


def next_request(session_id: str, model: str, static: dict, info: dict,
                 mark: list | None = None, history: list[dict] | None = None) -> tuple[int, dict]:
    """(tokens the next message will carry, its parts): the history exactly as the next task sends it plus the fixed
    part (static: system, tools, skills... already in the provider's units). One count for every place that shows it,
    so the meter, its parts and a compression step never disagree (Sorun 61, 2026-12-19)."""
    local = bool(info.get("local"))  # the same choices as run_chat
    hist = history if history is not None else _history(
        session_id, None, LOCAL_HISTORY if local else HISTORY_MESSAGES, stepped=True,
        sent=True, trails=model, room=trail_room(info))
    mark = mark or stored_mark(session_id, model)
    if mark and mark[0] == model:
        # The task context travels with the request it was sent with: counted there while that request is in the
        # history, else the next message carries it again (see context_delta).
        given = any(m["role"] == "user" and context_delta.whole(m) for m in hist)
        used = real_size(mark[3] + (0 if given else mark[4]) + estimate_tokens(hist), model, mark)
    else:
        mark = None
        used = _shown_tokens(estimate_tokens(hist), model) + int(sum(static.values()))
    return used, {**context_breakdown(static, hist, used), "_next_estimate": used, **({"_mark": mark} if mark else {})}


FIXED_PARTS = ("system", "tools", "skills", "notes", "project", "state")


def stored_static(session_id: str) -> dict:
    """The fixed part of the chat's last request, from its stored breakdown."""
    row = db.query("SELECT context_stats FROM sessions WHERE id=?", (session_id,))
    try:
        stats = json.loads(row[0]["context_stats"] or "{}") if row else {}
    except ValueError:
        stats = {}
    return {k: int(v) for k, v in stats.items() if k in FIXED_PARTS}


def context_changed(session_id: str, **extra) -> None:
    """The stored context of a chat changed outside a task (a compression in the background): the open page reads it."""
    from ..events import bus
    bus.publish("session", "context", {"session_id": session_id, **extra})


OVERFLOW_DIGEST = 40  # older messages kept as one-line digests until a summary covers them


def save_sent_request(msg_id: int, sent: list[dict], at: int) -> None:
    """B12: keep a task's request as the local model read it in the task's first turn (the message at index at-1 of
    the outgoing list), so later tasks send the same bytes and a local server reuses everything up to its end."""
    try:
        if not msg_id or not (0 <= at - 1 < len(sent)) or sent[at - 1].get("role") != "user":
            return
        content = sent[at - 1].get("content")
        if not isinstance(content, str) or not content:
            return
        rows = db.query("SELECT meta FROM messages WHERE id=?", (msg_id,))
        if not rows:
            return
        meta = json.loads(rows[0]["meta"] or "{}")
        meta["sent"] = content
        db.execute("UPDATE messages SET meta=? WHERE id=?", (json.dumps(meta, ensure_ascii=False), msg_id))
    except (ValueError, TypeError, OSError):
        pass


def _sent_request(meta: str | None) -> str:
    try:
        v = json.loads(meta or "{}").get("sent")
        return v if isinstance(v, str) else ""
    except (ValueError, TypeError, AttributeError):
        return ""


def history_step(limit: int) -> int:
    """How many messages the history window moves at once (even: it keeps starting at a user message)."""
    return max(2, (limit // 2) // 2 * 2)


DIGEST_TAG = "[Earlier messages of this conversation, shortened (older than the ones below)]"


def _overflow(session_id: str, before_id: int | None, limit: int) -> int:
    """How many messages are older than the history window and not in the summary yet."""
    row = db.query("SELECT COUNT(*) AS c FROM messages WHERE session_id=? AND id<? AND role IN ('user','assistant') "
                   "AND id>(SELECT COALESCE(summary_upto, 0) FROM sessions WHERE id=?)",
                   (session_id, before_id or 1 << 62, session_id))
    return max(0, (row[0]["c"] if row else 0) - limit)


def _action(s: dict) -> str:
    failed =" (failed)" if s.get("status") == "error" else ""
    data = s.get("data") or {}
    if s.get("kind") == "delegate":  # another model of the pool answered a sub-task
        return f"ask_model: another model ({s.get('title') or 'none'}) answered a sub-task{failed}"
    if s.get("kind") == "team" and data.get("members"):  # real team: every member's agent and model
        return "team of agents: " + ", ".join(
            f"{c.get('title')} (stage {c.get('stage', 1)}, model {c.get('model') or 'none'}, {c.get('state')})"
            for c in data["members"]) + failed
    if s.get("kind") == "document" and data.get("source"):  # where its editable text is, and what it really holds
        return (f"document {s['title']}{failed} (source text: {data['source']}; images inside: {data.get('images', 0)})")
    return f"{s['kind']} {s['title']}{failed}"


def _action_log(meta: str | None) -> str:
    """Compact record of what an earlier turn did with tools, so 'continue' resumes exactly where it stopped
    (the visible answer alone may be empty when a run was interrupted)."""
    try:
        m = json.loads(meta or "{}")
    except json.JSONDecodeError:
        return ""
    acts = [_action(s) for s in m.get("steps") or [] if s.get("kind") in ACTION_KINDS]
    if not acts:
        return ""
    status = m.get("status") or "ok"
    unfinished = "" if status == "ok" else f"; run ended early: {status}, the task may be unfinished"
    by = f" (main model {m['model']})" if m.get("model") else ""
    return f"\n\n[Tool actions in this turn{by}: {'; '.join(acts[-40:])}{unfinished}]"


def _tag_call(c: dict) -> str:
    """A native tool call written in the tag protocol (for a model that uses tags)."""
    spec = TOOLS.get(c.get("name") or "")
    args = c.get("arguments") if isinstance(c.get("arguments"), dict) else {}
    main = spec.main if spec else None
    body = args.get(main, "") if main else ""

    def attr(k: str, v) -> str:
        # 25b/25e (2026-12-10): the same arguments whichever path wrote them. A double quote inside a value (a JSON
        # list, a query with "...") broke the tag and the call read back differently: written as &quot; (the parser
        # unescapes it), and & itself as &amp; so a literal "&quot;" stays what it was.
        s = (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)).replace("\n", " ")
        return f' {k}="{s.replace("&", "&amp;").replace(chr(34), "&quot;")}"'
    attrs = "".join(attr(k, v) for k, v in args.items() if k != main and v is not None)
    return f'<tool name="{c.get("name")}"{attrs}>{body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)}</tool>'


APP_LABEL = "[App note - from the application, not from the user]"
_APP_START: tuple | None = None


def _app_starts() -> tuple:
    """How the app's own notes begin: its English marks and the same mark in every language file."""
    global _APP_START
    if _APP_START is None:
        from ..config import ROOT
        marks = {"[App note]", "[From the app, not the user]"}
        for f in (ROOT / "languages").glob("*.json"):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for k in ("ai_job_finished", "ai_job_finished_live", "ai_job_running", "ai_job_stuck", "ai_job_stopped", "ai_quota_resumed", "ai_backup_goes_on", "ai_auto_resumed"):
                if m := re.match(r"\[[^\]\n]{3,80}\]", str(d.get(k) or "")):
                    marks.add(m.group(0))
        _APP_START = tuple(marks)
    return _APP_START


def _label_app(messages: list[dict]) -> list[dict]:
    """Sorun 41 (2026-12-19): notes of the app travel in the user role (providers have no other one); models answered
    "the user is asking me to summarise". Every such message carries the same plain label when it is sent."""
    starts = _app_starts()
    out = []
    for m in messages:
        c = m.get("content")
        if m.get("role") == "user" and isinstance(c, str) and (mark := next((s for s in starts if c.startswith(s)), "")):
            m = {**m, "content": APP_LABEL + c[len(mark):]}
        out.append(m)
    return out


def _for_model(messages: list[dict], model: str, native: bool) -> list[dict]:
    return _label_app(_readable(messages, model, native))


def _readable(messages: list[dict], model: str, native: bool) -> list[dict]:
    """The conversation as this model can read it. A task can change model or protocol on the way (a busy provider, a
    quota, a provider that rejects function calling): earlier native tool calls are then shown in the tag protocol
    (many servers reject tool messages when no tools are declared), and parts only their own model understands
    (signed thinking blocks, thought signatures) are left out for the others. The stored conversation is untouched."""
    if native:
        out = []
        for m in messages:
            if m.get("tool_calls") and m.get("by") and m["by"] != model and (m.get("thinking_blocks") or any(
                    c.get("extra") for c in m["tool_calls"])):
                m = {k: v for k, v in m.items() if k != "thinking_blocks"}
                m["tool_calls"] = [{k: v for k, v in c.items() if k != "extra"} for c in m["tool_calls"]]
            out.append(m)
        return out
    if not any(m.get("tool_calls") or m["role"] == "tool" for m in messages):
        return messages
    out, results = [], []

    def flush() -> None:
        if results:
            out.append({"role": "user", "content": "Tool results:\n" + "\n".join(results)})
            results.clear()
    for m in messages:
        if m["role"] == "tool":
            ok = "false" if m.get("ok") is False else "true"
            results.append(f'<result tool="{m.get("name") or "tool"}" ok="{ok}">\n{m.get("content") or ""}\n</result>')
            continue
        flush()
        if m.get("tool_calls"):
            text = ((m.get("content") or "").strip() + "\n" if (m.get("content") or "").strip() else "") + "\n".join(
                _tag_call(c) for c in m["tool_calls"])
            out.append({"role": "assistant", "content": text})
        else:
            out.append(m)
    flush()
    return out


def estimate_tokens(messages: list[dict]) -> int:
    """Tokens of a message list (real tokenizer), counting tool-call arguments (whole files) too."""
    return sum(tokens.count(m.get("content") if isinstance(m.get("content"), str) else "")
               + (tokens.count(json.dumps(m["tool_calls"], ensure_ascii=False)) if m.get("tool_calls") else 0)
               + (tokens.count(m.get("reasoning") or "") if m.get("think_back") else 0)  # sent back with its calls
               + 4 + 1000 * len(m.get("images") or []) for m in messages)


SHRUNK = "[{n} characters omitted to save context; read_file shows the current file]"


def outline(path: str, text: str, size: int = 700) -> str:
    """What a written file offers the rest of the project, for the place its body is taken out of the context: its
    functions and classes with their parameters, the ids and classes of a page, a style sheet's selectors. Without it
    a model forgot what it had written itself and called names that were not there (user, 2026-12-20)."""
    try:
        from ..tools import syntax
        p = Path(path or "x.txt")
        rows = text.split("\n")
        parts = [re.sub(r"\s+", " ", rows[a - 1].strip())[:90] for a, _, _, _ in (syntax.definitions_of(p, text.encode()) or [])
                 if 0 < a <= len(rows)]
        if p.suffix.lower() in (".html", ".htm", ".php", ".vue", ".svelte", ".jsx", ".tsx"):
            ids = dict.fromkeys(re.findall(r"""\bid=["']([\w:-]+)""", text))
            refs = dict.fromkeys(re.findall(r"""\b(?:src|href)=["']([^"'#?]+\.(?:js|css|html|php))""", text))
            parts += [" ".join("#" + i for i in ids)] if ids else []
            parts += ["uses " + ", ".join(refs)] if refs else []
        elif p.suffix.lower() in (".css", ".scss", ".less"):
            parts += [" ".join(dict.fromkeys(re.findall(r"(?m)^\s*([#.][\w-]+)", text)))]
        body = "; ".join(x for x in parts if x)
    except Exception:  # noqa: BLE001 - only a hint
        body = ""
    return f". It holds: {body[:size]}" if body else ""


def shrink_messages(messages: list[dict], keep_last: int, keep_reads: int = 0, keep_writes: int = 0) -> bool:
    """Context relief inside a long task: file bodies sent with earlier tool calls and long earlier tool results
    are replaced by short notes (the files are on disk). The last `keep_last` messages stay intact, and so do the
    newest unchanged reads of each file up to `keep_reads` characters (see _kept_reads): clipping them to 1200
    characters made the model forget the files it had just read and read them again and again."""
    changed = False
    kept = _kept_reads(messages, 0, keep_reads)
    mine = _kept_writes(messages, 0, keep_writes)

    def clip_block(b: re.Match, _i: int) -> str:
        j = clip_block.n
        clip_block.n += 1
        body = b.group(3)
        if (_i, j) in kept or len(body) <= 1500:
            return b.group(0)
        return b.group(1) + clip(body, 1200) + b.group(4)
    for i, m in enumerate(messages[:max(0, len(messages) - keep_last)]):
        if m.get("tool_calls"):
            calls = []
            for n, c in enumerate(m["tool_calls"]):
                args = dict(c["arguments"])
                for k in ("content", "body") if (i, n) not in mine else ():
                    if isinstance(args.get(k), str) and len(args[k]) > 600:
                        args[k] = SHRUNK.format(n=len(args[k]))[:-1] + outline(str(args.get("path") or ""), args[k]) + "]"
                        changed = True
                calls.append({**c, "arguments": args})
            messages[i] = {**m, "tool_calls": calls}
        content = m.get("content") or ""
        if m["role"] == "tool" or content.startswith("Tool results:"):
            if m["role"] == "tool" and (i, None) in kept:
                continue
            if content.startswith("Tool results:") and kept and _RESULT_BLOCK.search(content):
                clip_block.n = 0
                new = _RESULT_BLOCK.sub(lambda b, _i=i: clip_block(b, _i), content)
                if new != content:
                    messages[i] = {**messages[i], "content": new}
                    changed = True
            elif len(content) > 1500:
                messages[i] = {**messages[i], "content": clip(content, 1200)}
                changed = True
        elif m["role"] == "assistant" and "<tool" in content and len(content) > 1500:
            spots = {t.start(): (i, f"t{n}") for n, t in enumerate(_WRITE_TAG.finditer(content))}
            new = re.sub(r'(<tool name="write_file"[^>]*>)(.{600,}?)(</tool>)',
                         lambda g: g.group(0) if spots.get(g.start()) in mine else g.group(1) + SHRUNK.format(n=len(g.group(2)))[:-1] + outline(
                             (re.search(r'path="([^"]+)"', g.group(1)) or [None, ""])[1], g.group(2)) + "]" + g.group(3),
                         content, flags=re.S)
            if new != content:
                messages[i] = {**messages[i], "content": new}
                changed = True
    return changed


def forget_reads(ctx, messages: list[dict]) -> None:
    """After a trim: only the reads whose text is really gone from the conversation may be asked for again. All of them
    were forgotten, also the files the model had read whole one step before; its next write was then refused with "has
    not been read in this task", and it read and wrote the same files again (120B in a 16K window, 2026-12-21)."""
    seen = [str(m.get("content") or "").replace("\r\n", "\n") for m in messages
            if m.get("role") == "tool" or str(m.get("content") or "").startswith("Tool results:")]
    for key in list(ctx.read_seen):
        path, _, part = key.partition("#")
        try:
            text = Path(path).read_text("utf-8", errors="replace").replace("\r\n", "\n")
        except OSError:
            text = ""
        if part:
            a, _, b = part.partition("-")
            text = "\n".join(text.split("\n")[int(a) - 1:int(b or a)])
        if not text.strip() or not any(text.strip() in s for s in seen):
            del ctx.read_seen[key]
            ctx.__dict__.setdefault("read_gone", set()).add(path)


COMPRESS_PROMPT = """Summarize the conversation below for your own future reference. It replaces the original messages.
Keep EVERYTHING needed to continue without hallucinating: user goals and constraints, decisions, file paths created or
changed, commands run and their results, errors and fixes, open tasks, and exact names/values. Use concise bullets in
the conversation's language. Do not invent anything: only facts written below. The bracketed "[Tool actions ...]" lines
are the app's exact record of what ran; keep those actions as plain bullet points (do not copy the bracketed lines
themselves), and never list an action, file or result that is not there.
Order: the user's goal and rules; what is done (with the proof seen); what is open or failed; files, exact names and
values. Where a previous summary and a later message differ, keep only the later state.
Mark unfinished or failed work as such. Output only the summary (no reasoning, no preamble)."""


def summary_model(model: str, local: bool) -> str:
    """KV plan 1.4 (user decision 2026-12-10): a local chat's summary is written by the cloud side model (the one that
    already writes chat titles) when one is set up: on a CPU the summary cost minutes of prompt reading and pushed the
    chat out of the local server's cache. Settings context.local_summary = "local" keeps it on the local model."""
    if not local or str((load_settings().get("context") or {}).get("local_summary") or "side") == "local":
        return model
    return router.side_model() or model


async def compress(session_id: str, model: str, cancel: asyncio.Event | None = None,
                   keep_recent: int | None = None, before_id: int | None = None, target: float | None = None) -> dict:
    """Summarize older messages. The `keep_recent` latest stay verbatim, fewer when they alone are larger than
    `target` tokens (a few very long messages must still shrink). Messages from `before_id` on (the request being
    answered) are never summarized."""
    keep = load_settings()["context"].get("keep_recent", 6) if keep_recent is None else keep_recent
    sess = db.query("SELECT summary, summary_upto FROM sessions WHERE id=?", (session_id,))[0]
    rows = db.query("SELECT id, role, content, meta FROM messages WHERE session_id=? AND id>? "
                    "AND role IN ('user','assistant') ORDER BY id", (session_id, sess["summary_upto"] or 0))
    # The summary must know what really ran (files written, commands, searches), not only what was said: the
    # answers alone leave the actions out and the model would later re-do or invent them.
    rows = [{**r, "content": (r["content"] or "") + (_action_log(r["meta"]) if r["role"] == "assistant" else "")}
            for r in rows]
    if before_id:
        rows = [r for r in rows if r["id"] < before_id]
    if target:
        while keep and sum(tokens.count(r["content"] or "") for r in rows[-keep:]) > target:
            keep -= 1
    while keep and len(rows) >= keep and rows[-keep]["role"] == "assistant":
        keep -= 1  # the kept part starts with a request: an answer alone has lost its question (and two answers in a row)
    old = rows[:-keep] if keep else rows
    if not old:
        return {"compressed": 0}
    info = await router.context_info(model)
    local = bool(info["local"])
    static = stored_static(session_id)
    before, _ = next_request(session_id, model, static, info)
    # Long messages keep their start and end; the whole transcript fits well inside the summarizing model's window.
    # A very long chat is folded in up to four passes: with the floor per message alone, 300 messages made a request of
    # 170K tokens, over the window it had to fit in.
    writer = summary_model(model, local)
    room, passes = int(info["current"] * 1.6), 1 if local and writer == model else 4
    per = max(500 if local else 2000, room // len(old))
    if per * len(old) > room * passes:
        per = max(200, room * passes // len(old))
    batches, size = [[]], 0
    for r in old:
        line = f"{r['role'].upper()}: {clip(r['content'] or '', per)}"
        if batches[-1] and size + len(line) > room and len(batches) < passes:
            batches.append([])
            size = 0
        batches[-1].append(line)
        size += len(line)
    opts = {"num_ctx": info["current"], "think": False, "effort": "off", "max_tokens": 768} if info["local"] else {}
    last_user = next((r["content"] for r in reversed(rows) if r["role"] == "user"), "")
    lang = reply_language(last_user, load_settings().get("language"))
    summary = sess["summary"] or ""
    for lines in batches:
        prompt = [{"role": "system", "content": COMPRESS_PROMPT + f"\nWrite the summary in {LANG_NAMES.get(lang, lang)}."},
                  {"role": "user", "content": (f"Previous summary:\n{summary}\n\n" if summary else "") + "\n\n".join(lines)}]
        new = ""
        if writer != model:
            try:
                new = (await router.complete(writer, prompt, {"think": False, "effort": "off", "max_tokens": 3000},
                                             cancel)).strip()
            except ProviderError:
                new = ""  # quota, network: the local model writes it after all
        if not new:
            new = (await router.complete(model, prompt, opts, cancel)).strip()
        if not new:
            raise ProviderError("empty", "The model returned an empty summary")
        summary = new
    if len(old) <= 12 and tokens.count(summary) >= tokens.count(sess["summary"] or "") + sum(
            tokens.count(r["content"] or "") for r in old):
        return {"compressed": 0}  # a short chat: its summary would be longer than the messages it replaces
    db.execute("UPDATE sessions SET summary=?, summary_upto=? WHERE id=?", (summary, old[-1]["id"], session_id))
    # The meter counts what the next turn sends: the history plus the fixed part (system prompt, tool definitions,
    # skills) from the last turn's breakdown; the history alone made it drop to a fraction and jump back later.
    # Its parts are stored with it: the panel showed the new total over the parts (and the peak) from before the
    # compression (Sorun 61).
    after, parts = next_request(session_id, model, static, info)
    if at := stored_stat(session_id, "_compress_at"):
        parts["_compress_at"] = at
    res = {"compressed": len(old), "before": before, "after": after, "mode": "summary"}
    sessions.append_summary(session_id, summary, res)
    db.execute("UPDATE sessions SET context_used=?, context_stats=? WHERE id=?", (after, json.dumps(parts), session_id))
    context_changed(session_id)
    return res


def context_breakdown(sizes: dict, messages: list[dict], actual_input: int | None) -> dict:
    """Tokens per category of what is sent to the model (real tokenizer); scaled to the provider-reported input
    when known, so the parts add up to the provider's own count."""
    toks = dict(sizes)  # system prompt parts, already in tokens
    for m in messages:
        content = m.get("content") or ""
        if m["role"] == "tool" or m.get("tool_calls") or content.startswith("Tool results:"):
            key = "tool_io"
            content += json.dumps(m.get("tool_calls") or "", ensure_ascii=False) + (m.get("reasoning") or "" if m.get("think_back") else "")
        elif content.startswith(SUMMARY_TAG):
            key = "summary"
        elif "[Attached file:" in content:
            head, _, att = content.partition("[Attached file:")
            toks["messages"] = toks.get("messages", 0) + tokens.count(head)
            key, content = "attachments", att
        else:
            key = "messages"
        toks[key] = toks.get(key, 0) + tokens.count(content) + 4
        if m.get("images"):
            toks["attachments"] = toks.get("attachments", 0) + 1000 * len(m["images"])
    toks = {k: v for k, v in toks.items() if v}
    est = sum(toks.values()) or 1
    scale = actual_input / est if actual_input else 1
    return {k: int(v * scale) for k, v in sorted(toks.items(), key=lambda kv: -kv[1])}
