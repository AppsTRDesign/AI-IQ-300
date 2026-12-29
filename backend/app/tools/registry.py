"""Tool registry. The model invokes tools with a provider-agnostic tag protocol:

    <tool name="write_file" path="src/index.php">...raw file content...</tool>
    <tool name="run" shell="powershell">npm install</tool>

Attributes are arguments; the body is the main argument. Every tool goes through backend policy.
New tools: decorate an async function with @tool(...)."""
from __future__ import annotations

import asyncio
import base64
import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Awaitable, Callable


from .. import approvals, policy

MAX_RESULT = 6000


@dataclass
class ToolContext:
    run_id: str
    root: Path
    mode: str
    cancel: asyncio.Event
    session_dir: Path | None = None  # chat/<id>/.session: scripts, screenshots, state
    owner: str | None = None  # "<session_id>:<run_id>": groups background tasks per chat
    files_changed: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    step: Callable[[str, dict], None] = lambda kind, data: None
    model: str = ""  # the model running this turn (ask_model never hands work back to it)
    project: dict | None = None  # the chat's project (its memory is shared by the project's chats)
    lang: str = "tr"  # the reply/UI language: text the app writes for the user follows it
    # live(kind, title, status, data, step_id) -> step_id: one step updated in place (team task board)
    live: Callable[..., str] | None = None
    step_id: str | None = None  # the trace step of the tool call running now (team board updates it in place)
    goal: str = ""  # the user's request of this task (team members get it, so paths and names are not lost)
    team_prior: list = field(default_factory=list)  # team parts of the interrupted task this one resumes
    shell_cwd: str = ""  # set by a standalone "cd DIR": later run/start calls without cwd run there
    # Decimal figures seen in this task's sources (tool results, the user's messages): a document is checked
    # against them, so invented numbers are flagged. sourced = a web/file source was read in this task.
    evidence: set = field(default_factory=set)
    read_seen: dict = field(default_factory=dict)  # path -> (mtime, size) of whole-file reads in this task
    agent: str = ""  # which agent of the task calls the tools: "" the main agent, a team member's title otherwise
    tab: str = ""  # whose browser tab: the conversation of an MCP program (a chat of the app is known by owner)
    seen_sha: dict = field(default_factory=dict)  # path -> sha of the version this agent last read or wrote (safe_io)
    started: float = field(default_factory=time.time)  # when this task began (files newer than this are its own)
    had: set | None = None  # the pages and styles that were there when this task began (pagewalk.were); None: not known
    read_limit: int = 20000  # characters one read_file returns (set per turn from the model's window)
    sourced: bool = False
    # Documents of this task: path -> {"status": PASS/PARTIAL/FAILED/UNVERIFIED/STALE, "why", "codes", "source"}
    # (doc_check verdicts; the status block, working memory and ledger read them) and make_doc's attempts per path
    doc_results: dict = field(default_factory=dict)
    doc_attempts: dict = field(default_factory=dict)
    # Files given to make_doc as source= (Y6): the text of a document, never an app to run or open, also when the
    # build failed and no verdict was recorded for it.
    doc_sources: set = field(default_factory=set)
    verifications: dict = field(default_factory=dict)  # target -> last Verification Engine result (verification/)
    # langserver.py: what each file's checker said before this task touched it, the uses the task's changes broke and
    # left open ({path: [{line, say}]}), and when they were last looked at (files changed, commands run)
    uses_base: dict = field(default_factory=dict)
    broken_uses: dict = field(default_factory=dict)
    uses_seen: tuple = ()
    # several files written in one reply are checked once, when all are there (langserver.together)
    check_together: bool = False
    check_waiting: dict = field(default_factory=dict)  # {path: {"old": its bytes before, "near": files that use it}}
    check_links: dict = field(default_factory=dict)
    check_pages: dict = field(default_factory=dict)  # pages with scripts, opened once all files of the reply are there
    uses_gone: set = field(default_factory=set)
    open_told: set = field(default_factory=set)  # open names, SQL, ids and links the model was told of at a write
    tool_groups: dict[str, set[str]] | None = None
    # A call of an MCP program (mcp_server.py): the tools its access level gives it. The pool models, local models, CLI
    # agents and team members it hands work to get exactly these (user decision 2026-12-20). None: a task of the app.
    grant: frozenset | None = None
    # A team member's remember calls are collected here and filed by one writer when the task ends (memory_keeper.py).
    # None: the tool writes at once. team_notes is the task's list the members' calls go to.
    proposals: list | None = None
    team_notes: list = field(default_factory=list)
    web_fn: object = None  # set with grant: reports the web pages a call found (mcp_live.found)
    job_fn: object = None  # set with grant: an agent that goes on after the call (mcp_live)

    def delivery_files(self):
        """Changed paths eligible for implicit app checks, excluding intermediate document sources."""
        sources = {self.root / result["source"] for result in self.doc_results.values() if result.get("source")}
        sources |= {self.root / s for s in self.doc_sources}
        # Y6: a document made by make_doc (also an .html one) is checked by the document verifier, not run as an app
        outputs = {self.root / path for path in self.doc_results}
        return [path for path in self.files_changed
                if self.root / path not in sources and self.root / path not in outputs]


@dataclass
class ToolResult:
    ok: bool
    output: str
    data: dict = field(default_factory=dict)


@dataclass
class ToolSpec:
    name: str
    usage: str
    description: str
    fn: Callable[[ToolContext, dict, str], Awaitable[ToolResult]]
    params: dict = field(default_factory=dict)  # JSON schema properties
    main: str | None = None  # parameter that maps to the tag body
    required: tuple = ()
    asks: tuple = ()  # what the model is told to send, when another argument may stand in for one of them (make_doc: source=)


TOOLS: dict[str, ToolSpec] = {}
S = lambda desc, **kw: {"type": "string", "description": desc, **kw}  # noqa: E731
SHELLS = ["powershell", "powershell5", "pwsh", "cmd", "bash", "python", "node", "php", "exec"]


def tool(name: str, usage: str, description: str, params: dict | None = None, main: str | None = None,
         required: tuple = (), asks: tuple = ()):
    def deco(fn):
        TOOLS[name] = ToolSpec(name, usage, description, fn, params or {}, main, required, asks)
        return fn
    return deco


# Tools that change nothing on the computer: offered alone for plain knowledge questions.
READ_ONLY = {"health_check", "app_settings", "recall", "read_file", "list_dir", "search_code", "symbols", "impact", "web_search", "fetch_url", "research", "use_skill", "web_screenshot",
             "places", "read_document", "my_location", "system_info", "hardware_info", "software_info", "mobile_info", "browser_snapshot", "browser_find", "browser_inspect",
             "browser_screenshot", "browser_scroll", "browser_wait"}


def _pick(names: set[str] | None) -> list[ToolSpec]:
    return [t for t in TOOLS.values() if names is None or t.name in names]


