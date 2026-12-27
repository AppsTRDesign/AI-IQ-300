"""Tools about the agent itself: code map (symbols, impact), MCP, team and ask_model, memory, skills and agents, need_tools, the to-do list.

Split out of registry.py (round 2026-11-20). registry imports this module at its end and re-exports every name, so registry.X keeps working; import tools from registry, not from here."""
from __future__ import annotations
import asyncio
import base64
import hashlib
import json
import re
import shutil
import uuid
from pathlib import Path
from .. import memory as _memory
from .. import policy
from ..config import LANG_DIR, load_settings

from . import registry
from .registry import S, ToolResult, _lang_name, _network_gate, _path, _rel, _text_of, change_preview, clip, gate, tool  # noqa: F401


@tool("symbols", '<tool name="symbols" path="src"></tool>',
      "List the functions, classes, methods and other definitions of a file or folder with line numbers "
      "(then read_file lines=... to read one). Faster than reading files to find where something is defined.",
      {"path": S("File or folder, default '.'")})
async def symbols(ctx, args, body):
    from .symbols import detail
    base = _path(ctx, args.get("path") or body.strip() or ".")
    if not base.exists():
        return ToolResult(False, f"not found: {args.get('path')}")
    return ToolResult(True, clip(await asyncio.to_thread(detail, ctx.root.resolve(), base)), {"path": args.get("path", ".")})


@tool("impact", '<tool name="impact">src/utils.js | functionName</tool>',
      "Before changing a file or a function/class, see what the change affects: from the syntax tree, the files that "
      "use what a file defines, or every place a symbol is defined and used (code only, not comments or strings).",
      {"target": S("A file path, or a function/class/variable name")}, main="target", required=("target",))
async def impact(ctx, args, body):
    from .syntax import available, impact as analyse
    target = (body.strip() or args.get("target", "")).strip()
    if not target:
        return ToolResult(False, "Give a file path or a symbol name.")
    if not available():
        return ToolResult(False, "Syntax trees are not installed (tree-sitter-language-pack); use search_code.")
    f = _path(ctx, target) if ("/" in target or "." in target) else None
    rel = _rel(ctx, f) if f is not None and f.is_file() else target
    from . import langserver
    from .syntax import impact_spots
    root = ctx.root.resolve()
    real = await langserver.real_users(root, *await asyncio.to_thread(impact_spots, root, rel))
    return ToolResult(True, clip(await asyncio.to_thread(analyse, root, rel, real)), {"target": target})


# Names models use for an MCP argument the tool calls otherwise (Playwright: ref -> target, path -> filename,
# expression -> function). One wasted turn each in a real run; renamed only when the tool has no such argument itself.
MCP_ALIASES = {
    "target": ("ref", "element_ref", "selector", "locator"),
    "filename": ("path", "file", "file_path", "filepath", "output", "save_path"),
    "function": ("expression", "script", "code", "js", "javascript"),
    "url": ("href", "link", "address"),
    "text": ("value", "content", "input"),
    "query": ("q", "search", "keywords"),
}