def _short(text: str, limit: int) -> str:
    """The first sentence of a description (or the first `limit` characters at a word boundary)."""
    text = re.sub(r"\s+", " ", text or "").strip()
    m = re.match(r"(.{20,}?[.!?])(\s|$)", text)
    first = m.group(1) if m else text
    return first if len(first) <= limit else first[:limit].rsplit(" ", 1)[0] + "…"


def _compact_param(p: dict) -> dict:
    out = {k: v for k, v in p.items() if k not in ("description", "items", "properties")}
    if p.get("description"):
        out["description"] = _short(p["description"], 70)
    if isinstance(p.get("items"), dict):
        out["items"] = _compact_param(p["items"])
    if isinstance(p.get("properties"), dict):
        out["properties"] = {k: _compact_param(v) for k, v in p["properties"].items()}
    return out


def tools_prompt(names: set[str] | None = None, compact: bool = False, lean: bool = False) -> str:
    """lean: the usage line and one short sentence (the usage already shows the arguments)."""
    if lean:
        return "\n".join(f"- {t.usage}\n  {_short(t.description, 90)}" for t in _pick(names))
    return "\n".join(f"- {t.usage}\n  {_short(t.description, 160) if compact else t.description}" for t in _pick(names))


def tools_by_args(names: set[str] | None = None) -> str:
    """One line per tool with its argument names (* = required), for a model that writes calls in its own key / value
    form: the tag usage lines name no key for the text inside the tag. A list of objects shows their fields: with only
    "members" to go by, a local GLM sent a team's fields flat and got two parts called "agent" and "kind" (2026-12-23)."""
    def fields(p: dict) -> str:
        items = p.get("items") or {}
        need = items.get("required") or ()
        names = sorted(items.get("properties") or {}, key=lambda k: k not in need)
        return " = [{" + ", ".join(n + ("*" if n in need else "") for n in names) + "}, ...]" if names else ""
    rows = []
    for t in _pick(names):
        keys = [k for k in (t.required or ())] + [k for k in ([t.main] if t.main else []) if k not in t.required]
        keys += [k for k in t.params if k not in keys and k not in ("argv", "expected_outputs", "notify", "full", "rule")]
        rows.append(f"- {t.name}: " + ", ".join(
            k + ("*" if k in t.required or (t.name in ("run", "start") and k == "command") else "")
            + (f" ({'|'.join(map(str, t.params[k]['enum']))})" if t.params.get(k, {}).get("enum") else "")
            + fields(t.params.get(k, {})) for k in keys)
            + f" - {_short(t.description, 90)}")
    return "\n".join(rows)


def _lean_param(p: dict) -> dict:
    out = {k: v for k, v in p.items() if k not in ("description", "items", "properties")}
    if p.get("description"):
        out["description"] = _short(p["description"], 40)
    if isinstance(p.get("items"), dict):
        out["items"] = _lean_param(p["items"])
    if isinstance(p.get("properties"), dict):
        out["properties"] = {k: _lean_param(v) for k, v in p["properties"].items()}
    return out


def tool_schemas(names: set[str] | None = None, compact: bool = False, lean: bool = False) -> list[dict]:
    """Native function-calling definitions (provider adapters wrap them in their own format). compact: the first
    sentence of each description only, for small context windows (the definitions are sent with every turn)."""
    if lean:  # slow models: one short sentence per tool, a few words per argument
        return [{"name": t.name, "description": _short(t.description, 90),
                 "parameters": {"type": "object", "properties": {k: _lean_param(v) for k, v in t.params.items()},
                                "required": list(t.asks or t.required)}} for t in _pick(names)]
    return [{"name": t.name, "description": _short(t.description, 160) if compact else t.description,
             "parameters": {"type": "object", "properties": {k: _compact_param(v) for k, v in t.params.items()}
                            if compact else t.params, "required": list(t.asks or t.required)}}
            for t in _pick(names)]


# Other names models give a tool's main argument (2026-12-15: Claude Haiku sent external_agent `prompt=` instead of
# `task=` three times and got "Empty task."). Used only when the main argument is missing and the tool has no
# argument of that name.
MAIN_ALIASES = ("_value", "prompt", "task", "query", "instruction", "instructions", "message", "input", "text", "content", "body")


def example_call(name):
    spec = TOOLS[name]
    samples = {"url": "https://example.org/file.zip", "save": "file.zip", "path": "file.txt",
               "command": "git status", "query": "example"}
    keys = list(spec.required) or [spec.main or next(iter(spec.params), "")]
    if name == "fetch_url":
        keys.append("save")
    values = {}
    for key in keys:
        if key in spec.params:
            p = spec.params[key]
            values[key] = (p.get("enum") or [samples.get(key, {"integer": 1, "boolean": True,
                           "array": [], "object": {}}.get(p.get("type"), "example"))])[0]
    return name + " " + json.dumps(values, ensure_ascii=False)


def invalid_call(name, args, body):
    if not isinstance(name, str) or name not in TOOLS or not isinstance(args, dict):
        return "Unknown tool or invalid argument object."
    spec = TOOLS[name]
    if "_raw" in args or any(not isinstance(k, str) or not k.strip() for k in args):
        return "Invalid JSON arguments. Example: " + example_call(name)
    # These tools do not use open-ended edit arguments or provider-specific aliases.
    if name not in ("fetch_url", "mobile_env", "run", "start"):
        return ""
    if name in ("run", "start"):
        for k in ("description", "title", "reason", "explanation", "summary", "timeout_ms"):  # said beside the command, changes nothing
            if k not in spec.params:
                args.pop(k, None)
    unknown = set(args) - set(spec.params)
    if unknown:
        return "Unknown arguments: " + ", ".join(sorted(unknown)) + ". Example: " + example_call(name)
    for key, value in args.items():
        field = spec.params[key]
        if field.get("type") == "integer" and not re.fullmatch(r"-?\d+", str(value)):
            return f"Expected an integer for {key}. Example: " + example_call(name)
        if field.get("type") == "boolean" and str(value).lower() not in ("true", "false", "1", "0", "yes", "no"):
            return f"Expected a boolean for {key}. Example: " + example_call(name)
    if name == "mobile_env" and str(args.get("action") or body or "status").lower() not in spec.params["action"]["enum"]:
        return "Unknown mobile action. Example: " + example_call(name)
    if name == "fetch_url" and not re.match(r"(?i)^https?://[^\s]+$", str(args.get("url") or body).strip()):
        return "Expected HTTP(S) URL. Example: " + example_call(name)
    if name in ("run", "start") and args.get("argv") is not None:
        argv = args["argv"]
        if isinstance(argv, str):
            try:
                argv = json.loads(argv)
            except ValueError:
                return "Expected argv as a JSON array."
        if not isinstance(argv, list) or not argv or not all(isinstance(x, (str, int, float)) for x in argv):
            return "Expected argv as a non-empty argument array."
    return ""


def split_args(name: str, arguments: dict) -> tuple[dict, str]:
    """Native call arguments -> (attribute args as strings, body) like the tag protocol."""
    spec = TOOLS[name]
    # 25b (2026-12-10): exactly the strings the tag protocol gives - a native True was "True", the tag's "true"
    args = {k: (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list, bool))
                else str(v)) for k, v in arguments.items() if v is not None}
    if spec.main and not str(args.get(spec.main) or "").strip():
        if k := next((k for k in MAIN_ALIASES if k not in spec.params and str(args.get(k) or "").strip()), None):
            args[spec.main] = args.pop(k)
    args.pop("_value", None)  # a keyless value (stream_parser, GLM) that the main argument did not need
    body = args.pop(spec.main, "") if spec.main else ""
    data_file = re.search(r"\.(json|jsonl|ndjson|csv|tsv|txt|log)$|\.min\.", str(args.get("path") or ""), re.I)
    if name == "write_file" and body and "\n" not in body and body.count("\\n") >= 2 and len(body) > 80 \
            and not data_file and len(re.findall(r"\\n", re.sub(r"""(?<!\\)(["'`])(?:(?!\1)[^\\]|\\.)*\1""", "", body))) >= 2:  # outside its texts: print("a\nb\nc") is code as it stands (2026-12-26); one-line data (JSON with \n inside its strings) stays exactly as sent
        # 25f: the same rule as the text path (stream_parser._unescape_big): a whole file sent as one line with
        # literal \n (JSON escaped twice) is decoded once, never twice. A file that really is one line keeps fewer
        # than two escapes in practice; edit_file has its own rule (editing.blocks_body).
        body = (body.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')
                .replace("\\\\", "\\"))
    return args, body


def _lang_name(code: str) -> str:
    from ..agents.orchestrator import LANG_NAMES
    return LANG_NAMES.get(code, code)


def clip(text: str, n: int = MAX_RESULT) -> str:
    return text if len(text) <= n else text[: n // 3] + f"\n...[{len(text) - n} chars omitted]...\n" + text[-2 * n // 3:]


async def gate(ctx: ToolContext, op: dict, decision: policy.Decision, preview=None) -> str | None:
    """Returns None if allowed, else a denial message for the model. preview: callable building the change
    preview (diff) shown on the approval card; only called when the user is actually asked."""
    if decision.action == "deny":
        ctx.step("policy", {"op": op, "action": "deny", "reasons": decision.reasons})
        if decision.category == "kills_app":
            return ("DENIED: this kills processes by name (every python / node / php on the computer) - that can end this "
                    "app and your task, and it ends the user's other programs. Nothing was run. To free a port, start your server "
                    "on another free port; stop a server you started here with its process_id (stop tool), or one other "
                    "process by its PID only.")
        if decision.category == "protected":
            return ("DENIED: secrets.json (the user's API keys) and aiiq.db (all chats) belong to the app and are never "
                    "read or changed by a task. Nothing was run. Do the work without them (a file of the project itself with that name: name its folder too).")
        if decision.category == "session-record":
            return "Not written: .session is the chat's own record. Put a trial file into .tmp/ of the working folder (it is emptied when the task ends)."
        return f"DENIED by policy ({decision.category}). This operation is never allowed."
    if decision.action == "ask":
        ctx.step("approval", {"op": op, "category": decision.category})
        shown = None
        if preview:
            try:
                shown = preview()
            except Exception:  # a preview must never block the approval itself
                shown = None
        t_ask = time.monotonic()
        if str(ctx.run_id).startswith("mcp:"):  # nobody sits at an approval card for a call from an outside program
            return ("Not done: this step needs an approval, and for a program connected over MCP nobody can be asked. The user did not refuse it. "
                    "The user can allow it in AI IQ 300 (Settings > MCP > access level \"full\"); do what is possible without it, and say this.")
        ok = await approvals.request(ctx.run_id, op, decision.category, decision.reasons, shown)
        # the user's thinking time, kept apart from the tool's own time (tooling.execute, perf approval_ms)
        ctx.__dict__["approval_ms"] = ctx.__dict__.get("approval_ms", 0.0) + (time.monotonic() - t_ask) * 1000
        if not ok:
            return approvals.not_answered() if getattr(ok, "expired", False) else "DENIED by user. Choose a different approach or ask the user."
    return None


EOF_LINE = re.compile(r"^\s*(//|#|--|;|/\*|<!--|\{\{!--)?\s*(EOF|END OF FILE|END-OF-FILE|end of file|Dosya sonu|DOSYA SONU)"
                      r"\s*\.?\s*(\*/|-->|--\}\})?\s*$", re.I)
FENCED = re.compile(r"^\s*```[\w.+-]*[ \t]*\n(.*?)\n```\s*$", re.S)


# The file text wrapped in an argument tag of its own (any model, text or native protocol): <content>…</content>,
# <parameter name="content">…</parameter>, <parameter=content>…</parameter>, <argument key="content" …>…</argument>,
# <file_content>…</file_content>. Benchmark: a file was saved beginning with a literal "<content>" line.
_WRAP_OPEN = re.compile(
    r'\A\s*<(?:(content|contents|file_content)|(parameter)(?:\s+name\s*=\s*["\']?content["\']?|=content)'
    r'|(argument)\s+key\s*=\s*["\']?content["\']?[^>]*)\s*>[ \t]*\n?', re.I)


def unwrap_content_tag(text: str) -> str:
    m = _WRAP_OPEN.match(text or "")
    if not m:
        return text
    tag = (m.group(1) or m.group(2) or m.group(3)).lower()
    rest = text[m.end():]
    close = re.search(rf"\n?[ \t]*</{tag}>\s*\Z", rest, re.I)
    if close and len(re.findall(rf"</{tag}>", rest, re.I)) == 1 and not re.search(rf"<{tag}\b", rest, re.I):
        return rest[:close.start()] + ("\n" if rest[:close.start()] and not rest[:close.start()].endswith("\n") else "")
    if re.search(rf"</{tag}>", rest, re.I):
        return text  # closed in the middle: not one wrapper around the whole file, leave it
    return rest  # opened but never closed (the call was cut): the text after the tag is the content


# Names models give the file text when it does not come as `content` (native JSON or attributes, any provider).
CONTENT_KEYS = ("content", "contents", "file_content", "filecontent", "file_text", "text", "code", "body", "source",
                "data", "file", "value")


def content_from_args(args: dict) -> tuple[dict, str]:
    """(args without it, the file text) when the text came under another argument name; (args, '') if none."""
    from .editing import norm_key
    want = {norm_key(k) for k in CONTENT_KEYS}
    for k, v in args.items():
        if norm_key(k) in want and isinstance(v, str) and v.strip() and k != "path":
            # "file" is a path for some models: only taken when it looks like text, not like a file name
            if norm_key(k) == "file" and "\n" not in v and len(v) < 260:
                continue
            return {kk: vv for kk, vv in args.items() if kk != k}, v
    return args, ""


def clean_file_content(text: str, notes: bool = False) -> str:
    """Remove artifacts models add around file contents: a markdown fence wrapping the whole file and trailing
    'EOF' / 'end of file' marker lines (after `?>` those are even printed as page output)."""
    text = text[1:] if text.startswith("\n") else text
    text = APP_LINES.sub("", text)
    if not notes and (m := FENCED.match(text)):
        text = m.group(1)
    if (s := text.strip()).startswith("<![CDATA[") and (s.endswith("]]>") or "]]>" not in s):
        # The whole body wrapped XML style (seen live in .md sources): the wrapper is not part of the file.
        text = s[len("<![CDATA["):].removesuffix("]]>")
    text = unwrap_content_tag(text)
    lines = text.rstrip().split("\n")
    heredoc = re.search(r"<<-?\s*['\"]?EOF\b", text) is not None  # the last line of a script's own heredoc is part of it
    while lines and (EOF_LINE.match(lines[-1]) and not heredoc or not lines[-1].strip()):
        lines.pop()
    return "\n".join(lines) + "\n" if lines else ""


PREVIEW_LIMIT = 20_000  # characters of diff sent to the approval card
PREVIEW_MAX_FILE = 1_000_000


def _text_of(target: Path) -> str | None:
    """Current text of a file for the preview; None for a missing, binary or very large file."""
    try:
        if not target.is_file() or target.stat().st_size > PREVIEW_MAX_FILE:
            return None
        raw = target.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8000]:
        return None
    return raw.decode("utf-8", errors="replace").replace("\r\n", "\n")