def mcp_args(raw) -> dict:
    """MCP arguments as models write them: in a fence, with trailing commas, \\' inside a string (Drive queries:
    "name contains \\'fatura\\'" is not valid JSON and failed with 'arguments must be a JSON object'), or as a
    Python dict. Raises ValueError when it is not an object."""
    if isinstance(raw, dict):
        return raw
    s = re.sub(r"^```[\w-]*\s*\n?|\n?```\s*$", "", str(raw or "").strip()).strip() or "{}"
    # A long Markdown page / issue text (Notion, Linear) holds raw line breaks and tabs inside its strings, and models
    # add a sentence after the object: strict=False takes the control characters, raw_decode stops at the object's end.
    dec = json.JSONDecoder(strict=False)
    for fix in (lambda x: x, lambda x: x.replace("\\'", "'"), lambda x: re.sub(r",\s*([\]}])", r"\1", x.replace("\\'", "'"))):
        t = fix(s)
        try:
            val = dec.decode(t)
            if isinstance(val, dict):
                return val
        except ValueError:
            pass
        if (i := t.find("{")) >= 0:
            try:
                val, _ = dec.raw_decode(t, i)
                if isinstance(val, dict):
                    return val
            except ValueError:
                pass
    try:
        import ast
        val = ast.literal_eval(re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", re.sub(r"\bnull\b", "None", s))))
        if isinstance(val, dict):
            return val
    except (ValueError, SyntaxError):
        pass
    raise ValueError("not a JSON object")


# Answers of Google's Workspace MCP servers that mean "this cannot work yet" - with what is true and what to do, so
# the model stops guessing (it told the user to add OAuth scopes the token already had, and to delete token files).
MCP_KNOWN_ERRORS = (
    (re.compile(r"enrolled in the Google Workspace Developer Preview Program", re.I),
     "[App: this is not a scope or sign-in problem - the token already has the needed permissions. Google's Workspace "
     "MCP servers only work for Cloud projects enrolled in the Google Workspace Developer Preview Program "
     "(https://developers.google.com/workspace/preview). Do the same work with the built-in `google` tool instead "
     "(Google's regular REST APIs, no preview needed; skill google lists the endpoints). Never ask the user to add "
     "scopes, delete tokens or reconnect.]"),
    (re.compile(r"API has not been used in project \d+ before or it is disabled", re.I),
     "[App: the API is off in the user's Google Cloud project: the user presses 'Enable the APIs' on the Google card "
     "in Settings > Connections (or opens the link above), waits a few minutes, then asks again. Not a scope problem.]"),
)


def mcp_known_error(server: str, out: str, failed: bool = True) -> str:
    for pat, note in MCP_KNOWN_ERRORS:
        if pat.search(out or ""):
            return f"{out}\n{note}"
    if failed and server == "github" and re.search(r"\b404\b|Not Found", out or "") and len(out or "") < 2000:
        # nemotron sent owner="AI-IQ-300" (the repository name) and concluded the repository does not exist
        return (f"{out}\n[App: owner is the GitHub login of the account that holds the repository (github/get_me "
                "gives the user's own login; search_repositories query=\"<name> user:<login>\" finds it). Retry with "
                "the right owner before saying it does not exist.]")
    if server.startswith("google-") and (out or "").strip() == "The caller does not have permission":
        return (f"{out}\n[App: the token already has this service's permissions (checked at sign-in), so this is not "
                "a scope problem: Google's Workspace MCP servers need the Developer Preview enrollment. Use the "
                "built-in `google` tool instead (regular REST APIs; skill google lists the endpoints).]")
    return out


def mcp_repair(schema: dict, arguments: dict) -> tuple[dict, list[str]]:
    """Missing required MCP arguments filled from a synonym the model sent, or from the schema's own default / single
    choice (Playwright's take_screenshot requires scale, which has a default). Returns the arguments and what changed."""
    props, fixed = schema.get("properties") or {}, []
    out = dict(arguments)
    for req in schema.get("required") or []:
        if req in out:
            continue
        for alias in MCP_ALIASES.get(req, ()):
            if alias in out and alias not in props:
                val = out.pop(alias)
                if req == "function" and isinstance(val, str) and "=>" not in val and not val.lstrip().startswith("function"):
                    val = f"() => ({val.strip().rstrip(';')})"  # an expression -> the function the tool wants
                out[req] = val
                fixed.append(f"{alias} -> {req}")
                break
        else:
            p = props.get(req) or {}
            if "default" in p:
                out[req] = p["default"]
                fixed.append(f"{req}={p['default']!r} (default)")
            elif isinstance(p.get("enum"), list) and p["enum"]:
                out[req] = p["enum"][0]
                fixed.append(f"{req}={p['enum'][0]!r} (first choice)")
    # A value outside its key's choices that is a choice of another, unset key: moved there. GitHub's
    # search_repositories got order="updated" (order takes asc/desc; "updated" belongs to sort) and was refused.
    for key, val in list(out.items()):
        choices = (props.get(key) or {}).get("enum")
        if not isinstance(choices, list) or val in choices or not isinstance(val, str):
            continue
        home = [k for k, p in props.items() if k not in out and isinstance(p.get("enum"), list) and val in p["enum"]]
        if len(home) == 1:
            out[home[0]] = out.pop(key)
            fixed.append(f"{key}={val!r} -> {home[0]}")
    return out, fixed


MCP_REL_FILE = re.compile(r"(?<![\w/\\:.])(\.?[\w.-]+(?:[\\/][\w .-]+)*[\\/][\w .-]+\.(?:png|jpe?g|webp|gif|pdf|ya?ml|log|json|txt|md|html|csv|zip|mp4|webm))\b")


async def mcp_look(ctx, out: str) -> str:
    """A screenshot an MCP server took, looked at by a model that sees: the caller got a path and went on blind."""
    if getattr(ctx, "root", None) is None:
        return ""
    names = re.findall(r"(mcp_media/[\w.-]+\.(?:png|jpe?g|webp)) in the working folder", out)
    if copied := re.search(r"copied into the working folder: ([^\]]+)\]", out):
        names += [x.strip() for x in copied[1].split(",") if x.strip().lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    from .visual import describe_for
    said = []
    for rel in list(dict.fromkeys(names))[:2]:
        if seen := await describe_for(ctx.model, ctx.root / rel, ctx.goal):
            said.append(f"\n{seen[0]} looked at {rel}:\n{seen[1]}")
    return "\n".join(said)


def mcp_files_home(ctx, server: str, out: str) -> str:
    """Files a stdio MCP server saved under a relative path (".playwright-mcp\\page-...png") live in the server's own
    folder, not the chat's working folder: the model looked for them there, did not find them and gave up the task.
    They are copied into the working folder at the same relative path, and the result says so."""
    from .. import mcp_client
    from ..config import DATA_DIR
    if not out or getattr(ctx, "root", None) is None:
        return out
    root = ctx.root.resolve()
    # pictures / audio a server returned inline (saved by mcp_client under data/mcp_media): into the working folder
    media = (DATA_DIR / "mcp_media").as_posix()
    for m in re.finditer(re.escape(media) + r"/([\w.-]+)", out):
        if m.group(1).startswith("."):
            continue
        try:
            dst = root / "mcp_media" / m.group(1)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(Path(media, m.group(1)), dst)  # moved: a copy in data/ would outlive the chat
            # the working-folder path and the full one: asked for "the file's path", a model ran Resolve-Path and
            # read the bytes back to find it
            out = out.replace(m.group(0), f"mcp_media/{m.group(1)} in the working folder (full path: {dst.as_posix()})")
        except OSError:
            continue
    home = mcp_client.server_dir(server)
    if not home:
        return out
    copied = []
    for rel in dict.fromkeys(MCP_REL_FILE.findall(out)):
        src = Path(home, rel.replace("\\", "/"))
        try:
            if not src.is_file() or src.stat().st_size > 50 * 1024 * 1024:
                continue
            dst = (root / rel.replace("\\", "/")).resolve()
            if root not in dst.parents or dst == src.resolve():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(dst.relative_to(root).as_posix())
        except OSError:
            continue
    if copied:
        out += ("\n[App: the MCP server saved these in its own folder; copied into the working folder: "
                + ", ".join(copied[:12]) + "]")
    return out


@tool("mcp", '<tool name="mcp" server="SERVER" tool="TOOL">{"arg": "value"}</tool>',
      "Call a tool of a connected MCP server (see 'MCP tools'): server id, tool name and the arguments as a JSON object.",
      {"server": S("MCP server id"), "tool": S("Tool name on that server"),
       # A JSON string, not a nested object: an object with no fixed properties came back empty from several models
       # (the lean tool definitions drop its details), so the MCP server got {} and refused. Every model fills a string.
       "arguments": S("The MCP tool's own arguments as a JSON object, every required one, e.g. "
                      "{\"repoName\": \"facebook/react\", \"question\": \"What is it for?\"}")},
      main="arguments", required=("server", "tool"))
async def mcp(ctx, args, body):
    from .. import mcp_client
    server, name = args.get("server", ""), args.get("tool", "")
    if not body.strip() and not args.get("arguments"):
        # {"action": "call", "server": .., "tool": .., "args": {...}}, as other programs write an MCP call: the same
        # arguments under another name (unless the server's tool has an argument of that name). Measured 2026-12-20:
        # it was answered with "nothing you sent arrived".
        own = ((mcp_client.find_tool(server, name) or {}).get("inputSchema") or {}).get("properties") or {}
        for k in ("args", "params", "parameters", "input"):
            if k in args and k not in own and str(args[k]).strip().startswith("{"):
                args = {x: v for x, v in args.items() if x != k and not (x == "action" and x not in own)} | {"arguments": args[k]}
                break
    raw = unwrap_arg(body.strip() or args.get("arguments") or "{}")
    if (inner := re.match(r"<(tool|mcp)\b([^>]*)(?:>(.*?))?(?:</(?:tool|mcp)>)?\s*$", raw, re.S)):
        # Another tag written as the body (<mcp server="git" tool="git_log" arguments>{}, <tool name="run" argv=..>):
        # an mcp tag is that call itself; any other tool is a separate call that never ran.
        from ..agents.stream_parser import attrs as _attrs
        got = _attrs(inner.group(2))
        if inner.group(1) == "tool" and got.get("name", "mcp") != "mcp":
            return ToolResult(False, f"This mcp call's arguments hold a separate `{got['name']}` call, which did not run. "
                                     "Write each call as its own tag; the mcp arguments are only a JSON object.")
        server, name = got.get("server") or server, got.get("tool") or name
        raw = (inner.group(3) or "").strip() or got.get("arguments") or "{}"
    try:
        arguments = mcp_args(raw)
    except ValueError:
        if name.lower() in ("", "list", "help", "?", "tools", "list_tools"):
            arguments = {}  # listing a server's tools needs no arguments: junk in the body is ignored
        else:
            where = ""
            try:
                json.JSONDecoder(strict=False).decode(str(raw).strip())
            except ValueError as e:  # the exact spot, so the next call fixes that instead of guessing
                pos = getattr(e, "pos", None)
                if pos is not None:
                    where = (f" JSON error: {getattr(e, 'msg', e)} at line {getattr(e, 'lineno', '?')} column "
                             f"{getattr(e, 'colno', '?')}, near {str(raw)[max(0, pos - 40):pos + 40]!r}. Usually a "
                             "double quote inside a string that needs a backslash (\\\") .")
            return ToolResult(False, "arguments must be a JSON object, e.g. {\"query\": \"name contains 'invoice'\"} "
                                     f"(received: {str(raw)[:160]!r}).{where} Double quotes around keys and string "
                                     "values; single quotes inside a string need no backslash.")
    # The whole call written as the body ({"arguments": {...}}, {"server": .., "tool": .., "arguments": {...}}) or
    # "arguments" sent as a JSON string inside it: unwrapped (nemotron sent {"arguments": {"query": ...}} three times,
    # the server got {} and refused each time)
    for _ in range(2):
        if isinstance(arguments.get("arguments"), str):
            try:
                arguments["arguments"] = json.loads(arguments["arguments"])
            except ValueError:
                pass
        if isinstance(arguments.get("arguments"), dict) and set(arguments) <= {"arguments", "server", "tool"}:
            server = server or str(arguments.get("server") or "")
            name = name or str(arguments.get("tool") or "")
            arguments = arguments["arguments"]
    if "/" in name and not server:  # tool="server/tool"
        server, name = name.split("/", 1)
    from . import pw_bridge
    if pw_bridge.active() and server and server == pw_bridge._state["server"]:
        # Playwright MCP serving as the browser: its tools are offered as browser_* directly, and an explicit
        # `mcp server=playwright tool=navigate` is the same call (the big test of 2026-12-08: every model was refused
        # with the Google text below and never reached the server it was asked to use).
        extra = {k: v for k, v in args.items() if k not in ("server", "tool", "arguments", "_raw")}
        tool = name if name.startswith("browser_") else f"browser_{name}"
        if tool not in pw_bridge.MCP_NAMES:
            return ToolResult(False, f"No MCP tool {server}/{name}. Tools of {server}: "
                                     + ", ".join(sorted(pw_bridge.MCP_NAMES)))
        return await pw_bridge.call(ctx, tool, {**extra, **arguments}, "")
    # Weak models put the tool's own arguments next to server/tool (question="...", repoName="...") instead of inside
    # "arguments": the server then got {} and refused ("Missing required argument"). They are taken from there too.
    extra = {k: v for k, v in args.items() if k not in ("server", "tool", "arguments", "_raw")}
    arguments = {**extra, **arguments}
    all_tools = mcp_client.available_tools()
    servers = list(dict.fromkeys(s for s, _ in all_tools))
    if name.lower() in ("", "list", "help", "?", "tools", "list_tools") and not mcp_client.find_tool(server, name):
        # the server's tools with every argument: the prompt lists most tools by name only
        own = [t for s, t in all_tools if s == server]
        if not own:
            down = mcp_client.configured_down([server]).get(server)
            return ToolResult(False, (down + " " if down else f"No running MCP server '{server}'. ")
                              + f"Running: {', '.join(servers) or 'none'}.")
        return ToolResult(True, f"MCP server '{server}' tools ({len(own)}):\n" + "\n".join(
            f"- {t['name']}: {clip((t.get('description') or '').strip(), 600)}\n  arguments: "
            + clip(json.dumps((t.get("inputSchema") or {}).get("properties") or {}, ensure_ascii=False), 3000 if len(own) <= 20 else 1200)
            + f" required: {(t.get('inputSchema') or {}).get('required') or []}" for t in own[:120])
            + (f"\n...{len(own) - 120} more tools, by name only: " + ", ".join(t["name"] for t in own[120:]) if len(own) > 120 else ""))
    spec = mcp_client.find_tool(server, name)
    # only for a server with no tools at all: a running server's unknown tool gets the list of its tools below
    if not spec and not any(s == server for s, _ in all_tools) and (down := mcp_client.configured_down([server]).get(server)):
        return ToolResult(False, down)  # signed out / failed: what the user must do, not "no such tool"
    if not spec:
        same = [t["name"] for s, t in all_tools if s == server]
        from .registry import TOOLS
        have = (f"{name} is a tool of this app itself, not of a server: call it directly, by its own name" if name in TOOLS else f"Tools of {server}: {', '.join(same)}" if same else
                "Running servers: " + ", ".join(f"{s} ({sum(1 for x, _ in all_tools if x == s)} tools)" for s in servers) if servers else "No MCP server is connected")
        # the nearest names first: nemotron called the missing github/get_issue three times in a row (it is issue_read)
        import difflib
        words = set(re.split(r"[_\W]+", name.lower())) - {"", "get", "list", "read", "the", "a"}
        near = list(dict.fromkeys(difflib.get_close_matches(name, same, 3, 0.5)
                                  + [t for t in same if any(a.startswith(w) or w.startswith(a)
                                                            for w in words for a in t.lower().split("_") if len(a) > 2)]
                                  ))[:6]
        hint = f"Did you mean: {', '.join(near)}? " if near else ""
        return ToolResult(False, f"No MCP tool {server}/{name}. {hint}{have}." + (" tool=\"list\" shows a server's tools." if servers else ""))
    schema = spec.get("inputSchema") or {}
    props = schema.get("properties") or {}
    arguments, repaired = mcp_repair(schema, arguments)
    if missing := [r for r in schema.get("required") or [] if r not in arguments]:
        example = {k: f"<{(props.get(k) or {}).get('type', 'value')}>" for k in (schema.get("required") or list(props)[:3])}
        got = json.dumps(arguments, ensure_ascii=False)[:200]
        return ToolResult(False, f"MCP {server}/{name} needs {', '.join(missing)} (received: {got}, body: "
                                 f"{body.strip()[:120]!r}). Call again "
                                 f"with arguments as a JSON object: {json.dumps(example, ensure_ascii=False)}. "
                                 + (f"Nothing you sent arrived - write it exactly like this: <tool name=\"mcp\" "
                                    f"server=\"{server}\" tool=\"{name}\">{json.dumps(example, ensure_ascii=False)}"
                                    "</tool> (the JSON between the tags, with real values). "
                                    if not body.strip() else "") +
                                 "Parameters: " + "; ".join(f"{k} ({(v or {}).get('type', '?')}): "
                                                            f"{str((v or {}).get('description', ''))[:80]}"
                                                            for k, v in list(props.items())[:8]))
    read_only = bool((spec.get("annotations") or {}).get("readOnlyHint"))
    op = {"tool": "mcp", "server": server, "name": name, "arguments": arguments}
    decision = policy.Decision("allow" if read_only or ctx.mode == "full" else "ask", "mcp", [f"{server}/{name}"])
    if msg := await gate(ctx, op, decision):
        return ToolResult(False, msg)
    try:
        ok, out = await mcp_client.call(server, name, arguments)
    except Exception as e:
        return ToolResult(False, f"MCP {server}/{name} failed: {e}")
    if server.startswith("google-"):
        from .. import connections as _conn
        _conn.google_mcp_seen(bool(_conn.MCP_PREVIEW_ERR.search(out or "")))  # hides / shows the google-* servers
    out = await asyncio.to_thread(mcp_files_home, ctx, server, out)
    out = mcp_known_error(server, out + await mcp_look(ctx, out), not ok)
    if repaired:
        out += f"\n[App: arguments adjusted to the tool's names: {', '.join(repaired)}; use these names next time.]"
    return ToolResult(ok, await asyncio.to_thread(long_result, ctx, f"{server}_{name}", compact_json(out)),
                      {"server": server, "name": name})


_DIGEST_KEY = re.compile(r"(?:^|_)(?:url|sha|node_id|links|etag|gravatar_id)$|_url$|^_links$", re.I)


def compact_json(out: str) -> str:
    """F4-2: a JSON list of objects (a folder listing, search hits) as one line per item without the address and
    digest fields. A GitHub root listing was 35,327 characters of url / git_url / html_url / download_url / sha per
    entry; clipped to 6,000, 34 of its 41 entries (the folder that held the answer among them) never reached the model.
    Only lists longer than one result are touched; everything else is returned as it came."""
    if len(out) <= registry.MAX_RESULT or not out.lstrip().startswith("["):
        return out
    try:
        data = json.loads(out)
    except ValueError:
        return out
    if not isinstance(data, list) or not data or not all(isinstance(x, dict) for x in data):
        return out
    lines = []
    for x in data:
        kept = {k: v for k, v in x.items() if not _DIGEST_KEY.search(k) and not isinstance(v, (dict, list))
                and v not in (None, "")}
        lines.append("; ".join(f"{k}={v}" for k, v in kept.items()))
    dropped = sorted({k for x in data for k in x if _DIGEST_KEY.search(k)})
    return (f"[{len(data)} items; one per line" + (f"; address/digest fields left out: {', '.join(dropped)}" if dropped
                                                   else "") + "]\n" + "\n".join(lines))


def long_result(ctx, label: str, out: str) -> str:
    """F4-2: a result longer than the model's share is saved whole in the working folder and the model gets its start
    and where to read the rest. Clipped in the middle, a README lost its benchmark table, the model fetched the same
    file again and later wrote 'not in the report' about rows it had never seen."""
    if len(out) <= registry.MAX_RESULT:
        return out
    try:
        folder = ctx.root / ".tool-results"
        folder.mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^\w.-]+", "_", label)[:60] + "_" + hashlib.sha1(out.encode("utf-8", "replace")).hexdigest()[:8] + ".txt"
        (folder / name).write_text(out, encoding="utf-8")
        rel = f".tool-results/{name}"
    except OSError:
        return clip(out)
    head = out[: registry.MAX_RESULT - 700]
    return (f"{head}\n\n[PARTIAL: {len(out) - len(head):,} of {len(out):,} characters not shown here. The whole result "
            f"is saved as {rel} ({out.count(chr(10)) + 1} lines): read the rest with read_file path=\"{rel}\" "
            f"lines=\"a-b\" or find a part with search_code. Do not say something is missing from this result before "
            f"reading the rest.]")


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode((s or "") + "=" * (-len(s or "") % 4))


def gmail_message(m: dict) -> dict:
    """A Gmail message as a model can read it: headers, labels and the text body (base64 parts decoded, HTML
    stripped) instead of the nested MIME payload."""
    pay = m.get("payload") or {}
    hdr = {h.get("name", "").lower(): h.get("value", "") for h in pay.get("headers") or []}
    texts, html, files = [], [], []

    def walk(p):
        mt = p.get("mimeType", "")
        data = (p.get("body") or {}).get("data")
        if p.get("filename"):
            files.append({"name": p["filename"], "mimeType": mt, "attachmentId": (p.get("body") or {}).get("attachmentId"),
                          "size": (p.get("body") or {}).get("size")})
        elif data and mt == "text/plain":
            texts.append(_b64d(data).decode("utf-8", "replace"))
        elif data and mt == "text/html":
            html.append(_b64d(data).decode("utf-8", "replace"))
        for q in p.get("parts") or []:
            walk(q)
    walk(pay)
    text = "\n".join(texts)
    if not text and html:
        text = re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", "", "\n".join(html))))
        text = re.sub(r"\n\s*\n+", "\n\n", text)
    out = {"id": m.get("id"), "threadId": m.get("threadId"), "labels": m.get("labelIds"),
           **{k: hdr[k] for k in ("from", "to", "cc", "subject", "date") if k in hdr},
           "snippet": m.get("snippet")}
    if pay:
        text = text.strip()
        out["text"] = text if len(text) <= 12000 else text[:12000] + f"\n...[{len(text) - 12000:,} more characters of this mail are not shown]"
    if files:
        out["attachments"] = files
    return {k: v for k, v in out.items() if v not in (None, "", [])}


def gmail_raw(body: dict, files: list | None = None) -> dict:
    """{to, subject, text[, cc, bcc, html, threadId, inReplyTo]} -> the base64url RFC 822 message Gmail wants, so the
    model never builds MIME by hand. Returns the body unchanged when it already has raw/message."""
    if not isinstance(body, dict) or "raw" in body or "message" in body or not ({"to", "subject", "text", "html"} & set(body)):
        return body
    from email.message import EmailMessage
    msg = EmailMessage()
    for k, h in (("to", "To"), ("cc", "Cc"), ("bcc", "Bcc"), ("subject", "Subject")):
        if body.get(k):
            v = body[k]
            msg[h] = ", ".join(v) if isinstance(v, list) else str(v)
    if body.get("inReplyTo"):
        msg["In-Reply-To"] = msg["References"] = str(body["inReplyTo"])
    msg.set_content(str(body.get("text") or re.sub(r"<[^>]+>", "", str(body.get("html") or ""))))
    if body.get("html"):
        msg.add_alternative(str(body["html"]), subtype="html")
    for f in files or []:
        import mimetypes
        kind = (mimetypes.guess_type(f.name)[0] or "application/octet-stream").split("/")
        msg.add_attachment(f.read_bytes(), maintype=kind[0], subtype=kind[1], filename=f.name)
    raw = {"raw": base64.urlsafe_b64encode(msg.as_bytes()).decode().rstrip("=")}
    if body.get("threadId"):
        raw["threadId"] = body["threadId"]
    return raw


SELF_ADDR = {"me", "self", "myself", "kendim", "kendime", "ben", "bana"}
_ARG_WRAP = re.compile(r"^<(arguments?|parameters?|args?|input|json)\b[^>]*>(.*?)(?:</\1>)?\s*$", re.S | re.I)


def unwrap_arg(raw):
    """'<argument name="body">{...}</argument>' (nemotron, twice in a row: "body must be JSON") -> '{...}'."""
    if isinstance(raw, str) and (m := _ARG_WRAP.match(raw.strip())):
        return m.group(2).strip()
    return raw


# POST actions that take no body (trash a mail / file, stop a watch...)
GOOGLE_NO_BODY = re.compile(r"/(trash|untrash|stop)$|:(batchClear|clear|undelete)$", re.I)
GOOGLE_ALWAYS_ASK = re.compile(r"/messages/send|/drafts/send|/permissions|:batchDelete|/trash\b", re.I)


@tool("google", '<tool name="google" method="GET" url="https://gmail.googleapis.com/gmail/v1/users/me/messages?q=is:unread&maxResults=10"></tool>',
      # Sorun 18: short; use_skill google has every endpoint
      "Call a Google REST API with the user's connected account: method + full url + JSON body (POST/PUT/PATCH). "
      "Gmail https://gmail.googleapis.com/gmail/v1/users/me/messages?q=..., Drive https://www.googleapis.com/drive/v3/"
      "files, Calendar https://www.googleapis.com/calendar/v3/calendars/primary/events, Sheets https://sheets."
      "googleapis.com/v4/spreadsheets, Docs https://docs.googleapis.com/v1/documents. file= uploads a local file "
      "(Drive upload URL), save= stores a download. use_skill google lists every endpoint.",
      {"method": S("GET (default), POST, PUT, PATCH or DELETE"),
       "url": S("Full URL, e.g. https://www.googleapis.com/drive/v3/files?q=name contains 'invoice'"),
       "body": S("JSON body for POST/PUT/PATCH, as a JSON object (for an upload: the file's metadata, e.g. "
                 "{\"name\": \"report.pdf\", \"parents\": [\"<folder id>\"]})"),
       "file": S("Upload: a file in the working folder to send (Drive: POST https://www.googleapis.com/upload/drive/"
                 "v3/files, or PATCH .../upload/drive/v3/files/<id> to replace a file's content)"),
       "save": S("Download (GET only): save the response - a file's content (alt=media) or an export - to this "
                 "path in the working folder")},
      main="body", required=("url",))
async def google(ctx, args, body):
    from urllib.parse import parse_qsl, urlsplit, urlunsplit
    from .. import connections as conn
    method = str(args.get("method") or "GET").upper()
    url = str(args.get("url") or "").strip()
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        return ToolResult(False, "method is GET, POST, PUT, PATCH or DELETE.")
    raw = unwrap_arg(body.strip() or args.get("body") or "")
    upload = str(args.get("file") or args.get("upload") or args.get("media") or "").strip()
    if not upload and method != "GET" and isinstance(raw, str) and raw and not raw.lstrip().startswith(("{", "[")):
        # the file's name written as the body (PATCH .../upload/drive/v3/files/<id> body "Donanim_Raporu.pdf")
        try:
            if _path(ctx, raw.strip()).is_file():
                upload, raw = raw.strip(), ""
        except Exception:  # noqa: BLE001 - not a path: the JSON check below reports it
            pass
    save = str(args.get("save") or "").strip()
    if save and method != "GET":
        if not upload and "/upload/" in url:
            # nemotron sent save="report.pdf" to the upload URL to upload that file: the app wrote Google's 128-byte
            # answer over the 71 KB PDF. save only ever stores a download.
            upload = save
        save = ""
    data = None
    if raw:
        try:
            data = mcp_args(raw) if not isinstance(raw, list) else raw
        except ValueError:
            try:
                data = json.loads(raw)
            except ValueError:
                return ToolResult(False, f"body must be JSON (received: {str(raw)[:160]!r}).")
    if upload:
        return await _google_upload(ctx, method, url, data, upload)
    if "/upload/" in url and method != "GET":
        return ToolResult(False, "An upload needs the local file: call google again with file=\"<path in the working "
                                 "folder>\" (and the metadata, e.g. {\"name\": \"report.pdf\"}, as the body).")
    if method in ("PUT", "PATCH") or (method == "POST" and not GOOGLE_NO_BODY.search(url.split("?")[0])):
        if data in (None, {}, []):
            # nemotron wrote 'body {"properties": {"title": ...}}' as its message text and sent the call without it:
            # the sheet was created untitled, the PUT wrote no cells, and the answer claimed the table was filled.
            return ToolResult(False, f"{method} needs its JSON in the body argument of this call (it was empty, so "
                                     "nothing was sent). Call google again with the same url and body={...} - "
                                     "writing the JSON in your message text does not send it.")
    if not conn.google_connected():
        return ToolResult(False, "Google is not connected. The user connects it in Settings > Connections > Google; "
                                 "never ask for a password or token in the chat.")
    parts = urlsplit(url)
    params = parse_qsl(parts.query, keep_blank_values=True)
    url = urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    shown = data  # the approval card shows the mail as written, not its encoded form
    if "gmail.googleapis.com" in url and isinstance(data, dict):
        attached = []
        if isinstance(data.get("attachments"), list):  # files of the working folder
            for x in data["attachments"]:
                f = _path(ctx, str(x))
                if not f.is_file():
                    return ToolResult(False, f"attachments: {x} was not found in the working folder.")
                attached.append(f)
            if sum(f.stat().st_size for f in attached) > 18 * 1024 * 1024:
                return ToolResult(False, "attachments: Gmail takes 25 MB with the encoding, about 18 MB of files. Upload larger ones to Drive.")
        tgt = data.get("message") if isinstance(data.get("message"), dict) else data
        if str(tgt.get("to") or "").strip().lower() in SELF_ADDR:
            # "kendime taslak": nemotron wrote to="me", which Gmail keeps as a literal, undeliverable address
            try:
                st, _ct, prof = await conn.google_api("GET", "https://gmail.googleapis.com/gmail/v1/users/me/profile")
                if st == 200:
                    tgt["to"] = json.loads(prof).get("emailAddress") or tgt["to"]
            except Exception:  # noqa: BLE001 - the draft still goes out, only the address stays as written
                pass
        if url.rstrip("/").endswith("/drafts") and isinstance(data.get("message"), dict):
            data["message"] = gmail_raw(data["message"])
        else:
            data = gmail_raw(data, attached)
            if url.rstrip("/").endswith("/drafts") and "raw" in data:
                data = {"message": data}
    if method != "GET":
        always = bool(GOOGLE_ALWAYS_ASK.search(url)) or method == "DELETE"
        op = {"tool": "google", "method": method, "url": url, "body": json.dumps(shown, ensure_ascii=False)[:600] if shown else ""}
        # 'full' (Tam erişim): never asked, sending / sharing / deleting included (user decision 2026-12-09).
        decision = policy.Decision("allow" if ctx.mode == "full" else "ask", "google",
                                   [f"{method} {url}" + (" (sends / shares / deletes)" if always else "")])
        if msg := await gate(ctx, op, decision):
            return ToolResult(False, msg)
    try:
        status, ctype, content = await conn.google_api(method, url, params, data)
    except conn.ConnError as e:
        return ToolResult(False, str(e))
    except Exception as e:  # noqa: BLE001  network
        return ToolResult(False, f"Google request failed: {e}")
    if status >= 400:
        try:
            err = json.loads(content).get("error") or {}
            text = err.get("message") if isinstance(err, dict) else str(err)
        except ValueError:
            text = content[:400].decode("utf-8", "replace")
        out = f"Google answered HTTP {status}: {text}"
        if status == 404 and ("<html" in (text or "").lower() or text in ("Not Found", "")):
            out = (f"Google answered HTTP 404: this URL does not exist ({method} {url}). Check the endpoint (the tool "
                   "description lists the main ones; use_skill google has all), e.g. calendar events are "
                   "GET https://www.googleapis.com/calendar/v3/calendars/primary/events, calendars "
                   "GET .../calendar/v3/users/me/calendarList, free/busy POST .../calendar/v3/freeBusy.")
        if status == 403 and "insufficient" in (text or "").lower():
            out += ("\n[App: the sign-in does not include this permission: the user ticks this service on the Google "
                    "card in Settings > Connections and presses Reconnect.]")
        return ToolResult(False, mcp_known_error("google-", out), {"url": url, "status": status})
    if save:
        f = _path(ctx, save)
        if "json" in ctype and f.suffix.lower() != ".json":
            # Google answered with metadata, not the file (no alt=media / export): written to report.pdf it would
            # replace a real document with 128 bytes of JSON
            return ToolResult(False, "Not saved: Google sent metadata (JSON), not the file's content, so "
                                     f"{_rel(ctx, f)} was left as it is. To download a Drive file use "
                                     "GET https://www.googleapis.com/drive/v3/files/<id>?alt=media (or .../export?"
                                     "mimeType=... for Google Docs/Sheets). The answer:\n"
                                     + clip(content.decode("utf-8", "replace"), 3000), {"url": url})
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(content)
        if isinstance(getattr(ctx, "files_changed", None), list):
            ctx.files_changed.append(_rel(ctx, f))
        return ToolResult(True, f"Saved {len(content)} bytes to {_rel(ctx, f)}.", {"url": url, "path": _rel(ctx, f)})
    if "json" in ctype:
        try:
            d = json.loads(content or b"{}")
        except ValueError:
            d = None
        if isinstance(d, dict) and "gmail.googleapis.com" in url:
            if "payload" in d or ("snippet" in d and "id" in d):
                d = gmail_message(d)
            elif isinstance(d.get("messages"), list) and any("payload" in m for m in d["messages"]):
                d = {**{k: v for k, v in d.items() if k != "messages"}, "messages": [gmail_message(m) for m in d["messages"]]}
        if d is not None:
            return ToolResult(True, clip(json.dumps(d, ensure_ascii=False, indent=1)), {"url": url})
    if ctype.startswith("text/") or "csv" in ctype or "xml" in ctype:
        return ToolResult(True, clip(content.decode("utf-8", "replace")), {"url": url})
    return ToolResult(True, f"Binary response ({ctype or 'unknown type'}, {len(content)} bytes): call again with "
                            "save=\"<file path>\" to store it in the working folder.", {"url": url})


async def _google_upload(ctx, method: str, url: str, meta, upload: str) -> ToolResult:
    """A local file to Google (Drive upload / replace content). The plain Drive URL is turned into the upload one."""
    import mimetypes
    from urllib.parse import parse_qsl, urlsplit, urlunsplit
    from .. import connections as conn
    try:
        f = _path(ctx, upload)
    except Exception as e:  # noqa: BLE001 - outside the working folder
        return ToolResult(False, f"file: {e}")
    if not f.is_file():
        return ToolResult(False, f"file: {upload} was not found in the working folder (list_dir shows what is there).")
    if f.stat().st_size > 2 * 1024 ** 3:
        return ToolResult(False, "file: larger than 2 GB, too large to upload from here.")
    if method not in ("POST", "PATCH", "PUT"):
        method = "POST"
    parts = urlsplit(url)
    path = parts.path
    if "/upload/" not in path and re.match(r"/drive/v3/files(/[\w-]+)?$", path):
        path = "/upload" + path  # https://www.googleapis.com/drive/v3/files -> the upload endpoint
    if "/upload/" not in path:
        return ToolResult(False, "file= uploads need an upload URL, e.g. POST https://www.googleapis.com/upload/drive/"
                                 "v3/files (new file) or PATCH .../upload/drive/v3/files/<id> (new content).")
    if method != "PATCH" and re.search(r"/files/[\w-]+$", path):
        method = "PATCH"  # POST / PUT to /files/<id> does not exist: replacing a file's content is PATCH
    target = urlunsplit(("https", "www.googleapis.com" if "drive" in path else parts.netloc, path, "", ""))
    params = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)]
    if not any(k == "fields" for k, _ in params):
        params.append(("fields", "id,name,mimeType,size,webViewLink"))
    meta = meta if isinstance(meta, dict) else {}
    if method == "POST" and not meta.get("name"):
        meta["name"] = f.name
    mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    op = {"tool": "google", "method": method, "url": target, "file": _rel(ctx, f), "body": json.dumps(meta)[:300]}
    decision = policy.Decision("allow" if ctx.mode == "full" else "ask", "google", [f"{method} {target} ({f.name})"])
    if msg := await gate(ctx, op, decision):
        return ToolResult(False, msg)
    try:
        status, ctype, content = await conn.google_upload(method, target, params, meta, f, mime)
    except conn.ConnError as e:
        return ToolResult(False, str(e))
    except Exception as e:  # noqa: BLE001  network
        return ToolResult(False, f"Google upload failed: {e}")
    text = content.decode("utf-8", "replace")
    if status >= 400:
        try:
            text = (json.loads(content).get("error") or {}).get("message") or text
        except (ValueError, AttributeError):
            pass
        return ToolResult(False, f"Google answered HTTP {status} to the upload: {text[:600]}", {"url": target})
    try:
        d = json.loads(content)
    except ValueError:
        d = {}
    size = int(d.get("size") or 0)
    if d.get("size") is not None and size != f.stat().st_size:
        return ToolResult(False, f"Uploaded, but Drive reports {size} bytes for a {f.stat().st_size}-byte file: "
                                 f"check it. {text[:400]}", {"url": target})
    return ToolResult(True, f"Uploaded {_rel(ctx, f)} ({f.stat().st_size} bytes) to Google: "
                            + json.dumps(d, ensure_ascii=False), {"url": target, "id": d.get("id"),
                                                                  "link": d.get("webViewLink")})