def change_preview(kind: str, before: str | None, after: str | None, rel: str) -> dict:
    """What a write will change, shown on the approval card before the user decides:
    kind new | overwrite | edit | delete, a unified diff and the added / removed line counts."""
    from .editing import diff
    if kind == "delete" and before is None:
        return {"kind": kind, "path": rel, "diff": "", "added": 0, "removed": 0, "binary": True}
    full = diff(before or "", after or "", rel, 10 ** 9)
    lines = full.splitlines()
    added = sum(1 for l in lines if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in lines if l.startswith("-") and not l.startswith("---"))
    cut = len(full) > PREVIEW_LIMIT
    return {"kind": kind, "path": rel, "diff": full[:PREVIEW_LIMIT].rsplit("\n", 1)[0] if cut else full,
            "added": added, "removed": removed, "truncated": cut}


def extra_roots(ctx: ToolContext) -> list[str]:
    """The environment's other folders (Edit environment > Folders > Add); an MCP call's other conversations."""
    if more := getattr(ctx, "extra_dirs", None):
        return list(more)
    try:
        from .. import environment
        return environment.extra_folders(environment.owner_key(getattr(ctx, "project", None),
                                                               (getattr(ctx, "owner", "") or "").split(":")[0]))
    except Exception:  # noqa: BLE001 - no environment: the main folder only
        return []


def _path(ctx: ToolContext, rel: str) -> Path:
    try:
        target = policy.resolve_in(ctx.root, rel, allow_outside=ctx.mode == "full")
        if (inside := str(rel or "").replace("\\", "/").removeprefix("./")).startswith(".session/") and inside[9:].strip("/") and not target.exists():
            # A new trial file beside the scripts the app shows there: refused as the chat's record, a member looked for other ways for six steps (2026-12-26).
            from .task_scratch import directory
            if (there := (directory(ctx) / inside[9:]).resolve()).is_relative_to(directory(ctx)):
                return there
        return target
    except PermissionError:
        # a path in one of the environment's added folders is as allowed as the main folder
        if policy.other_share(rel, ctx.root, *extra_roots(ctx)):
            raise
        target = policy.resolve_in(ctx.root, rel, allow_outside=True)
        for extra in extra_roots(ctx):
            base = Path(extra).resolve()
            if target == base or base in target.parents:
                return target
        from .task_scratch import own, trial
        if hasattr(ctx, "session_dir") and (there := own(ctx, target) or trial(ctx, rel, target)):
            return there
        raise


def shown(ctx: ToolContext) -> str:
    """Where the user sees a picture a tool took: a program that called over MCP gets it with the answer."""
    return "The image comes with this answer. " if ctx.owner == "mcp-server" else "The image is already shown to the user in the chat. "


def keep_shot(ctx: ToolContext, target: Path) -> str:
    """The chat's own copy of a screenshot (.aiiq/shots/), shown on the step card. 2026-12-16: Codex wrote its own
    desktop.png / mobile.png into screenshots/ and removed the app's shots, so two of four cards showed only their alt
    text and the viewer opened nothing. The agent's file stays where it asked; the card no longer depends on it."""
    try:
        import shutil
        keep = ctx.root / ".aiiq" / "shots" / target.name
        keep.parent.mkdir(parents=True, exist_ok=True)
        if keep.resolve() != target.resolve():
            shutil.copy2(target, keep)
        return keep.relative_to(ctx.root).as_posix()
    except (OSError, ValueError):
        return _rel(ctx, target)


def _rel(ctx: ToolContext, target: Path) -> str:
    """Path shown to the model/UI: relative to the working folder when inside it (both sides resolved, so
    8.3 short names or symlinks on Windows do not break the comparison)."""
    try:
        return target.resolve().relative_to(ctx.root.resolve()).as_posix()
    except ValueError:
        return str(target)


APP_MARKS = re.compile(r"characters omitted to save context|\[older step shortened|characters of file content "
                       r"\(it is on disk\) left out|\[older step\b[^\]\n]{0,40}\bfile body\b|"
                       r"is on disk, not repeated here", re.I)  # the note also comes back shortened ("[older step: ...")
# A whole "file" that is only a bracketed note of the same kind, invented by the model rather than copied: a 30B model
# wrote "[content redacted - see disk]" as the content of new files (a page became that one line, live 2026-12-05).
# Bracketed prose only: no '=', quotes or ';' inside, so a one-line partial (<input placeholder="Ara">) is a file.
PLACEHOLDER_BODY = re.compile(r"^\s*[\[(<{][^\n=\"';<>]{0,160}\b(?:redacted|omitted|shortened|truncated|see disk|"
                              r"on disk|left out|placeholder|same as (?:before|above)|unchanged|content (?:here|above|"
                              r"below)|rest of (?:the )?(?:file|code)|previous content|existing content)\b"
                              r"[^\n=\"';<>]{0,160}[\])>}]\s*$", re.I)
# The app's own bookkeeping lines a model copied into a file ("[To-do item continues below]" ended up as line 161 of
# app.js and broke it): taken out of the content before it is written.
APP_LINES = re.compile(r"(?m)^[ \t]*\[(?:To-do (?:item|\d+/\d+)|App note|App record)[^\n]*\][ \t]*\r?\n?")
EMPTY_OK = {".gitkeep", ".keep", "__init__.py", ".nojekyll", ".gitignore", ".env", "py.typed"}
TEMP_NAME = re.compile(r"\.(?:tmp\w*|bak|orig|old)$|^(?:tmp|temp)\d*[._-]", re.I)