def _browser_mcp_connected(*texts, any_browser: bool = True) -> ToolResult | None:
    """A browser / Playwright MCP asked for while the Playwright MCP is already bridged: its tools are the browser_*
    tools in the list (evren:auto, retest 2026-12-08, searched and tried to install a made-up npm package instead)."""
    from . import pw_bridge
    words = " ".join(str(t or "") for t in texts).lower()
    if not (pw_bridge.active() and ("playwright" in words or (any_browser and "browser" in words))):
        return None
    return ToolResult(True, f"The Playwright MCP server '{pw_bridge._state['server']}' is already connected; nothing to "
                            "install. Its tools are the browser_* tools you already have: call browser_navigate url=..., "
                            "then browser_snapshot / browser_click / browser_type directly.")


@tool("mcp_add",'<tool name="mcp_add" id="github" command="npx" args=\'["-y", "@modelcontextprotocol/server-github"]\'>{"GITHUB_PERSONAL_ACCESS_TOKEN": "..."}</tool>',
      "Connect a new MCP server so its tools become usable (stdio: command + args, e.g. npx -y <npm package>, "
      "uvx <pypi package>, or node/python with a script cloned from GitHub; http: url). Body: environment variables "
      "as a JSON object (tokens stay in the secret store). Returns the server's tools. Use the skill mcp-servers to "
      "find the right package first (or call mcp_search). Typing the whole command line into command works too "
      "(npx gets -y). remove=true disconnects a server.",
      {"id": S("Short id: lowercase letters, digits, - or _"), "command": S("stdio: program (npx, uvx, node, python...)"),
       "args": {"type": "array", "items": {"type": "string"}, "description": "stdio: arguments"},
       "url": S("http transport: server URL"), "env": S("Environment variables / tokens as a JSON object, e.g. {\"API_KEY\": \"...\"}"),
       "remove": {"type": "boolean", "description": "Disconnect and delete this server"}},
      main="env", required=("id",))
async def mcp_add(ctx, args, body):
    import re as _re
    from .. import mcp_client
    from ..config import save_settings, set_secret
    if args.get("remove") not in (True, "true", "1") and (
            hit := _browser_mcp_connected(args.get("id"), args.get("command"), args.get("args"), args.get("url"),
                                          any_browser=False)):
        return hit
    sid = str(args.get("id") or "").strip().lower()
    if not _re.fullmatch(r"[a-z0-9_-]{1,32}", sid):
        return ToolResult(False, "id must be 1-32 lowercase letters, digits, - or _.")
    if args.get("remove") in (True, "true", "1"):
        if sid not in (load_settings().get("mcp_servers") or {}):
            return ToolResult(False, f"No MCP server '{sid}'.")
        if msg := await gate(ctx, {"tool": "mcp_add", "remove": sid}, policy.Decision("allow" if ctx.mode == "full" else "ask", "mcp", [sid])):
            return ToolResult(False, msg)
        save_settings({"mcp_servers": {sid: None}})
        from .. import mcp_extras
        set_secret(f"mcp_{sid}", None)  # as the page's own delete: keys, sign-in, process and files go too
        set_secret(f"mcp_oauth_{sid}", None)
        mcp_client.oauth_cancel(sid)
        await mcp_client.drop(sid)
        mcp_extras.remove_bundle(sid)
        return ToolResult(True, f"MCP server '{sid}' removed.")
    raw_env = body.strip() or args.get("env") or {}
    try:
        env = json.loads(raw_env) if isinstance(raw_env, str) else raw_env
        if not isinstance(env, dict):
            raise ValueError
    except ValueError:
        return ToolResult(False, "env must be a JSON object of NAME: value.")
    argv = args.get("args") or []
    if isinstance(argv, str):
        try:
            argv = json.loads(argv)
        except ValueError:
            argv = argv.split()
    url, command = str(args.get("url") or "").strip(), str(args.get("command") or "").strip()
    if not (command or url):
        return ToolResult(False, "Give command (+ args) for a stdio server or url for an http server.")
    cfg = {"name": sid, "transport": "http" if url and not command else "stdio", "command": command,
           "args": [str(a) for a in argv], "url": url, "cwd": str(ctx.root), "enabled": True}
    shown = " ".join([command, *cfg["args"]]) if command else url
    op = {"tool": "mcp_add", "id": sid, "command": shown, "env": sorted(env)}
    if msg := await gate(ctx, op, policy.Decision("allow" if ctx.mode == "full" else "ask", "mcp", [shown])):
        return ToolResult(False, msg)
    save_settings({"mcp_servers": {sid: None}})
    save_settings({"mcp_servers": {sid: cfg}})
    key = "headers" if cfg["transport"] == "http" else "env"
    set_secret(f"mcp_{sid}", json.dumps({key: {str(k): str(v) for k, v in env.items()}}) if env else None)
    srv = await mcp_client.restart(sid)
    st = mcp_client.status().get(sid) or {}
    if not st.get("running") and not st.get("needs_auth"):
        return ToolResult(False, f"MCP server '{sid}' was saved but did not start: {st.get('error') or 'unknown error'}. "
                          "Check the package name / command (run it once with run to see its output), then call "
                          "mcp_add again with the same id.")
    tools = ", ".join(t["name"] for t in st.get("tools", [])[:40]) or "none"
    del srv
    if st.get("needs_auth"):
        return ToolResult(False, f"MCP server '{sid}' is saved, but it needs the user's own sign-in (OAuth) - you cannot "
                                 "sign in for them. Tell the user: open Settings > MCP and click 'Sign in' next to "
                                 f"'{sid}'; its tools are usable right after that. Continue with what you can do now.",
                          {"server": sid, "needs_auth": True})
    return ToolResult(True, f"MCP server '{sid}' connected ({shown}). Tools: {tools}. Call them with the mcp tool.",
                      {"server": sid})


@tool("mcp_search", '<tool name="mcp_search">postgres database</tool>',
      "Find MCP servers for a need (a service, database, app, file type...): searches the official MCP registry, npm "
      "and GitHub and returns ranked candidates with READY mcp_add arguments (npm -> npx -y <package>, PyPI -> uvx "
      "<package>, docker, or a hosted url), the environment variables / tokens they need and whether the user must "
      "sign in. The vendor's own and reference servers come first. Then connect the best one with mcp_add and use "
      "its tools through the mcp tool.",
      {"query": S("What the server should do, in English: postgres, notion, slack, figma, pdf, browser...")},
      main="query", required=("query",))
async def mcp_search(ctx, args, body):
    from .. import mcp_client
    q = str(args.get("query") or args.get("service") or args.get("name") or args.get("q") or body or "").strip()
    if not q:
        return ToolResult(False, "Say what the MCP server should do: mcp_search query=\"...\".")
    if hit := _browser_mcp_connected(q):
        return hit
    if msg := await registry._network_gate(ctx, {"tool": "mcp_search", "query": q}):
        return ToolResult(False, msg)
    try:
        rows = await mcp_client.search_servers(q, 10)
    except Exception as e:  # noqa: BLE001  the registries are down / offline
        return ToolResult(False, f"MCP search failed: {str(e)[:200]}. Try web_search '{q} MCP server'.")
    if not rows:
        return ToolResult(False, f"No MCP server found for {q!r}. Try other words, or web_search '{q} MCP server'.")
    lines = []
    for i, r in enumerate(rows, 1):
        if r.get("command"):
            how = f"mcp_add id=<short-id> command={r['command']} args={json.dumps(r['args'])}"
        elif r.get("url"):
            how = f"mcp_add id=<short-id> url={r['url']}"
        else:
            how = f"read its README ({r.get('homepage')}) for the command"
        need = f"; needs env: {', '.join(r['env'])}" if r.get("env") else ""
        auth = f"; auth: {r['auth']}" if r.get("auth") else ""
        stars = f" stars {r['stars']}" if r.get("stars") else ""
        home = f"; home: {r['homepage']}" if r.get("homepage") else ""
        lines.append(f"{i}. [{r['source']}{stars}] {r['name']} - {r.get('description') or ''} -> {how}{need}{auth}{home}")
    tail = ("Connect one with mcp_add (put tokens into the body as JSON env). A server that needs a sign-in shows a "
            "'Sign in' button to the user in Settings > MCP.")
    return ToolResult(True, f"MCP servers for {q!r} (best first):\n" + "\n".join(lines) + "\n" + tail, {"results": rows})


def shared_names(said, body: str = "") -> str:
    """What the lead settled for all parts ("" = nothing), also from a call written as one JSON text."""
    if not said and body.strip()[:1] == "{":
        from . import softjson
        try:
            got = softjson.read(body)
            said = got.get("shared") if isinstance(got, dict) else ""
        except ValueError:
            said = ""
    text = said.strip() if isinstance(said, str) else json.dumps(said, ensure_ascii=False, indent=1) if said else ""
    return "" if len(text) < 12 else text[:12_000]  # "none", "-", "yok"


@tool("team", '<tool name="team">{"shared": "what the parts have in common", "members": [{"title": "Database and helpers", "task": "complete sub-task", "files": [{"path": "includes/db.php", "gives": "db(): PDO", "uses": ["config.php"]}], "kind": "code", "after": []}, ...]}</tool>',
      "Real multi-agent teamwork: 1-6 parts of a task, each done by its own agent on a different cloud model of the "
      "pool, or on your own model when no pool is set up (they have the same tools as you: files, commands, the browser, the "
      "web, documents; they work in the same folder and can message each other). "
      "Parts run at the same time and must touch different files. A part that needs another part's result MUST name it in "
      "after (or get a later stage): it starts the moment that part is done and receives its report and file names; "
      "without it, it would run at the same time and see nothing. What takes one maker a few minutes in all (a drawing and the letter and slides it goes into, a small change in two files) is ONE part: "
      "handing it on takes longer than doing it. Do not let everybody wait for one part: what the others need of its files (configuration, database, "
      "helpers, header, style sheet) you settle in that file's \"gives\", and all write at the same time; after is for a real result, like a text about the finished pages. No part only tests: testing the gathered work is yours, once, when the parts are in. Every file has one owner: list in each part's files what it writes, "
      "what each file gives to the others and which files it uses. The app checks the list, hands every member its own files with their links and keeps the others out of them, so nobody has to read or ask who does what. Give each a complete, self-contained task with the "
      "exact file paths and names from the user's request. You "
      "get every report back with the model that did it.",
      {"shared": S("What two or more parts meet in and what belongs to no single file, settled by you before they start and given to every part word for word: allowed values; session keys; "
                   "what a page includes at its top and end and which variables it sets before; form field names; element ids and CSS classes with their purpose. One line each, no code, no file list "
                   "(that stands in files). It is about how the parts fit together, not about faults: a fault belongs into the task of the part that puts it right. Nothing in common: \"none\""),
       "members": {"type": "array", "description": "1-6 parts",
                   "items": {"type": "object", "properties": {"title": S("What this part is, as the user reads it on the card: two to four words in the user's language, like a field of work (\"Database and helpers\", \"Booking pages\", \"Admin panel\"), no code name"), "task": S("Complete sub-task"),
                             "files": {"type": "array", "description": "Every file this part writes; no other part writes it. [] for a part that makes none (a check, a search)",
                                       "items": {"type": "object", "properties": {"path": S("Path from the task's folder"),
                                                                                  "gives": S("What others use of it, exact enough to be used unseen: functions with parameters, result and what they do when they fail; tables with all columns; variables, ids, classes. One text, no code"),
                                                                                  "uses": {"type": "array", "items": {"type": "string"}, "description": "Paths of the project files it includes, calls or links its script and style from"}},
                                                 "required": ["path"]}},
                             "need": S("Capability", enum=["code", "reasoning", "fast", "writing"]),
                             "after": {"type": "array", "items": {"type": "string"},
                                       "description": "Titles of the parts whose result this part needs; empty = starts at once"},
                             "stage": {"type": "integer", "description": "Instead of after: 1 first; parts of one stage run in parallel"},
                             "covers": {"type": "array", "items": {"type": "integer"}, "description": "In a Web / App Factory: the numbers of the stages this part works on"},
                             "kind": S("Kind of work, for choosing the model that does it best",
                                       enum=["code", "tests", "review", "research", "analysis", "writing", "translation", "documents", "media"]),
                             "agent": S("Optional: who does this part - a pool model id (provider:model), codex, claude or agy "
                                        "(the installed coding agents); empty = the pool model with the best record for the kind"),
                             "effort": S("How long it may think. Only when the user asks for it; empty = the level set for the model", enum=["off", "low", "medium", "high", "xhigh", "max"]),
                             "role": S("Optional specialist agent for this part (an @agent name from the Agents list)"),
                             "skill": S("You assign it: the skill from the Skills list whose purpose is this part's goal (a second one after a comma when the part has two goals; of a pack "
                                        "PACK/PART, or the pack's name). Its tested steps go to the member with the task. \"none\" only when no listed skill fits"),
                             "mcp": S("The connected MCP servers this part works with, by name, comma-separated (their tools go to the member with the task); empty = it needs none")},
                             "required": ["title", "task", "files", "skill"]}}},
      main="members", required=("shared", "members"))
async def team(ctx, args, body):
    from ..agents.team import parse_members, run_team
    members = parse_members(body.strip() or args.get("members"))
    if not members:  # the list under another key of the call itself ({"agents": [...]}, {"roles": {...}})
        members = parse_members({k: v for k, v in args.items() if k != "members"})
    if not members and args.get("task"):  # one part sent flat ({"title", "task"}) instead of a members list
        members = [{k: args[k] for k in ("title", "task", "files", "need", "kind", "after", "agent", "effort", "role", "stage", "covers", "skill", "mcp") if args.get(k)}]
    names = shared_names(args.get("shared"), body)
    res = await run_team(ctx, members, names)
    if not res.ok and not members:
        # what was received goes into the error (and so into the trace): 120B's refused shape was lost (I5)
        from . import softjson
        sent = body.strip() or args.get("members")
        try:
            if isinstance(sent, str) and sent.strip()[:1] in "[{":
                softjson.read(sent)
            why = ""
        except ValueError as e:
            why = f" The list is {e} Correct only that place and send the whole call again."
        got = json.dumps({**args, **({"body": body.strip()[:300]} if body.strip() else {})}, ensure_ascii=False,
                         default=str)[:400]
        res = ToolResult(False, res.output + (why or f" Received: {got}"))
    return res