def garbled_path(path: str) -> str:
    """A path the model mangled while its output fell apart ('hes-ap-ma-kine-s-i / b u i l d . g r a d l e'): writing
    it creates junk folders. Refused with the reason, so the next call sends the real name."""
    p = str(path or "")
    if re.search(r"\s[/\\]|[/\\]\s", p) or re.search(r"(?:^|[\s/\\])(?:\S\s){3,}\S(?:$|[\s/\\])", p) \
            or "�" in p or re.search(r"[<>|\"?*\x00-\x1f]", p):
        return (f"Refused: the path {p!r} looks garbled (spaces around '/' or between single letters, or characters "
                "a file name cannot have). Send the real relative path, e.g. app/build.gradle.kts.")
    return ""


def broken_chars_note(text: str) -> str:
    """The provider sent broken characters (U+FFFD) instead of letters (Turkish ı/ğ split between tokens): the file
    holds them now. Said in the result with where, so the model rewrites those words."""
    n = text.count("�")
    if not n:
        return ""
    lines = [f"{i}: {ln.strip()[:120]}" for i, ln in enumerate(text.split("\n"), 1) if "�" in ln][:5]
    return (f"\nWarning: the written text has {n} broken character(s) (�) where letters were lost in transfer, "
            "e.g. lines " + " | ".join(lines) + ". Fix those words with edit_file (in code comments and strings plain "
            "ASCII is safest).")


def app_placeholder(text: str, path: str, whole: bool = True) -> str:
    """The app shortens a file the model wrote earlier in what it sends back ("[1202 characters omitted to save
    context; read_file shows the current file]"); a model that forgot the file copied that line into it as the
    content and the page showed only that line. Such text is never written. `whole`: text is a whole file body (an
    invented one-line stand-in counts too); an edit's texts are checked for the app's own notes only."""
    if not text:
        return ""
    m = APP_MARKS.search(text) or (PLACEHOLDER_BODY.fullmatch(text) if whole else None)
    if not m:
        return ""
    # The line that matched, so the model (and the trace) sees which part was the note, not file content.
    a = text.rfind("\n", 0, m.start()) + 1
    b = text.find("\n", m.end())
    found = text[a:b if b >= 0 else len(text)].strip()[:160]
    return (f"Refused (the text holds {found!r}, the app's note for a shortened earlier step, not file content). The "
            f"conversation only keeps a short form of files written earlier - read_file {path} to get its real "
            "content, then write or edit with the actual text.")


async def _network_gate(ctx: ToolContext, op: dict) -> str | None:
    return await gate(ctx, op, policy.Decision("ask" if ctx.mode == "ask" else "allow", "network"))


def kind_of(args: dict, target: Path) -> str:
    return str(args.get("type") or target.suffix.lstrip(".")).lower()


FIGURE = re.compile(r"(?<![\w.,])\d{1,3}(?:[.,]\d{3})*[.,]\d{1,4}(?![\w]|[.,]\d)")


def figures(text: str) -> set[str]:
    """Decimal numbers of a text in one spelling (50,36 = 50.36), for the evidence check."""
    out = set()
    for m in FIGURE.findall(text or ""):
        digits = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", m) if re.search(r"[.,]\d{3}[.,]", m) else m
        out.add(digits.replace(",", "."))
    return out


def unverified_figures(ctx: "ToolContext", content: str) -> list[str]:
    """Figures of a document that no source of this task contains (only when sources were read at all)."""
    if not ctx.sourced or not ctx.evidence:
        return []
    mine = figures(content)
    known = set(ctx.evidence)
    for e in ctx.evidence:  # a source's 50.1926 also covers 50.19 and 50.2 (rounded or cut)
        whole, _, frac = e.partition(".")
        for n in range(1, len(frac)):
            known.add(f"{whole}.{frac[:n]}")
            try:
                known.add(f"{round(float(e), n):.{n}f}")
            except ValueError:
                pass
    # "18.475" in Turkish is eighteen thousand: the source's plain 18475 (no separator) is the same number, read as
    # "18.475 appears in no source" before (guidexy report, 2026-12-09)
    ints = ctx.__dict__.get("evidence_ints") or set()
    known |= {f for f in mine if re.fullmatch(r"\d{1,3}\.\d{3}", f) and f.replace(".", "") in ints}
    unknown = [f for f in mine if f not in known and not _not_a_figure(content, f)]
    unknown = sorted(f for f in unknown if not _derived(f, ctx.evidence))
    return unknown if len(unknown) >= 3 and len(unknown) > len(mine) * 0.4 else []


# ------------------------------------------------------------------ F4-6/7: which entity a source number belongs to
_LBL_CLEAN = re.compile(r"<[^>]+>|[*_`]+|\[([^\]]*)\]\([^)]*\)")
_CLAUSE = re.compile(r";\s+|(?<=[.!?)])\s+(?=[A-ZÇĞİÖŞÜ(])|\s+(?:next|ardından|sonra|then|while|but|ama|ancak)\s+", re.I)
FIG_MAX = 3000


def _lbl(text: str) -> str:
    return re.sub(r"\s+", " ", _LBL_CLEAN.sub(lambda m: m.group(1) or " ", text or "")).strip().lower()


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def figure_contexts(text: str) -> dict[str, list[str]]:
    """Every decimal number of a tool result with what it stands next to: in a Markdown table its row (grouped rows
    filled down) and its column header, elsewhere its clause. Lowercased, short."""
    from .docread import fill_down, _TABLE_ROW, _TABLE_RULE
    out: dict[str, list[str]] = {}
    lines = (text or "").split("\n")
    header: list[str] = []
    rows = fill_down(lines)
    for i, line in enumerate(rows):
        if _TABLE_ROW.match(line):
            if i + 1 < len(rows) and _TABLE_RULE.match(rows[i + 1]):
                header = _cells(line)
                continue
            if _TABLE_RULE.match(line):
                continue
            cells = _cells(line)
            words = " | ".join(c for c in cells if not figures(c) and not re.fullmatch(r"[\d\s.,%-]*", c))
            for j, c in enumerate(cells):
                for f in figures(c):
                    col = header[j] if j < len(header) else ""
                    out.setdefault(f, []).append(_lbl(f"{words} | {col}")[:300])
            continue
        header = [] if not line.strip() else header
        if not FIGURE.search(line):
            continue
        for clause in _CLAUSE.split(line):
            for f in figures(clause):
                out.setdefault(f, []).append(_lbl(clause)[:300])
    return out


def _fig_store(ctx) -> dict:
    store = ctx.__dict__.get("fig_ctx")
    if store is None:
        store = {}
        f = Path(ctx.session_dir) / "figures.json" if getattr(ctx, "session_dir", None) else None
        if f and f.is_file():
            try:
                store = json.loads(f.read_text(encoding="utf-8")) or {}
            except (OSError, ValueError):
                store = {}
        ctx.__dict__["fig_ctx"] = store
    return store