@tool("ask_model", '<tool name="ask_model" model="pool model id (optional)" need="code|reasoning|fast|vision|long_context|'
      'writing">self-contained sub-task with all the context it needs</tool>',
      "Hand a self-contained sub-task (a review, a draft, an analysis, a second opinion, a long text) to another model "
      "of the multi-model pool. model: a pool model by its id or words of it (e.g. 'nemotron 120b') when the user "
      "names one; empty = the most available model for the capability (quota, rate limit, context). It answers with "
      "text only (no tools), so include everything it needs in the task.",
      {"task": S("The complete sub-task, with the code/text it needs"),
       "model": S("A multi-model pool model to ask: its id or words of it. Empty = chosen by need"),
       "kind": S("The kind of work, for the model's per-kind record (list_models)",
                 enum=["code", "tests", "review", "research", "analysis", "writing", "translation", "other"]),
       "effort": S("How long it may think. Only when the user asks for it; empty = the level set for the model", enum=["off", "low", "medium", "high", "xhigh", "max"]),
       "need": S("Capability that matters most", enum=["code", "reasoning", "fast", "vision", "long_context", "writing"])},
      main="task", required=("task",))
async def ask_model(ctx, args, body):
    return await ask_one(ctx, body.strip() or args.get("task", ""), str(args.get("model") or ""), args.get("need") or None,
                         kind=str(args.get("kind") or ""), effort=str(args.get("effort") or ""))


_NEED_KIND = {"code": "code", "reasoning": "analysis", "writing": "writing", "long_context": "analysis", "vision": "analysis"}


def _stats(mid: str, status: str, t0: float, meter: dict, error: str = "", kind: str = "") -> None:
    """A delegated answer counts in the model's track record (Settings > Models) like a task of its own (2026-12-18:
    ask_model / ask_models over MCP left the performance panel unchanged): time to the first token, the whole time,
    output tokens per second of writing."""
    import time as _time
    from ..llm import modelstats
    total = (_time.monotonic() - t0) * 1000
    first = meter.get("first_ms")
    writing = (total - (first or 0)) / 1000
    out = int(meter.get("output") or 0)
    modelstats.record(mid, status, first, total, error, out / writing if out and writing > 0.5 else None, kind or "other",
                      tokens=int(meter.get("input") or 0) + out, task_ms=total, source="asked")