def record_figures(ctx, text: str) -> None:
    """F4-6: the numbers a tool result really holds, with their labels, kept per chat (.session/figures.json) so a
    later task - "write these results into a PDF" - is checked against the source and not against the model's own
    earlier answer."""
    found = figure_contexts(text)
    if not found:
        return
    store = _fig_store(ctx)
    for f, cs in found.items():
        have = store.setdefault(f, [])
        for c in cs:
            if c not in have and len(have) < 12:
                have.append(c)
    while len(store) > FIG_MAX:
        store.pop(next(iter(store)))
    if getattr(ctx, "session_dir", None):
        try:
            Path(ctx.session_dir).mkdir(parents=True, exist_ok=True)
            (Path(ctx.session_dir) / "figures.json").write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass


def _tables(content: str) -> list[list[list[str]]]:
    """The tables of a Markdown / HTML text as rows of cells (the first row is the header)."""
    out, cur = [], []
    for line in (content or "").split("\n"):
        if re.match(r"^\s*\|.*\|\s*$", line):
            if not re.match(r"^\s*\|?\s*:?-{2,}", line):
                cur.append(_cells(line))
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    for t in re.findall(r"(?is)<table\b.*?</table>", content or ""):
        rows = [[c for c in re.findall(r"(?is)<t[hd]\b[^>]*>(.*?)</t[hd]>", tr)]
                for tr in re.findall(r"(?is)<tr\b[^>]*>(.*?)</tr>", t)]
        if rows := [r for r in rows if r]:
            out.append(rows)
    return out


def misattributed(ctx, content: str, limit: int = 4) -> list[str]:
    """F4-7: numbers a document / answer puts in a table cell under one entity while, everywhere the sources of this
    chat hold them, they stand next to another entity of the same table and never next to this one (Continue's 70.2
    under Cline in a PDF). Nothing is said about numbers the sources do not hold or hold without any label."""
    store = _fig_store(ctx)
    if not store:
        return []
    found = []
    tables = [t for t in _tables(content) if len(t) >= 2]
    # the entities of every table of the text: a comparison table names two of them, another table the rest
    labels = {l for rows in tables for l in [_lbl(c) for c in rows[0]] + [_lbl(r[0]) for r in rows[1:] if r]
              if 3 <= len(l) <= 60 and re.search(r"[^\W\d_]", l) and not figures(l)}
    if len(labels) < 2:
        return []
    pats = {l: re.compile(r"(?<!\w)" + re.escape(l) + r"(?!\w)") for l in labels}
    for rows in tables:
        head = [_lbl(c) for c in rows[0]]
        for r in rows[1:]:
            for j, cell in enumerate(r[1:], 1):
                for f in figures(_lbl(cell)):
                    own = {x for x in (_lbl(r[0]), head[j] if j < len(head) else "") if x in labels}
                    cs = store.get(f) or []
                    if not own or not cs:
                        continue
                    seen = [{l for l, p in pats.items() if p.search(c)} for c in cs]
                    if all(s and not (s & own) for s in seen):
                        others = sorted(set().union(*seen) - own)[:3]
                        found.append(f"{f} (your table: {' / '.join(sorted(own))}; in the source it stands next to "
                                     f"{', '.join(others)}: \"{cs[0][:120]}\")")
                    if len(found) >= limit:
                        return found
    return found


def misattributed_note(ctx, content: str) -> str:
    bad = misattributed(ctx, content)
    if not bad:
        return ""
    return ("These numbers sit under a different entity than in the sources you read: " + "; ".join(bad) + ". Put each "
            "under the entity the source gives it (re-open the source if unsure), in the answer and in every file "
            "that holds it.")


# Y4 (2026-12-09): numbers that are not measured values - section numbers ("2.1 Kurulum", "## 3.2"), version numbers
# ("sürüm 0.26", "v2.1") and list numbering - are not checked against the sources.
_SECTION_NO = r"(?:^|\n)\s*(?:#{1,6}\s*|<h[1-6][^>]*>\s*|[-*]\s+)?(?:bölüm\s+|section\s+|madde\s+)?"
_VERSION_WORD = re.compile(r"(?:\bv|\bver\.?|\bversion|\bsürüm|\bsurum|\brelease|\bpython|\bnode|\bphp)\s*$", re.I)


def _not_a_figure(content: str, fig: str) -> bool:
    for spelled in {fig, fig.replace(".", ",")}:
        for m in re.finditer(r"(?<![\w.,])" + re.escape(spelled) + r"(?![\w]|[.,]\d)", content or ""):
            before = content[max(0, m.start() - 24):m.start()]
            after = content[m.end():m.end() + 2]
            if re.search(_SECTION_NO + r"$", before, re.I) and re.match(r"[.)]?\s", after or " "):
                continue  # a section / list number at the start of a heading or line
            if _VERSION_WORD.search(before):
                continue
            return False
    return True


def _derived(fig: str, evidence) -> bool:
    """A sum, difference, product or ratio of two source figures (222.8 - 191.0 = 31.8): a calculation from the
    sources, not an invented value."""
    try:
        target = float(fig)
    except ValueError:
        return False
    decimals = len(fig.partition(".")[2])
    vals = []
    for e in list(evidence)[:400]:
        try:
            vals.append(float(e))
        except ValueError:
            continue
    tol = 0.5 * 10 ** -decimals + 1e-9
    seen = set(vals)
    for i, x in enumerate(vals):
        for y in vals[i:]:
            for r in (x + y, abs(x - y), x * y, (x / y if y else None), (y / x if x else None),
                      (x / y * 100 if y else None), (y / x * 100 if x else None)):
                if r is not None and abs(r - target) <= tol:
                    return True
        if len(seen) > 400:
            break
    return False


def with_charset(target: Path, content: str) -> str:
    """A whole HTML page without a charset declaration gets <meta charset="utf-8"> (browsers otherwise guess and
    Turkish letters break)."""
    if target.suffix.lower() not in (".html", ".htm") or re.search(r"<meta[^>]+charset", content[:4000], re.I):
        return content
    if m := re.search(r"<head[^>]*>", content[:4000], re.I):
        return content[:m.end()] + '\n<meta charset="utf-8">' + content[m.end():]
    if m := re.search(r"<html[^>]*>", content[:4000], re.I):
        return content[:m.end()] + '\n<head><meta charset="utf-8"></head>' + content[m.end():]
    return content


JS_CHECK = """() => new Promise((done) => setTimeout(done, 900))"""


def _current_file_note(text: str, rel: str) -> str:
    """A failed edit usually means the model edited from an old memory of the file (its earlier text was shortened
    in the context): a small file comes back whole, so the next SEARCH text is copied from what is really there."""
    if len(text) > 7000:
        return (f"\n(Nothing of this edit was saved. Copy the SEARCH text from the file as it is now: read_file {rel} "
                "lines=... for the part you edit, then retry with one block per change.)" + file_outline(text, rel))
    return f"\nCurrent content of {rel} (copy SEARCH text exactly from here):\n{text}"