async def ask_one(ctx, task: str, model: str = "", need: str | None = None, avoid: set[str] | None = None,
                  system: str = "", kind: str = "", effort: str = "") -> ToolResult:
    """One pool model's text answer (ask_model, and the MCP server's ask_models / reviews): the named model, or the
    most available one for the need (not one in avoid when another is free). Its head says which model answered,
    its tokens and its time; data: model, input, output, secs."""
    import time as _time
    from ..llm import router
    from ..llm.providers import ProviderError
    if not task:
        return ToolResult(False, "Empty task.")
    kind = kind or _NEED_KIND.get(need or "", "other")
    if ctx.grant is not None:
        # asked by an MCP program: the model works with that connection's tools instead of only answering (user,
        # 2026-12-20: "why can the pool models use no tools at all?")
        from ..agents.team import named as find_named, run_alone
        mid, why = await find_named(model, ctx) if model.strip() else ("", "")
        if why:
            return ToolResult(False, f"{why}. Name another model or leave model empty to let the app choose.", {"model": ""})
        return (await run_alone(ctx, [{"task": task, "model": mid, "only": bool(mid), "need": need, "kind": kind,
                                       "avoid": avoid, "system": system, "effort": effort}]))[0]
    tried: set[str] = {ctx.model} | set(avoid or ())
    named = ""
    if model.strip():  # the model the user / the caller named: that one, or why not
        named, why = router.find_pool(model)
        if not named:
            return ToolResult(False, f"Model not found: {why}.", {"model": ""})
        ok, why = router.availability(named)
        if not ok:
            return ToolResult(False, f"{named} cannot be used right now ({why}). Name another pool model or leave "
                              "model empty to let the app choose.", {"model": ""})
    for _ in range(1 if named else 3):  # the first choice may turn out busy or out of quota: try the next one
        mid, why = (named, "") if named else await router.pick(need, len(task) // 3 + 2000, exclude=tried, kind=kind)
        if not mid and avoid and not named:  # fewer free models than parts: one of the avoided ones after all
            mid, why = await router.pick(need, len(task) // 3 + 2000, exclude=tried - set(avoid))
        if not mid:
            return ToolResult(False, f"No other model is available right now ({why}). Do this part yourself.",
                              {"model": ""})
        tried.add(mid)
        meter: dict = {}
        t0 = _time.monotonic()
        try:
            from ..agents.team import memory_part
            text = await router.complete(mid, [
                {"role": "system", "content": (system or "You are a helper model called by another AI agent. Do exactly "
                 "the task, completely and concisely. Think and answer in " + _lang_name(ctx.lang) + ". No tool calls; "
                 "answer with the result only.") + await asyncio.to_thread(memory_part, ctx, True)},
                {"role": "user", "content": task}], {"effort": effort} if effort else {}, ctx.cancel, meter)
        except ProviderError as e:
            ctx.step("note", {"model": mid, "error": str(e)[:300]})
            _stats(mid, "error", t0, meter, str(e), kind)
            if named:
                return ToolResult(False, f"{mid} failed: {str(e)[:300]}", {"model": mid})
            continue
        if text.strip():
            _stats(mid, "ok", t0, meter, kind=kind)
            secs = round(_time.monotonic() - t0, 1)
            head = [mid] + ([f"{meter.get('input', 0):,} in / {meter.get('output', 0):,} out tokens"] if meter else []) \
                + [f"{secs} s"]
            # 6,000 characters cut the middle out of a delegated report (2026-12-20)
            return ToolResult(True, clip(f"[{' · '.join(head)}]\n{text.strip()}", 20_000),
                              {"model": mid, "need": need, "input": int(meter.get("input") or 0),
                               "output": int(meter.get("output") or 0), "secs": secs})
    return ToolResult(False, "The other models failed or returned nothing. Do this part yourself.", {"model": ""})


@tool("list_models", '<tool name="list_models"></tool>',
      "The models and agents work can be handed to, with live numbers: the multi-model pool (id, capability tags, "
      "usable now or why not, context size, requests and tokens used in the last 5 hours and 7 days against the "
      "user's limits), the coding agents installed with the user's own plans (Codex, Claude Code, Antigravity) and "
      "the local and cloud main models, each with its performance as the app measured it (tasks, success, time to "
      "first token, turn time, tokens/s, last error). Call it before ask_model / team / external_agent when the user "
      "names a model, asks which one is fastest or has quota left, or wants to choose.",
      {}, main="", required=())
async def list_models(ctx, args, body):
    from ..mcp_server import list_models as _listing
    return ToolResult(True, await _listing())


from ..cli_agents import REGISTRY as _CLI_REGISTRY  # noqa: E402 - the programs and their other names

# What a coding agent has no tool of its own for. With the pictures alone an Antigravity member heard "Unknown tool: mcp" of the server the user
# had connected, asked three teammates for the prices and made its PDF with a script (2026-12-26).
MEMBER_APP = {"stock_photo", "generate_image", "text_to_speech", "web_screenshot", "render_diagram", "make_doc", "read_document", "inspect_media", "use_skill", "mcp"}
_SUB_TASKS: set = set()  # the accounting of sub-agent runs still going (a reference until each ends)


def _sub_usage(agent: str, acc: dict) -> dict:
    """A sub-agent run's tokens in the app's shape (its JSON usage; a sub-agent run is a session of its own)."""
    return _CLI_REGISTRY[agent].turn_usage(acc["usage"], None)[0] if acc.get("usage") else {}


def _sub_head(agent: str, model: str, info, acc: dict, secs: float) -> str:
    """[Codex CLI · model · exit 0 · 14,569 in (11,136 cached) / 5 out · 4.2 s]: what the run cost, for the model."""
    from .. import external_agents as ext
    bits = [ext.NAMES[agent], acc.get("model") or model, f"exit {info.exit_code}"]
    if u := _sub_usage(agent, acc):
        bits.append(f"{u['input']:,} in ({u['cached']:,} cached) / {u['output']:,} out")
    if acc.get("cost") is not None:
        bits.append(f"${float(acc['cost']):.4f}")
    bits.append(f"{secs:.1f} s")
    return "[" + " · ".join(bits) + "]"


async def _sub_account(ctx, agent: str, model: str, info, acc: dict, t0: float) -> None:
    """When a sub-agent run ends (waited for or in the background): its tokens count into the plan's quota windows
    and into the task's resources (the timing row of the task that started it), its plan quota is read again."""
    import time as _time
    from .. import external_agents as ext
    from ..agents.runstate import RUNS
    from ..llm import usage
    await info.done.wait()
    u = _sub_usage(agent, acc)
    cfg_model = str((ext._cfg().get(agent) or {}).get("model") or "")
    if u:
        usage.record(f"{_CLI_REGISTRY[agent].pid}:{model if model != 'default' else cfg_model}",
                     int(u.get("input") or 0), int(u.get("output") or 0))
    if run := RUNS.get(ctx.run_id):
        run.perf.setdefault("agents", []).append({
            "agent": agent, "model": acc.get("model") or model, "process_id": info.id,
            "ok": info.exit_code == 0 and not acc.get("error"), "secs": round(_time.monotonic() - t0, 1),
            **{k: int(u.get(k) or 0) for k in ("input", "cached", "output", "reasoning")},
            **({"cost": float(acc["cost"])} if acc.get("cost") is not None else {})})
    try:
        await ext.sync_quota()  # Codex logs / agy usage (at most once a minute; Claude Code only on Sync)
    except Exception:  # noqa: BLE001
        pass


@tool("external_agent", '<tool name="external_agent" agent="codex|claude|agy" mode="read|write" wait="true">complete task '
      'with file paths</tool>',
      "Hand a task to a coding agent installed on this computer with the user's own subscription: Codex CLI (codex), "
      "Claude Code (claude) or Antigravity CLI (agy). It works on its own in the task folder with its own tools: read = it reads and answers "
      "(review, second opinion, find a bug, explain), write = it may also edit files in the folder. wait=false: it runs "
      "in the background (process id returned at once), you go on with your own work, and its answer reaches you when "
      "it ends (or wait for it with process id=ID wait=600). Several can run at the same time on different parts. "
      "Check what it reports before you rely on it.",
      {"task": S("The complete task: goal, exact file paths, what to answer or change"),
       "agent": S("Which agent", enum=list(_CLI_REGISTRY)),
       "mode": S("read (default) or write (may edit files in the folder)", enum=["read", "write"]),
       "model": S("Optional model of that agent (default: the one set in Settings)"),
       "effort": S("How long it may think. Only when the user asks for it; empty = the level set for the model", enum=["off", "low", "medium", "high", "xhigh", "max"]),
       "cwd": S("Folder it works in, relative to the task folder (default: the task folder)"),
       "wait": {"type": "boolean", "description": "true (default): wait for its answer; false: run in the background"}},
      main="task", required=("task",))
async def external_agent(ctx, args, body):
    import time as _time
    from .. import external_agents as ext
    from ..process_manager import manager
    task = (body.strip() or str(args.get("task") or "")).strip()
    if not task:
        return ToolResult(False, "Empty task.")
    on = ext.enabled()
    if not on:
        return ToolResult(False, "No external agent is enabled (Settings > Multi-model > External agents). Do it yourself.")
    agent = str(args.get("agent") or "").strip().lower()
    agent = next((a for a, ad in _CLI_REGISTRY.items() if agent in ad.aliases), agent)
    if agent not in on:
        if agent:
            return ToolResult(False, f"{agent!r} is not enabled here. Enabled: {', '.join(on)}.")
        agent = on[0]
    write = str(args.get("mode") or "read").lower() == "write"
    cwd = _path(ctx, args.get("cwd") or ".")
    if not cwd.is_dir():
        return ToolResult(False, f"No such folder: {_rel(ctx, cwd)}")
    if write and not args.get("_team"):
        # two agents editing the same folder at once overwrite each other's files: one writer per folder (a folder
        # inside another counts as the same); readers are not limited. Team members (the team tool) share the task
        # folder on purpose, each on its own part: the lock made the second CLI member fail or wait (2026-12-17)
        for other in list(manager.procs.values()):
            w = other.__dict__.get("agent_write")
            if w and other.state in ("queued", "running") and (
                    Path(w) == cwd or Path(w) in cwd.parents or cwd in Path(w).parents):
                return ToolResult(False, f"{other.label[:80]} is still editing files in {_rel(ctx, Path(w))} "
                                         f"(process_id={other.id}). Wait for it with process id={other.id} wait=600, "
                                         "give this agent another folder, or use mode=read.")
    if write:
        decision = policy.Decision("allow" if ctx.mode == "full" else "ask", "external_agent",
                                   [f"{ext.NAMES[agent]} (write) in {_rel(ctx, cwd)}: {task[:160]}"])
        if msg := await gate(ctx, {"tool": "external_agent", "agent": agent, "path": str(cwd), "task": task[:400]}, decision):
            return ToolResult(False, msg)
    lang_line = f"\n\nAnswer in {_lang_name(ctx.lang)}. Be concise: what you found or changed, with file paths."
    from ..agents.team import memory_part
    if known := await asyncio.to_thread(memory_part, ctx):  # the conversation's memory, for this program too
        lang_line += known + ("\n(You have no remember tool here. When you learned something lasting that the files do not "
                              "show, end your answer with a line \"MEMORY: title - the fact\".)" if ctx.grant is None else "")
    out_dir = (ctx.session_dir or ctx.root / ".aiiq") / "agents"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = str(out_dir / f"{agent}_{int(_time.time() * 1000)}_{uuid.uuid4().hex[:6]}.txt")
    # JSON output (2026-12-15): the answer plus the run's token usage; the Processes panel shows the readable part
    bridge, env = None, ext.child_env(agent)
    from .. import places
    place = places.for_ctx(ctx)
    hands = write and not _CLI_REGISTRY[agent].sub_shell  # no command tool of its own: the app's
    own_tools = args.get("_lend") if isinstance(args.get("_lend"), tuple) else None  # a team member's (not the model's)
    if ctx.grant is not None or place or hands or own_tools:
        # an MCP program's call: the agent also gets that connection's tools (browser, documents...); a chat whose commands
        # run at another place: the app's run tools, its own shell would run them on this computer
        names = ctx.grant if ctx.grant is not None else frozenset(
            {"run", "start", "process", "stop"} if write and (place or hands) else ())
        # a member of a team makes and finds media with the app like the others: a page came back without one photo, "the
        # picture tools were not open to me" (2026-12-25)
        from .. import mcp_client
        servers = mcp_client.ready_servers()
        # every tool a member of the app has, not ten of them: Claude Code in a team had no browser, browser_check or look_over (the user,
        # 2026-12-27: "tüm sistem araçlarını cli, bulut, yerel, takım üyeleri hepsi kullanabilir", finding 1404)
        from ..agents.team import member_tools
        media = (member_tools(None) | MEMBER_APP) - (set() if servers else {"mcp"}) if ctx.grant is None and write and args.get("_team") else set()
        names |= media
        # its own tools stay on beside them (user decision 2026-12-20); a connection that may only read: in their read mode
        reads = "write_file" not in ctx.grant if ctx.grant is not None else not write
        write = write and not reads
        from .. import agent_bridge
        from ..agents.team import _run_tool

        async def lend(name: str, arguments: dict) -> tuple[bool, str]:
            shown(name, arguments)
            got = await _run_tool(ctx, name, arguments)
            return got.ok, clip(got.output, 60_000)

        def shown(name: str, arguments: dict) -> None:
            """Antigravity tells nothing of the MCP tool it calls (its line had no name): the bridge knows it."""
            if agent == "agy" and callable(args.get("_progress")) and name != "team_news":
                from ..agents.member_log import _what
                args["_progress"](f"tool: aiiq/{name} {_what(name, arguments)}".rstrip(), {})
        if own_tools and agent == "agy":
            theirs = own_tools[1]

            async def told(name: str, arguments: dict) -> tuple[bool, str]:
                shown(name, arguments)
                return await theirs(name, arguments)
            own_tools = (own_tools[0], told)

        async def refuse(_tool: str, _data: dict) -> tuple[bool, str]:
            return False, "Not allowed at this connection's access level; use the aiiq tools."
        bridge = await agent_bridge.Bridge(lend, refuse, sorted(names - {"external_agent"}), own_tools).start()
        await _CLI_REGISTRY[agent].prepare(ext.find(agent), bridge, env)
        if place:
            task += ("\n\nYour own command tool would run on the user's computer, the wrong place: run every command with the 'aiiq' MCP "
                     "server's run and start tools." if write else "\n\nRun no commands: this chat's commands run at another place.")
        elif hands and ctx.grant is None:
            task += ("\n\nYou have no command tool of your own: run commands (tests, checks) with the 'aiiq' MCP server's run "
                     "tool and servers with its start tool.")
        if media:
            task += ("\n\nThe 'aiiq' MCP server also has the app's tools: make_doc (finished, designed Word, PDF, PowerPoint and Excel files), read_document, use_skill, "
                     "stock_photo (real, free photos into the folder), generate_image, render_diagram, text_to_speech (many voices), web_screenshot (a page as a picture) and inspect_media."
                     + (f" Its `mcp` tool calls the servers the user connected ({', '.join(servers[:12])}): server, tool, arguments." if servers else "")
                     + " Use them when your part needs one; do not write that a picture is missing.")
        if ctx.grant is not None:
            task += ("\n\nBesides your own tools, the 'aiiq' MCP server gives you the tools of AI IQ 300 ("
                 + ("reading and searching files, web research" if reads else "web research, a browser, documents, images, files")
                 + "): use them where your own tools are missing or not allowed. Research the web with web_search, research and "
                 "fetch_url (they work in the background), not with a browser window."
                 + (" This run may only read: change no file and give the result as your answer." if reads else ""))
    argv = ext.build(agent, task + lang_line, str(cwd), write, str(args.get("model") or ""), str(args.get("effort") or ""), out_file,
                     structured=True, bridge=bridge)
    if place:
        argv = _CLI_REGISTRY[agent].no_shell(argv)
    label = f"{ext.NAMES[agent]} ({'write' if write else 'read'}): {task[:120]}"
    acc: dict = {}
    adapter = _CLI_REGISTRY[agent]
    t0 = _time.monotonic()
    progress = args.get("_progress") if callable(args.get("_progress")) else None  # the team tool's card (not the model's)
    if progress is None and ctx.grant is not None and ctx.live and ctx.step_id:  # asked over MCP: the live card shows its steps
        card = {"title": "", "model": ext.NAMES[agent], "state": "running", "steps": 0, "last": ""}
        ctx.live("team", "", "running", {"members": [card]}, ctx.step_id)
        from ..agents.team import _reporter
        tell = _reporter(ctx, card)
        ctx.web_fn = _reporter(ctx, card, trail=False)

        def progress(line: str, acc: dict) -> None:
            if (thought := acc.pop("mind", "")) and tell:
                tell("", {}, mind=thought)
            for one in line.strip().splitlines():
                if one.startswith(("$ ", "~ ", "search: ", "tool: ")):
                    card["steps"] += 1
                    card["last"] = one.removeprefix("tool: ").replace(str(ctx.root), "").replace(" \\", " ")[:120]
                    if tell:
                        tell("", {}, line=card["last"])

    def line_fn(line):
        shown = adapter.sub_line(line, acc)
        if progress and (shown or acc.get("mind")):
            try:
                progress(shown, acc)
            except Exception:  # noqa: BLE001 - a card update never stops the agent
                pass
        return shown
    info = await manager.start(argv, str(cwd), env, owner=ctx.owner or "user", background=True,
                               label=label, line_fn=line_fn)
    info.__dict__["coding_agent"] = agent
    model = str(args.get("model") or (ext._cfg().get(agent) or {}).get("model") or "default")
    info.__dict__["result_fn"] = lambda: (_sub_head(agent, model, info, acc, _time.monotonic() - t0) + "\n"
                                          + clip(ext.result_text(agent, info, out_file, acc), 20000))
    info.lifetime = "session"
    if bridge:
        async def close_bridge():
            await info.done.wait()
            await bridge.stop()
        closing = asyncio.create_task(close_bridge())
        _SUB_TASKS.add(closing)
        closing.add_done_callback(_SUB_TASKS.discard)
    if write:
        info.__dict__["agent_write"] = str(cwd)
    task_ = asyncio.create_task(_sub_account(ctx, agent, model, info, acc, t0))
    _SUB_TASKS.add(task_)
    task_.add_done_callback(_SUB_TASKS.discard)
    if str(args.get("wait", "true")).lower() in ("false", "0", "no"):
        info.job, info.notify = True, True
        if fn := getattr(ctx, "job_fn", None):
            fn(info)
        manager._emit(info, "state", state=info.state, background=True, job=True)
        return ToolResult(True, f"{ext.NAMES[agent]} started in the background (process_id={info.id}, model {model}). "
                                "Go on with your own work; its answer reaches you when it ends. Wait for it with "
                                f"process id={info.id} wait=600 before a step that needs it; stop it with stop "
                                f"id={info.id}.", {"process_id": info.id, "agent": agent, "model": model})
    limit = float((ext._cfg().get("timeout_minutes") or 20)) * 60
    end = _time.monotonic() + limit
    while info.state in ("queued", "running") and not ctx.cancel.is_set() and _time.monotonic() < end:
        if args.get("_team"):  # a member at work has no time limit, as the others have none; only silence ends it (2026-12-26). What it thinks
            end = max(end, info.last_output + limit)  # and writes is no line of the list, but it is work (1436)
        try:
            await asyncio.wait_for(asyncio.shield(info.done.wait()), 1.0)
        except asyncio.TimeoutError:
            pass
    if info.state in ("queued", "running"):
        if ctx.cancel.is_set() or _time.monotonic() >= end:
            await manager.stop(info.id)
            return ToolResult(False, f"{ext.NAMES[agent]} stopped after {int(limit // 60)} min without an answer."
                                     if not ctx.cancel.is_set() else "Stopped.", {"process_id": info.id})
    info.__dict__["reported"] = True
    text = ext.result_text(agent, info, out_file, acc)
    ok = info.exit_code == 0 and bool(text) and not acc.get("error")
    head = _sub_head(agent, model, info, acc, _time.monotonic() - t0)
    if ctx.grant is None:  # what the program found worth keeping: filed with the team's notes at the end of the task
        for line in re.findall(r"(?m)^\W{0,4}MEMORY:\s*(.{8,600})$", text)[:3]:
            title, _, fact = line.partition(" - ")
            if not _memory.has_secret(line):
                ctx.team_notes.append({"action": "add", "name": title.strip(" *`")[:80], "note": (fact or line).strip(" *`"),
                                       "type": "project", "by": ext.NAMES[agent]})
    data = {"process_id": info.id, "agent": agent, "model": acc.get("model") or model,
            **({"usage": u} if (u := _sub_usage(agent, acc)) else {})}
    if not ok:
        said = "\n".join(x.removeprefix("[stderr]").strip() for x in info.tail if x.startswith("[stderr]"))[-800:]
        why = acc.get("error") or said or (f"It was stopped (by the {info.__dict__.get('stopped_by') or 'app'}) before it had finished."
                                           if info.cancel_requested else "It ended without an answer and gave no reason.")
        return ToolResult(False, clip(f"{head} failed: {why}\n{text[-3000:]}"), data)
    return ToolResult(True, clip(f"{head}\n{text}", 20_000 if ctx.grant is None else 400_000), data)


@tool("remember", '<tool name="remember" name="short title" type="user|feedback|project|reference" description="one line">the note</tool>',
      "Keep something for later conversations here: who the user is and what they prefer (user), a correction "
      "or way of working they confirmed, with why (feedback), a decision, goal, deadline or fact the files do "
      "not show (project), where something is (reference). One note per subject: the same name updates it, "
      "delete=true removes it. Not for what the files show, steps you did or secrets.",
      {"note": S("The note itself, whole: the fact, and for feedback why and when it applies (with delete=true: empty)"),
       "name": S("Short title of the note (same title updates it)"),
       "description": S("One line that tells what the note holds: later only this line may be visible"),
       "type": S("Kind of note", enum=["user", "feedback", "project", "reference"]),
       "delete": S("true: remove the note with this name", enum=["true", "false"])},
      main="note", required=("name", "note"))  # only the name was asked for: a member sent the name alone, three times (2026-12-26)
async def remember(ctx, args, body):
    from .. import environment, memory
    text = (body.strip() or str(args.get("note") or args.get("rule") or "")).strip()
    name = str(args.get("name") or args.get("title") or "").strip()
    yes = lambda k: str(args.get(k) or "").lower() in ("true", "1", "yes")  # noqa: E731
    if not environment.auto_memory():
        return ToolResult(False, "Auto memory is off (Environment panel > Memory), so nothing was saved. Follow it in "
                                 "this chat and tell the user they can turn memory on or add the note there.")
    pid, sid = memory.space_of(ctx)
    scope = memory.own_scope(pid, sid)
    if not body.strip() and not args.get("note") and text and " " not in text:
        text = ""  # "rule" (the old name of note) with another note's name in it: such a note was "noted" five times (finding 504)
    if yes("delete"):
        if ctx.proposals is not None and (mine := [x for x in ctx.proposals if x.get("action") == "add" and str(x.get("name")).casefold() == name.casefold()]):
            for x in mine:
                ctx.proposals.remove(x)
            return ToolResult(True, f"Removed: {name}.")
        old = memory.find(name, memory.scopes_for(pid, sid))
        if not old or old["history"]:
            return ToolResult(False, f"No note named {name!r} in this memory.")
        if ctx.proposals is not None:
            ctx.proposals.append({"action": "delete", "name": old["name"], "file": old["file"], "by": ctx.agent or ctx.model})
            return ToolResult(True, f"Noted: {old['name']} is to be removed. The app updates the memory when the task ends.")
        memory.delete(old["id"])
        return ToolResult(True, f"Removed from memory: {old['name']}.", {"scope": scope, "rule": old["name"], "deleted": True})
    if not text:  # the fact stood in the description (120B, 2026-12-21)
        text, args = str(args.get("description") or "").strip(), {**args, "description": ""}
    if not text:
        return ToolResult(False, "Nothing was kept: 'note' is empty. Put the fact itself, in a sentence, into 'note' (and a short title into 'name').")
    if memory.has_secret(text):
        return ToolResult(False, "Not saved: the note holds a key or password. Memory never keeps secrets.")
    kind = str(args.get("type") or "").lower()
    if kind not in memory.TYPES:
        kind = "project"
    desc = str(args.get("description") or "")
    old = memory.find(name, [scope])
    if old and not old["history"]:
        name = old["name"]  # named by its file, its description or its whole line: the same note
    if ctx.proposals is not None:  # a team member: one writer at the end of the task, no five notes of one fact
        ctx.proposals.append({"action": "add", "name": name or memory.one_line(text, 80), "type": kind, "description": desc,
                              "note": text[:memory.MAX_BODY], "by": ctx.agent or ctx.model})
        return ToolResult(True, f"Noted: {memory.one_line(text, 100)} (one time is enough; the app puts the team's notes together when the task ends).")
    if not scope:
        return ToolResult(False, "No chat or project here, so there is no memory to save to.")
    try:
        note = await asyncio.to_thread(memory.save, name, text, desc, kind, scope, by=ctx.model or "model",
                                       chat=sid if scope.startswith("project:") else "")
    except (ValueError, OSError) as e:
        return ToolResult(False, f"Not saved: {e}")
    place = "this project" if scope.startswith("project:") else "programs connected over MCP" if scope == "mcp" else "this chat"
    return ToolResult(True, f"{'Updated in' if old else 'Saved to'} memory: {note.get('name')} ({note.get('type')}, for {place}).",
                      {"scope": scope, "rule": note.get("name"), "note": note.get("id"), "updated": bool(old)})


@tool("recall", '<tool name="recall" note="file-name" query="optional words" part="files|commands|failures|tasks|env|tools|open|all"></tool>',
      "Read the memory. note=\"file-name\": one saved note in full (the prompt lists long memories by file name). "
      "query=\"words\": the notes and the lines of this chat's record that hold them. part: this chat's record, what "
      "earlier tasks really did (environment facts, every file made with its size, commands run, failures, one line "
      "per task, items left open, servers still running). Use it instead of guessing or re-checking when the user "
      "refers to earlier work, or before redoing something.",
      {"note": S("File name or title of one saved note"),
       "query": S("Only notes and lines about this (a word, a file name, a tool)"),
       "part": S("Which part of the chat's record", enum=["all", "env", "files", "commands", "failures", "tasks", "tools", "open"])},
      main="query")
async def recall(ctx, args, body):
    from .. import memory
    from ..agents import ledger
    pid, sid = memory.space_of(ctx)
    scopes = memory.scopes_for(pid, sid)
    query = str(args.get("query") or body or "").strip()
    if want := str(args.get("note") or "").strip():
        note = memory.find(want, scopes)
        if note:
            return ToolResult(True, clip(memory.as_text(note), 14_000))
        query = query or want.replace("-", " ")
    notes = memory.search(query, scopes) if query else []
    parts = []
    if notes:
        parts.append("# Saved notes\n" + "\n\n".join(memory.passages(n, query) for n in notes[:3])
                     + ("\n\nAlso about it (recall note=...):\n" + "\n".join(
                         f"- {n['file']}: {(n['description'] or memory.one_line(n['body']))[:140]}" for n in notes[3:10]) if notes[3:] else ""))
    if sid and sid != "mcp-server" and not (want and notes):  # an outside program has no chat record here
        try:
            if text := ledger.full(sid, str(args.get("part") or "all").lower(), query):
                parts.append(text)
        except ValueError:
            pass
    if not notes and (sid == "mcp-server" or not parts):
        known = memory.notes_for(pid, sid)
        if query or not known:
            parts.append(f"No saved note matches ({len(known)} notes: {', '.join(n['file'] for n in known[:60]) or 'none'}).")
        else:  # asked for nothing in particular: what there is
            parts.append(f"# Saved notes ({len(known)}; recall note=... reads one)\n" + "\n".join(
                f"- {n['file']}: {(n['description'] or memory.one_line(n['body']))[:140]}" for n in known[:60]))
    return ToolResult(True, clip("\n\n".join(parts), 14_000 if notes else 6000))


SKILL_CORE_MAX = 3200  # plan 25 (2026-12-09): a long skill sends its first sections; the rest on request (part=)


def skill_sections(prompt: str) -> list[tuple[str, str]]:
    """A skill's text as (heading, text) parts split at its '## ' headings; the intro has the heading ''."""
    parts, head, buf = [], "", []
    for line in prompt.splitlines(keepends=True):
        if line.startswith("## "):
            parts.append((head, "".join(buf)))
            head, buf = line[3:].strip(), [line]
        else:
            buf.append(line)
    parts.append((head, "".join(buf)))
    return [(h, t) for h, t in parts if t.strip()]


def skill_text(name: str, prompt: str, part: str = "", room: int = SKILL_CORE_MAX) -> str:
    """What use_skill returns: a named part (its sections), the whole of a short skill, or the first sections of a long
    one (up to SKILL_CORE_MAX characters) and the headings of the rest. 15K characters of localhost-project in one
    tool result filled a third of a 16K window before any work."""
    secs = skill_sections(prompt)
    if part:
        words = [w for w in re.findall(r"\w+", part.casefold()) if len(w) > 1 or w.isdigit()]

        def score(h: str) -> int:  # the headings that hold the most of the asked words ("Step 6" is not every step)
            toks = re.findall(r"\w+", h.casefold())
            return sum(any(t == w or (len(w) > 2 and t.startswith(w)) for t in toks) for w in words)
        best = max((score(h) for h, _ in secs if h), default=0)
        hit = [t for h, t in secs if h and best and score(h) == best]
        return "".join(hit) if hit else (f"No part of {name} matches '{part}'. Parts: "
                                          + "; ".join(h for h, _ in secs if h))
    if len(prompt) <= room:
        return prompt
    out, rest = "", []
    for h, t in secs:
        if re.search(r"(?i)\balways\b|ask first|\brules?\b|\bnever\b|kural|onay", h):
            out += t  # the skill's rules and "ask first" lists always come with it
        elif not rest and (not out or len(out) + len(t) <= room or (len(out) < room / 3 and len(t) <= 2 * room)):
            out += t
        else:
            rest.append(h)
    if rest:
        out = out.rstrip() + ("\n\nMore of this skill, loaded when the work reaches it (use_skill name=" + name
                              + " part=\"<heading words>\"): " + "; ".join(rest))
    return out


def skill_named(name) -> str:
    """The skill a model means ("/web-design", "web design", "webdesign skill"), or ""."""
    from ..agents import catalog
    words = str(name or "").strip().lstrip("/").lower()
    skills = catalog._Named([v for v in catalog.skills().values() if not v.get("pack")])
    first = words.split()[0] if words else ""
    return next((skills.old.get(s, s) for s in ("-".join(words.split()), first) if s in skills), "") or \
        next((s for s in skills if len(first) > 2 and (s.startswith(first) or first.startswith(s))), "")


def skill_key(name) -> str:
    """The skill a model means as it is called: "web-design", a pack ("seo") or a part of one ("seo/technical"); "" = none."""
    from .. import skillpacks as sp
    from ..agents import catalog
    text = str(name or "").strip().strip("/").lower()
    if text and (text not in catalog.skills() or catalog.skills()[text].get("pack")):
        pid, part = sp.split(text)
        if pid and not sp.served(pid):
            return f"{pid}/{part}" if part in sp.parts(pid) else pid
    return skill_named(text)


def skill_keys(names, most: int = 2) -> list[str]:
    """Several skills named in one field, each once."""
    rows = names if isinstance(names, (list, tuple)) else re.split(r"[,;\n+]+", str(names or ""))
    return list(dict.fromkeys(k for x in rows if (k := skill_key(x))))[:most]


def skill_given(name) -> str:
    """The text of the skill a call names in its own field (a team part, the plan): it comes along at once. 95 requests of a
    real team held the list of 31 skills and use_skill was never called (finding 673, 2026-12-25): a turn of its own is what
    the models save. Chosen in the call they make anyway, it costs none."""
    from ..agents import catalog
    if "/" in str(name or "").strip().strip("/") or not skill_named(name):
        got = pack_text(str(name or ""), room=8000)
        if got and got[0]:
            return clip(got[1], 9000) + (f"\n(The rest of it: use_skill {got[2]} with part=HEADING.)" if len(got[1]) > 9000 else "")
    if not (key := skill_named(name)):
        return ""
    s = catalog.skills()[key]
    return f"# Skill: {s['title']}\n{skill_text(key, s['prompt'], room=8000)}"


def pack_text(name: str, part: str = "", file: str = "", room: int = SKILL_CORE_MAX) -> tuple[bool, str, str] | None:
    """(ok, text, "pack/part") of a skill pack (skillpacks.py) a name points to; None when it points to none."""
    from .. import skillpacks as sp
    pid, key = sp.split(name)
    if not pid:
        return None
    if file:
        text = sp.read_file(pid, key, file)
        return (True, f"# {pid}: {file}\n{clip(text, 16_000)}", f"{pid}/{key}") if text is not None else (False, f"No file '{file}' in {pid}/{key}", pid)
    if not key:
        return True, sp.index_text(pid), pid
    if key not in sp.parts(pid):
        if group := sp.group_named(pid, key):
            return True, sp.index_text(pid, group), pid
        return False, f"No part '{key}' in the pack {pid}.\n{sp.index_text(pid)}", pid
    title, text = sp.read(pid, key)
    return True, f"# Skill: {title}{f' - {part}' if part else ''}\n" + skill_text(f"{pid}/{key}", text, part, max(room, 5000)), f"{pid}/{key}"


@tool("use_skill", '<tool name="use_skill">skill-name</tool>',
      "Load the instructions of a skill listed under 'Available skills' when the request matches it; then follow them. "
      "A long skill comes with its first sections and the headings of the rest: load one with part=. A name with a slash in that "
      "list (seo/) is a pack of skills: its name alone lists its parts, seo/PART loads one, file= reads a file of it.",
      {"name": S("Skill name, or PACK, or PACK/PART"), "part": S("Optional: words of a section heading of a long skill to load that section"),
       "file": S("Optional, packs only: a file the part names (references/x.md)")},
      main="name", required=("name",))
async def use_skill(ctx, args, body):
    from ..agents import catalog
    # the name under another key (skill="docs", id=, value=) or as a bare word in the body: an empty name failed with
    # "Unknown skill ''" and the model went on without the skill's instructions
    name = str(body.strip() or args.get("name") or args.get("skill") or args.get("id") or args.get("value")
               or next((v for k, v in args.items() if isinstance(v, str) and k != "_raw" and v.strip()), "")).strip()
    skills = catalog.skills()
    part = str(args.get("part") or "").strip()
    exact = (hit := skills.get(name.strip().lstrip("/").lower())) is not None and not hit.get("pack")
    if not exact and (got := pack_text(name, part, str(args.get("file") or "").strip())):
        ok, text, key = got
        return ToolResult(ok, text, {"skill": key} if ok else None)
    name = skill_named(name) or name
    if name not in skills:
        return ToolResult(False, f"Unknown skill '{name}'. Available: {', '.join(catalog.skill_list(short=True)) or 'none'}")
    return ToolResult(True, f"# Skill: {skills[name]['title']}" + (f" - {part}" if part else "") + "\n"
                      + skill_text(name, skills[name]["prompt"], part), {"skill": name})


@tool("save_catalog", '<tool name="save_catalog" kind="skills|agents" name="my-skill">---\nname: ...\n---\ninstructions</tool>',
      "Save a new or improved skill (kind=skills, used with /name) or agent role (kind=agents, used with @name) into "
      "the app's own folders. Content: frontmatter (name, title, title_tr, title_en, description, description_tr, "
      "description_en, optional tools: comma list) then the instructions. kit: the ready tools that go with it, saved beside it "
      "(<kind>/<name>/kit/) and listed with their exact command under 'Ready tools' wherever the skill or role is used. The user approves the write.",
      {"kind": S("skills or agents", enum=["skills", "agents"]), "name": S("lowercase-name"),
       "content": S("The whole .md file"),
       "kit": {"type": "object", "additionalProperties": {"type": "string"},
               "description": "Optional. {file name: whole content}: .py tools (docstring: first line what it does, then 'Usage: <arguments>'), "
                              "templates, css. A file already there with the same name is replaced."}},
      main="content", required=("kind", "content"))
async def save_catalog(ctx, args, body):
    from ..agents import catalog
    from ..errors import AppError
    kind = args.get("kind") or "skills"
    content = (body or args.get("content") or "").strip() + "\n"
    try:
        meta = catalog.validate(kind, content)
    except AppError as e:
        return ToolResult(False, f"not saved: {e}")
    name = args.get("name") or meta["name"]
    if name != meta["name"]:
        return ToolResult(False, f"not saved: name '{name}' differs from the frontmatter name '{meta['name']}'")
    target = catalog.DIRS[kind] / f"{name}.md"
    exists = target.is_file()
    kit = args.get("kit") or {}
    if isinstance(kit, str):
        kit = loose_json(kit) or {}
    if not isinstance(kit, dict):
        return ToolResult(False, "not saved: kit is {\"file name\": \"content\", ...}")
    for fname, text in kit.items():
        if not re.fullmatch(r"[A-Za-z0-9][\w.-]*(/[A-Za-z0-9][\w.-]*)?", fname or "") or ".." in fname:
            return ToolResult(False, f"not saved: kit file name '{fname}' - a plain name, at most one folder (designs/a.html)")
        if fname.endswith(".py"):
            try:
                compile(str(text), fname, "exec")
            except SyntaxError as e:
                return ToolResult(False, f"not saved: kit/{fname} line {e.lineno}: {e.msg}")
    decision = policy.Decision("allow" if ctx.mode == "full" else "ask", "catalog")
    preview = lambda: change_preview("overwrite" if exists else "new", _text_of(target) if exists else None,  # noqa: E731
                                     content + "".join(f"\n--- kit/{f}\n{t}" for f, t in kit.items()), f"{kind}/{name}.md")
    if msg := await gate(ctx, {"tool": "save_catalog", "path": f"{kind}/{name}.md"}, decision, preview):
        return ToolResult(False, msg)
    catalog.write(kind, name, content)
    for fname, text in kit.items():
        f = catalog.DIRS[kind] / name / "kit" / fname
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(str(text), encoding="utf-8", newline="\n")
    langs = [p.stem for p in LANG_DIR.glob("*.json")]
    try:  # fill missing title_/description_ translations for the installed languages (best effort)
        await asyncio.wait_for(asyncio.to_thread(catalog.localize, langs, [target]), 30)
    except Exception:
        pass
    use = f"/{name}" if kind == "skills" else f"@{name}"
    tools = f", with {len(kit)} kit file(s)" if kit else ""
    return ToolResult(True, f"saved {kind}/{name}.md ({'updated' if exists else 'new'}){tools}; the user can use it as {use}",
                      {"path": f"{kind}/{name}.md", "kind": kind, "name": name, "catalog": True})


TODO_STATES = ("pending", "in_progress", "completed")
# Not a plan item: tool markup ('<tool name="run" ...>') or a raw command line ('& "C:\...\gradle.bat" assembleDebug')
JUNK_ITEM = re.compile(r"^\s*(?:</?\w[\w-]*(?:\s[^>]*)?/?>|&\s*[\"'$]|\$\w+\s*=|[\"']?[A-Za-z]:[\\/][^\s\"']*\.(?:exe|bat|cmd|ps1)\b)|<tool\b",
                       re.I)
# What a to-do item is, as the model itself labels it (the app checks the item by this kind, never by its words)
TODO_KINDS = ("build", "run", "test", "fix", "research", "doc", "other")
KIND_ALIASES = {"write": "build", "code": "build", "create": "build", "implement": "build", "edit": "build",
                "file": "build", "start": "run", "serve": "run", "launch": "run", "deploy": "run", "verify": "test",
                "check": "test", "qa": "test", "browser": "test", "tests": "test", "debug": "fix", "bugfix": "fix",
                "search": "research", "read": "research", "gather": "research", "document": "doc", "docs": "doc",
                "report": "doc", "plan": "other"}
# An item that only says "write / make the plan" (the list is the plan)
META_ITEM = re.compile(r"^\W*(?:(?:bir\s+)?plan[ıi]?\s*(?:yaz|olu[şs]tur|haz[ıi]rla|yap|[çc][ıi]kar)\w*|"
                       r"(?:write|make|create|draft)\s+(?:a\s+|the\s+)?plan|plan(?:ning)?)\W*$", re.I)
STATUS_ALIASES = {"done": "completed", "complete": "completed", "finished": "completed", "checked": "completed",
                  "ok": "completed", "x": "completed", "true": "completed", "tamam": "completed", "bitti": "completed",
                  "tamamlandı": "completed", "yapıldı": "completed", "active": "in_progress", "doing": "in_progress",
                  "running": "in_progress", "current": "in_progress", "started": "in_progress", "inprogress": "in_progress",
                  "todo": "pending", "open": "pending", "not_started": "pending", "waiting": "pending"}


NEED_GROUPS = ["web", "media", "design", "browser", "places", "docs", "templates", "memory", "project", "team", "external", "office", "mcp",
               "mcp_setup", "system", "mobile", "wsl", "google"]  # every tool group (test_tool_catalog_consistency keeps them equal)


@tool("need_tools", '<tool name="need_tools" groups="web,docs"></tool>',
      # Sorun 18: short - the group names say most of it
      "Load more tools by group: web (search, fetch pages), media (see/hear/edit media, voices), design (photos, "
      "images), browser (act in a browser), places (maps, location), docs (make/read documents), templates (document "
      "templates), memory (earlier tasks of this chat), project (symbols, impact), team (other agents/models), external (Codex / Claude Code / Antigravity), office (the user's virtual office: board, meetings), mcp "
      "(connected MCP servers' tools), mcp_setup (find/connect MCP "
      "servers), system (this PC), mobile (emulators), wsl (PHP/MySQL server), google (the user's Google account). "
      "files = back to the work tools (write, edit, run).",
      # "files" is not a group of tools: it lifts the read-only limit (P2-15: the soft-gate note named it, the list
      # did not, and models were told the group does not exist)
      {"groups": S("Comma separated group names")},
      main="groups", required=("groups",))
async def need_tools(ctx, args, body):  # handled by the orchestrator (it owns the task's tool offer)
    return ToolResult(False, "need_tools is handled by the agent loop.")


def todo_patch(current: list[dict], spec: dict) -> list[dict] | None:
    """A short update of the list the run already has, so a model never retypes the whole plan to tick one item
    (gemma spent 1-2 minutes writing a 1.4K-character list 26 times in one task):
    {"advance": true} finishes the item in progress and starts the next; {"done": [2, 3]} / {"start": 4} by 1-based
    number; {"add": ["Fix the bundler error"]} appends items. None when spec holds none of these."""
    if not current or not isinstance(spec, dict) or not ({"advance", "done", "start", "add"} & spec.keys()):
        return None
    items = [dict(t) for t in current]

    def nums(v) -> list[int]:
        # [4, 5], "4,5,6", "4-8", "[4, 5]", "4 5": weak models send every shape (round 6 sent "4,5,6,7,8" and the
        # items stayed open while the model believed them done)
        out = []
        for x in (v if isinstance(v, list) else [v]):
            for lo, hi, one in re.findall(r"(\d+)\s*(?:-|\.\.|–)\s*(\d+)|(\d+)", str(x)):
                a, b = (int(lo), int(hi)) if lo else (int(one), int(one))
                out.extend(range(a, min(b, a + 100) + 1))
        return [n for n in dict.fromkeys(out) if 1 <= n <= len(items)]
    if str(spec.get("advance", "")).lower() in ("true", "1", "yes"):
        for t in items:
            if t["status"] == "in_progress":
                t["status"] = "completed"
        if nxt := next((t for t in items if t["status"] == "pending"), None):
            nxt["status"] = "in_progress"
    for n in nums(spec.get("done", [])):
        items[n - 1]["status"] = "completed"
    for n in nums(spec.get("start", []))[:1]:
        for t in items:
            if t["status"] == "in_progress":
                t["status"] = "pending"
        items[n - 1]["status"] = "in_progress"
    add = spec.get("add") or []
    if isinstance(add, str) and add.strip().startswith("["):
        try:  # native calls send every field as text: add="[]" became an item called "[]"
            add = json.loads(add)
        except ValueError:
            add = [add.strip("[] ")]
    # An added item the list already has (open or finished) is not a second copy: nemotron "added" three items that
    # were already on its list, the list became 8 items with 3 open twins, and the app's status block and nudges
    # listed the twins as open work after review.md was written.
    have = {_item_key(t["content"]) for t in items}
    for c in (add if isinstance(add, list) else [add]):
        if str(c).strip() and not JUNK_ITEM.search(str(c)) and _item_key(str(c)) not in have:
            have.add(_item_key(str(c)))
            items.append({"content": str(c).strip()[:200], "status": "pending"})
    return items


def _item_key(content: str) -> str:
    return re.sub(r"\W+", " ", str(content).lower()).strip()


def loose_json(text: str):
    """JSON as weak models write it: in a fence, with trailing commas, single quotes / Python literals, or as plain
    lines ('1. item', '- [x] item'). Returns the parsed value or raises ValueError. (A valid-looking list with one
    trailing comma failed again and again with 'items must be a JSON array', and the model gave up its plan.)"""
    s = str(text or "").strip()
    # A todo call left open swallowed the next call (nemotron: the list became the two "items"
    # '<tool name="run" shell="powershell" cwd="...">' and the gradle command line): nothing from a tag on is the plan.
    if (cut := re.search(r"</?tool\b", s)) and cut.start() > 0:
        s = s[:cut.start()].strip()
    s = re.sub(r"^```[\w-]*\s*\n?|\n?```\s*$", "", s).strip()
    s = re.sub(r"^(?:items|todos)\s*[=:]\s*", "", s)
    for cand in (s, s[s.find("["):s.rfind("]") + 1] if "[" in s and "]" in s else ""):
        if not cand:
            continue
        from . import softjson
        try:
            return softjson.read(cand)
        except ValueError:
            pass
        try:
            import ast
            val = ast.literal_eval(re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", cand)))
            if isinstance(val, (list, dict)):
                return val
        except (ValueError, SyntaxError):
            pass
    lines = [ln for ln in s.split("\n") if ln.strip()]
    if any(re.match(r"^\s*(?:advance|done|start|add|items|status|content)\s*[=:]", ln, re.I) for ln in lines):
        raise ValueError("arguments, not a list")  # advance=true written as the body is not a new plan
    items = []
    for ln in lines:
        m = re.match(r"^\s*(?=[-*•]|\d+[.)]|\[[ xX>~-]\])(?:[-*•]|\d+[.)])?\s*(\[[ xX>~-]\])?\s*(.+?)\s*$", ln)
        if not m or len(m.group(2)) < 2 or m.group(2)[:1] in "[{":
            raise ValueError("not a list")
        mark = (m.group(1) or "").lower()
        items.append({"content": m.group(2), "status": "completed" if "x" in mark else
                      "in_progress" if ">" in mark or "~" in mark else "pending"})
    if not items:
        raise ValueError("empty")
    return items


@tool("todo", '<tool name="todo">[{"content": "Create the database schema", "status": "in_progress"}, ...]</tool>',
      # Sorun 18: short; no word about the app checking items (it made models chase ticks)
      "Task list shown live to the user. For a task of 3+ steps send the whole plan (short items in the user's "
      "language) in the same reply as the first actions. Later updates are short, never the whole list again: "
      "advance=true with the next step's call, done=[numbers], start=number (1-based), add=[\"item\"]. One item "
      "in progress.",
      {"items": {"type": "array", "description": "The whole list, in order (first call / a new plan only)",
                 "items": {"type": "object", "properties": {"content": S("Short imperative item"),
                                                            "status": S("Item state", enum=list(TODO_STATES)),
                                                            "kind": S("What the item is", enum=list(TODO_KINDS)),
                                                            "paths": {"type": "array", "items": {"type": "string"},
                                                                      "description": "Project-relative files this item delivers"},
                                                            "expected_text": S("Browser test: visible text expected after the action"),
                                                            "browser_url": S("Exact page URL where expected_text must be observed"),
                                                            "check": S("Required verification method",
                                                                       enum=["browser", "command", "document"])},
                           "required": ["content", "status"]}},
       "advance": {"type": "boolean", "description": "Finish the item in progress and start the next"},
       "done": {"type": "array", "items": {"type": "integer"}, "description": "Item numbers (1-based) now finished"},
       "start": {"type": "integer", "description": "Item number (1-based) to work on now"},
       "add": {"type": "array", "items": {"type": "string"}, "description": "New items to append"},
       "files": {"type": "array", "description": "New work of three or more files that use each other: the file plan, with the first list. The app checks the links and keeps it before you",
                 "items": {"type": "object", "properties": {"path": S("Path from the task's folder"), "gives": S("What other files use of it: functions with parameters and result, tables, ids, classes"),
                                                            "uses": {"type": "array", "items": {"type": "string"}, "description": "Project files it includes, calls or links"}}, "required": ["path"]}},
       "skill": S("With the first plan: the skill from the Skills list whose purpose is this task's goal. Its steps come back with the result, no use_skill call needed; empty = none fits")},
      main="items", required=())
async def todo(ctx, args, body):
    try:
        raw = (loose_json(body) if body.strip() else []) if isinstance(body, str) else body
    except ValueError:
        return ToolResult(False, 'items must be a JSON array like [{"content": "...", "status": "pending"}]')
    if isinstance(raw, dict):
        raw = raw.get("items") or raw.get("todos") or []
    items = []
    for it in raw if isinstance(raw, list) else []:
        if isinstance(it, str):
            it = {"content": it, "status": "pending"}
        if isinstance(it, dict) and str(it.get("content") or "").strip() and not JUNK_ITEM.search(str(it["content"])):
            st =str(it.get("status") or "").strip().lower().replace("-", "_").replace(" ", "_")
            # "done" / "complete" / "in-progress" as models write them (nemotron sent "done": the list stayed 0/2
            # completed and it retried for seven turns)
            st = STATUS_ALIASES.get(st, st)
            st = st if st in TODO_STATES else "pending"
            item = {"content": str(it["content"]).strip()[:200], "status": st}
            kind = str(it.get("kind") or it.get("type") or "").strip().lower()
            kind = KIND_ALIASES.get(kind, kind)
            if kind in TODO_KINDS:
                item["kind"] = kind  # the model's own reading of the item: the app checks it by this, not by words
            if it.get("check") in ("browser", "command", "document"):
                item["check"] = it["check"]
                if it["check"] == "browser" and isinstance(it.get("expected_text"), str) and it["expected_text"].strip():
                    item["expected_text"] = it["expected_text"].strip()[:300]
                    if isinstance(it.get("browser_url"), str) and it["browser_url"].strip():
                        item["browser_url"] = it["browser_url"].strip()
            if isinstance(it.get("paths"), list):
                item["paths"] = [v.strip() for v in it["paths"] if isinstance(v, str) and v.strip()][:40]
            items.append(item)
    if not items:
        return ToolResult(False, "The list is empty. Send all items with content and status.")
    # "Planı yaz" as the whole plan: EVREN's list stayed "0/1 Planı yaz" for a four-minute task - the list IS the plan,
    # an item about writing it is no step. Such items are dropped; a list of only them is refused.
    real = [i for i in items if not META_ITEM.search(i["content"])]
    if not real:
        return ToolResult(False, "Refused: this list only says to write the plan - the list itself IS the plan. Send "
                                 "the real steps of the task as items (e.g. write index.html, write script.js, start "
                                 "it), the first one in_progress.")
    items = real
    done = sum(i["status"] == "completed" for i in items)
    left = [i["content"] for i in items if i["status"] == "in_progress"] + \
        [i["content"] for i in items if i["status"] == "pending"]
    note = f"Next: {left[0]}. Keep going." if left else "All items are completed: give the final answer."
    return ToolResult(True, f"To-do list updated ({done}/{len(items)} completed). {note}", {"todos": items[:30]})