_OUTLINE = re.compile(r"^\s*(?:(?:export\s+)?(?:async\s+)?(?:function|def|class)\s+[\w$]+|(?:public|private|protected|static)"
                      r"\s+(?:static\s+)?function\s+\w+|<(?:form|section|header|footer|nav|main|table)\b[^>]*>|"
                      r"CREATE\s+TABLE\b.*|#{1,3}\s+\S.*|(?:const|let|var)\s+\w+\s*=\s*(?:async\s*)?\(?[\w,\s]*\)?\s*=>)",
                      re.I)


def file_outline(text: str, rel: str, limit: int = 40) -> str:
    """Where things are in a large file (definitions, forms, tables, headings with their line numbers): the next
    read_file lines=... goes straight to the right part instead of reading the whole file again."""
    rows = [f"{i}: {ln.strip()[:110]}" for i, ln in enumerate(text.split("\n"), 1) if _OUTLINE.match(ln)]
    if not rows:
        return ""
    more = f"\n... {len(rows) - limit} more" if len(rows) > limit else ""
    return f"\nOutline of {rel} ({text.count(chr(10)) + 1} lines):\n" + "\n".join(rows[:limit]) + more


# TypeScript written into a JavaScript file: the way out is a rename. The model took the types back out, wrote the file a
# third time, then deleted it and wrote it again as .ts (120B, App Factory, 2026-12-25).
_TS_ONLY = re.compile(r"^\s*(?:export\s+)?(?:type\s+\w+(?:<[^=]*>)?\s*=|interface\s+\w+|enum\s+\w+\s*\{)|\bas\s+(?:const|keyof|unknown)\b|"
                      r"\(\s*\w+\s*:\s*(?:string|number|boolean|any|unknown|[A-Z]\w*)\b", re.M)


def _rename_hint(target: Path) -> str:
    new = {".js": ".ts", ".mjs": ".mts", ".jsx": ".tsx"}.get(target.suffix.lower())
    if not new or not _TS_ONLY.search(_text_of(target) or ""):
        return ""
    return (f"\nThis is TypeScript in a {target.suffix} file. If the project uses TypeScript, keep the text and rename the file: "
            f"mv {target.name} {target.stem}{new} (imports that name it without an extension stay as they are); else take the types out.")


async def _syntax_note(target: Path) -> str:
    """A written source file that does not parse ('6'li Paket' in single quotes): said at once, with the line, so the
    model fixes it before building on it (a weak model wrote it last and reported the task done)."""
    from .syntax import syntax_errors
    try:
        errs = await asyncio.to_thread(syntax_errors, target)
    except Exception:  # noqa: BLE001 - a check must never fail the write
        return ""
    if not errs:
        return await ruff_note(target) if target.suffix.lower() == ".py" else ""
    return ("\nSYNTAX ERROR - this file does not parse; fix it now with edit_file before anything else:\n"
            + "\n".join(f"- line {ln}: {txt}" for ln, txt in errs) + _rename_hint(target))


# Pyflakes-level problems that are real bugs at run time (undefined name, name used before it is set, a function
# defined twice...). Unused imports / variables and plain f-strings are left out: harmless, and a weak model would
# spend turns on them.
RUFF_ARGS = ["check", "--select", "F,E9", "--ignore", "F541,F841", "--output-format", "concise", "--no-cache",
             "--quiet", "--isolated"]
# An unused variable (F841) and a `raise` without `from` (B904) were named after each write and once more before the
# answer. Neither breaks a run, and each naming cost turns: EVREN edited a finished file twice for them (2026-12-22, two
# of the seven turns that task did not need). Only what breaks when the code runs is said.
# Unused imports come back in the same run but only as a soft line (no "fix now", never an open problem): both agents
# left them in about a quarter of the benchmark's code tasks (2026-12-09), and a model already editing the file can drop
# them at no extra turn. Not in __init__.py, where an import is a re-export.
SOFT_CODES = {"F401"}
_RUFF_LINE = re.compile(r":(\d+):\d+:\s+([A-Z]+\d+)\s+(?:\[\*\]\s+)?(.+)$")


def _ruff(target: Path) -> list[tuple[int, str, str]]:
    import subprocess
    try:
        r = subprocess.run([sys.executable, "-m", "ruff", *RUFF_ARGS, str(target)], capture_output=True, text=True,
                           timeout=20, encoding="utf-8", errors="replace",
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return []
    if r.returncode not in (0, 1):  # 2 = ruff itself failed (not installed: "No module named ruff")
        return []
    out = []
    for line in r.stdout.splitlines():
        if m := _RUFF_LINE.search(line):
            out.append((int(m.group(1)), m.group(2), m.group(3).strip()))
    return out


async def ruff_note(target: Path) -> str:
    """After a Python file is written: the run-time bugs a linter sees (a note, never a refusal). '' when clean or
    when ruff is not available."""
    try:
        found = await asyncio.to_thread(_ruff, target)
    except Exception:  # noqa: BLE001 - a check must never fail the write
        return ""
    soft = [f for f in found if f[1] in SOFT_CODES and target.name != "__init__.py"]
    found = [f for f in found if f[1] not in SOFT_CODES]
    note = ""
    if found:
        more = f"\n- ... {len(found) - 8} more" if len(found) > 8 else ""
        note = ("\nCode check (ruff) - these break when the code runs; fix them (a note: the file is saved):\n"
                + "\n".join(f"- line {ln}: {code} {msg}" for ln, code, msg in found[:8]) + more)
    # F11 (benchmark 2026-12-10): the soft "unused imports" line was shown and never acted on (`soft` above); it is no
    # model text any more - the app removes them itself at the end of the task (drop_unused_imports).
    del soft
    return note


def _drop_unused(paths: list[Path]) -> int:
    import subprocess
    args = ["check", "--select", "F401", "--output-format", "concise", "--no-cache", "--quiet", "--isolated"]
    files = [str(p) for p in paths]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    def ruff(*extra: str):
        return subprocess.run([sys.executable, "-m", "ruff", *args, *extra, *files], capture_output=True, text=True,
                              timeout=30, encoding="utf-8", errors="replace", creationflags=flags)
    try:
        before = ruff()
        if before.returncode not in (0, 1):  # ruff missing or failed
            return 0
        found = sum(1 for ln in before.stdout.splitlines() if _RUFF_LINE.search(ln))
        if not found:
            return 0
        ruff("--fix")
        return max(0, found - sum(1 for ln in ruff().stdout.splitlines() if _RUFF_LINE.search(ln)))
    except (OSError, subprocess.SubprocessError):
        return 0


async def drop_unused_imports(paths: list[Path]) -> int:
    """F11: ruff's safe F401 fix on the Python files a task created or changed (never __init__.py, where an import is
    a re-export). Returns how many imports were removed; 0 when ruff is missing or nothing was unused."""
    paths = [p for p in paths if p.suffix == ".py" and p.name != "__init__.py" and p.is_file()]
    if not paths:
        return 0
    try:
        return await asyncio.to_thread(_drop_unused, paths)
    except Exception:  # noqa: BLE001 - a tidy-up must never fail the task
        return 0


async def page_check(ctx, target: Path) -> str:
    """js_check of a page just written; one of several files of a reply waits for the others (its script may be the next one)."""
    if ctx.check_together:
        ctx.check_pages[str(target)] = True
        return ""
    return await js_check(target)


async def js_check(target: Path) -> str:
    """Opens a written HTML page (with its scripts) in headless Chromium and reports JavaScript errors: uncaught
    exceptions, console errors and failed local scripts/styles. Empty string when the page is clean."""
    try:
        text = target.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    if not re.search(r"<script|onclick=|onload=", text, re.I):
        return ""
    from playwright.async_api import async_playwright
    problems: list[str] = []
    served = [0]  # references that only work from a server (/admin.js, fetch('/api/...')): not errors of the page
    home = target.resolve().parent.as_uri()

    def server_only(url: str, text: str = "") -> bool:
        """Opened as file://, a root path (/admin.js -> file:///C:/admin.js) or an API call cannot load: a page made to
        be served by the project's server (admin panel on :4000) got false 'JavaScript ERRORS' the model had to
        reason away twice in a live test."""
        if url.startswith("file:") and not url.startswith(home):
            return True
        return bool(re.search(r"Fetch API cannot load file:|origin 'null'|ERR_FILE_NOT_FOUND|Failed to fetch|"
                              r"NetworkError when attempting to fetch|net::ERR_", text))

    def on_console(m) -> None:
        if m.type != "error":
            return
        if server_only((m.location or {}).get("url", ""), m.text):
            served[0] += 1
        else:
            problems.append(f"console.{m.type}: {m.text[:300]}")

    def on_failed(r) -> None:
        if not r.url.startswith("file:"):
            return
        from urllib.parse import unquote, urlparse
        if server_only(r.url):
            served[0] += 1
        elif Path(unquote(urlparse(r.url).path).lstrip("/" if sys.platform == "win32" else "")).exists():  # one that is not written yet: code_links names it
            problems.append(f"failed to load {r.url[-120:]}")
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                from .browser import _page_error  # with the error's type and line (index.html:3106:21)
                page.on("pageerror", lambda e: (served.__setitem__(0, served[0] + 1) if server_only("", str(e))
                                                else problems.append(_page_error(e)["text"].replace("Uncaught Uncaught", "Uncaught")[:400])))
                page.on("console", on_console)
                page.on("requestfailed", on_failed)
                await page.goto(target.resolve().as_uri(), wait_until="load", timeout=15000)
                await page.evaluate(JS_CHECK)
            finally:
                await browser.close()
    except Exception as e:  # noqa: BLE001 - no browser: no check, never a failed write
        return f"(JavaScript check skipped: {type(e).__name__})"
    note = (f" ({served[0]} server-only reference(s) such as /api/... or root paths were skipped: they load only when "
            "the page is served - check it at its server URL with browser_navigate)") if served[0] else ""
    if not problems:
        return ""
    return note.strip() + ("\n" if note else "") + "JavaScript ERRORS when the page loads (fix them, then the check runs again):\n- " + "\n- ".join(
        dict.fromkeys(problems[:12]))


def b64_file(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


# browser_* tools live in their own module (separate concern, long file); importing it here runs their
# @tool(...) decorators so they register into TOOLS, same as every function above.
from . import browser_tools  # noqa: E402,F401


# Tool groups in their own modules (round 2026-11-20): importing them registers their tools; every name
# stays available here (registry.X), and TOOLS keeps the order it always had (the prompt does not change).
from . import shell_tools  # noqa: E402,F401
from . import file_tools  # noqa: E402,F401
from . import web_tools  # noqa: E402,F401
from . import media_tools  # noqa: E402,F401
from . import doc_tools  # noqa: E402,F401
from . import agent_tools  # noqa: E402,F401
from .shell_tools import _did_you_mean, DEFAULT_SHELL, POWERSHELLS, PYTHON, SCRIPT_SHELLS, HEREDOC, HERE_CLOSE, route_heredoc, _powershell, PS_SHIM, PS_TRAILER, _split_chain, ps_chain, ps_script, CLI_LINE, SCRIPT_ONLY, CD_ONLY, PY_START, PS_HINT, FFMPEG_NO_Y, looks_python, PIP_CALL, venv_pip, build_argv, INSTALL_HINT, _unquote_arg, _shell_join, _spawn, ERR_AT, error_context, run, MISSING_PATH, _real_places, SERVER_CMD, READY, wait_ready, start, _script_text, _port_of, _port_busy, stop  # noqa: E402,F401
from .file_tools import write_file, _write_file, edit_file, search_code, read_file, read_document, list_dir, delete_file  # noqa: E402,F401
from .web_tools import web_search, fetch_url, DOWNLOAD_EXT, _github_repo, _download, research, my_location, system_info, hardware_info, software_info, mobile_info, places, browser_check, local_page_instead, web_screenshot  # noqa: E402,F401
from .media_tools import stock_photo, _provider_of, inspect_media, generate_image, edit_video, animate_image, generate_video, mobile_env, speech_to_text, text_to_speech, sound_effect  # noqa: E402,F401
from .doc_tools import PLACEHOLDER, placeholder_marks, _anchor_images, make_doc, doc_template  # noqa: E402,F401
from .diagram import render_diagram  # noqa: E402,F401
from .look_tools import look_over  # noqa: E402,F401
from .wsl_tools import wsl_env  # noqa: E402,F401
from .office_tools import office  # noqa: E402,F401
from .social_tools import social  # noqa: E402,F401
from .agent_tools import symbols, impact, mcp, mcp_add, mcp_search, team, ask_model, list_models, external_agent, remember, use_skill, save_catalog, TODO_STATES, NEED_GROUPS, need_tools, todo_patch, loose_json, todo  # noqa: E402,F401
_ORDER = ["write_file", "edit_file", "search_code", "read_file", "read_document", "list_dir", "delete_file", "run", "start", "stop", "process", "web_search", "fetch_url", "research", "my_location", "system_info", "hardware_info", "software_info", "mobile_info", "places", "browser_check", "web_screenshot", "look_over", "stock_photo", "inspect_media", "generate_image", "edit_video", "animate_image", "generate_video", "mobile_env", "wsl_env", "speech_to_text", "text_to_speech", "sound_effect", "make_doc", "doc_template", "symbols", "impact", "mcp", "mcp_add", "mcp_search", "team", "ask_model", "list_models", "external_agent", "office", "remember", "recall", "use_skill", "save_catalog", "need_tools", "todo", "browser_navigate", "browser_snapshot", "browser_find", "browser_click", "browser_type", "browser_key", "browser_form", "browser_scroll", "browser_wait", "browser_tabs", "browser_screenshot", "browser_inspect", "browser_handoff", "browser_batch"]
_now = dict(TOOLS)
TOOLS.clear()
TOOLS.update({k: _now[k] for k in _ORDER if k in _now})
TOOLS.update({k: v for k, v in _now.items() if k not in TOOLS})
del _now

