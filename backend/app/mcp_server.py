"""AI IQ 300 as an MCP server (2026-12-17): other programs on this computer (Claude Desktop, Claude Code, Codex CLI,
Cursor, VS Code, Gemini CLI, any MCP client) use this app's tools at http://127.0.0.1:<port>/mcp.

Transport: MCP Streamable HTTP, JSON-RPC 2.0 over POST, a JSON answer per request (no server-sent stream: every tool
answers once). Methods: initialize, ping, tools/list, tools/call (and the notifications, answered 202).
Security: off until the user switches it on; this computer only (loopback, never the remote-control port or the tunnel,
a browser's foreign Origin is refused); a Bearer token of its own, kept with the app's secrets and renewable.
The tools run in one folder of the user's choice with the app's own guards, at the access level chosen in Settings > MCP:
read (looking up only), auto (files in the folder; commands the app judges risky are refused) or full. Nobody sits at an
approval card for an outside caller, so an operation that would ask the user is refused instead of waiting.

The tools are the same ones the subscription agents get through agent_bridge (minus those that need a chat task of
their own), described by the same schemas.
"""
from __future__ import annotations

import asyncio
import hmac
import secrets
import time
from collections import deque
from pathlib import Path

from .config import DATA_DIR, get_secret, load_settings, redact, save_settings, set_secret

SECRET = "mcp_server_token"
NAME = "aiiq-300"  # the server's name in the clients' configurations
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
ACCESS = ("read", "auto", "full")
# Looking up only: nothing on disk or elsewhere changes
READ_TOOLS = {"health_check", "list_models", "read_file", "read_document", "list_dir", "search_code", "symbols", "impact", "web_search", "fetch_url",
              "research", "system_info", "hardware_info", "software_info", "mobile_info", "recall", "inspect_media",
              "mcp_search", "places"}
# Tools that work only inside one of the app's own chat tasks (its task list, its tool groups, its team board, its
# browser hand-over to the user), or that would let a caller reach other MCP servers' secrets-backed tools blindly
NEEDS_TASK = {"need_tools", "todo", "team", "browser_handoff", "use_skill", "save_catalog", "mcp_add",
              "my_location"}  # the user's location is never handed to an outside program

# Tool groups as Settings > MCP shows them (and the MCP annotations clients use to judge a call)
GROUPS = {
    "files": ["read_file", "write_file", "edit_file", "delete_file", "list_dir", "search_code", "symbols", "impact",
              "read_document"],
    "commands": ["run", "start", "stop", "process"],
    "web": ["web_search", "fetch_url", "research", "places", "browser_check", "web_screenshot", "stock_photo"],
    "browser": [],  # every browser_* tool
    "documents": ["make_doc", "doc_template", "render_diagram"],
    "media": ["inspect_media", "generate_image", "edit_video", "animate_image", "generate_video", "speech_to_text",
              "text_to_speech"],
    "system": ["health_check", "system_info", "hardware_info", "software_info", "mobile_info", "mobile_env", "wsl_env"],
    "agents": ["list_models", "ask_model", "ask_models", "external_agent"],
    "memory": ["remember", "recall"],
    "mcp": ["mcp", "mcp_search"],
}
DESTRUCTIVE = {"delete_file", "run", "start", "stop", "process", "edit_video", "wsl_env", "mobile_env"}
OPEN_WORLD = {"web_search", "fetch_url", "research", "places", "browser_check", "web_screenshot", "stock_photo", "mcp",
              "mcp_search", "ask_model", "ask_models", "external_agent", "generate_image", "generate_video", "animate_image"}


def group_of(name: str) -> str:
    if name.startswith("browser_"):
        return "browser"
    return next((g for g, names in GROUPS.items() if name in names), "other")


LOG: deque = deque(maxlen=60)  # the latest calls, shown in Settings > MCP
_sessions: dict[str, dict] = {}  # Mcp-Session-Id -> {client, version, at, last, calls}


# the names clients give themselves in initialize, as people know them
CLIENT_NAMES = {"claude-ai": "Claude Desktop", "claude-code": "Claude Code", "codex-mcp-client": "Codex",
                "codex_cli_rs": "Codex", "cursor-vscode": "Cursor", "visual studio code": "VS Code",
                "windsurf-client": "Windsurf", "gemini-cli-mcp-client": "Gemini CLI"}


def client_label(name: str) -> str:
    return CLIENT_NAMES.get(name.lower(), name) if name else "?"


def clients_seen(within: float = 86400) -> list[dict]:
    """One row per program (a program opens a new session each time it starts or checks its servers)."""
    now, rows = time.time(), {}
    for s in _sessions.values():
        last = s.get("last") or s.get("at") or 0
        if now - last >= within:
            continue
        key = client_label(s.get("client") or "")
        r = rows.setdefault(key, {"client": key, "version": "", "since": s.get("at"), "last": 0, "calls": 0, "listed": 0,
                                  "sessions": 0})
        r["calls"] += s.get("calls", 0)
        r["listed"] = max(r["listed"], s.get("listed", 0))
        r["sessions"] += 1
        if last >= r["last"]:
            r["last"], r["version"] = last, s.get("version") or r["version"]
        r["since"] = min(r["since"] or last, s.get("at") or last)
    return sorted(rows.values(), key=lambda x: -x["last"])


def cfg() -> dict:
    c = dict(load_settings().get("mcp_server") or {})
    c.setdefault("enabled", False)
    c["access"] = c.get("access") if c.get("access") in ACCESS else "read"
    c["root"] = str(c.get("root") or DATA_DIR / "mcp-workspace")
    return c


def token(create: bool = True) -> str:
    tok = get_secret(SECRET) or ""
    if not tok and create:
        tok = "aiiq_" + secrets.token_urlsafe(32)
        set_secret(SECRET, tok)
    return tok


def renew_token() -> str:
    set_secret(SECRET, None)
    return token()


def end_session(session_id: str) -> None:
    _sessions.pop(session_id, None)


def tool_names(access: str | None = None) -> list[str]:
    from . import agent_bridge
    access = access or cfg()["access"]
    names = [n for n in agent_bridge.offered() if n not in NEEDS_TASK]
    names = [n for n in names if n in READ_TOOLS] if access == "read" else names
    return names + [n for n in OWN_TOOLS if access != "read" or n not in OWN_WRITE]  # this server's own tools


def _pool_note() -> str:
    """The models ask_model / team can reach now (2026-12-18): an outside program has no app prompt that lists them,
    so it could not name one the user asked for."""
    from .llm import router
    try:
        pool = router.pool()
    except Exception:  # noqa: BLE001
        return ""
    if not pool:
        return "\nThe multi-model pool is off or empty now: the user turns it on in Settings > Models > Multi-model."
    return ("\nMulti-model pool now (give one as model / a member's agent, by id or words of it):\n"
            + "\n".join(f"- {e['model']}" + (f" ({', '.join(e['tags'])})" if e["tags"] else "") for e in pool[:20]))


# 2026-12-18 ("a tool to reach the model pool and pick the model it wants", then Codex's own list: parallel
# hand-out, token / quota numbers, models reviewing each other's work, a health check). The app's own models have
# all this in their prompt and in the team tool; the parallel call is specific to the server.
OWN_TOOLS = {
    "ask_models": {
        "name": "ask_models", "title": "Ask models in parallel",
        "description": "Hand 1-6 self-contained parts to pool models AT THE SAME TIME (each on a different model when "
                       "the pool has enough), e.g. code on one, research on another, tests on a third. Each part: "
                       "task (with all the code/text it needs: the models have no files and no tools), optional model "
                       "(id or words of it, from list_models) and need. review=true: one more pool model, one that "
                       "wrote none of the parts when possible, checks every answer (bugs, wrong results, missing "
                       "cases) and lists fixes. The result gives each answer with the model that wrote it, its tokens "
                       "and its time, then the review and the totals.",
        "inputSchema": {"type": "object", "properties": {
            "parts": {"type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "object", "properties": {
                "title": {"type": "string", "description": "Short name of the part"},
                "task": {"type": "string", "description": "The complete part, with the code/text it needs"},
                "model": {"type": "string", "description": "A pool model (id or words of it); empty = chosen by need"},
                "need": {"type": "string", "enum": ["code", "reasoning", "fast", "vision", "long_context", "writing"]},
                "kind": {"type": "string", "description": "The kind of work, kept in the model's per-kind record",
                         "enum": ["code", "tests", "review", "research", "analysis", "writing", "translation", "other"]}},
                "required": ["task"]}},
            "review": {"type": "boolean", "description": "Another pool model reviews all the answers"},
            "review_model": {"type": "string", "description": "The reviewer (id or words of it); empty = chosen"}},
            "required": ["parts"]},
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True}},
}
OWN_WRITE = {"ask_models"}  # not offered at the read-only access level


def _use_line(mid_or_prov: str) -> str:
    """'5 h: 12 requests, 48,210 tokens (limit 100 requests) · 7 d: ...' for a model ('prov:model') or a provider."""
    from .llm import router, usage
    lim = (router.multi_settings().get("limits") or {}).get(usage.provider_of(mid_or_prov.rstrip(":") + ":x")) or {}
    out = []
    for name, label in (("5h", "5 h"), ("week", "7 d")):
        w = usage.window(mid_or_prov, name)
        caps = [f"{lim[k]:,} {k.split('_')[0]}" for k in (f"requests_{name}", f"tokens_{name}") if lim.get(k)]
        out.append(f"{label}: {w['requests']} requests, {w['tokens']:,} tokens" + (f" (limit {', '.join(caps)})" if caps else ""))
    return " · ".join(out)


def _perf(st: dict | None) -> str:
    """A model's track record (Settings > Models) in one line: tasks, success, time to first token, a turn's time,
    output speed, the last error."""
    if not st or not st.get("tasks"):
        return "no record yet"
    bits = [f"{st['tasks']} tasks, {st.get('ok', 0)} ok" + (f", {st['failed']} failed" if st.get("failed") else "")
            + (f", {st['partial']} unfinished" if st.get("partial") else "")]
    if st.get("first_ms"):
        bits.append(f"first token {st['first_ms'] / 1000:.1f} s")
    if st.get("turn_ms"):
        bits.append(f"a turn {st['turn_ms'] / 1000:.1f} s")
    if st.get("tps"):
        bits.append(f"{st['tps']:.0f} tokens/s")
    if st.get("last"):
        bits.append("last used " + time.strftime("%Y-%m-%d %H:%M", time.localtime(st["last"])))
    if st.get("failed") and st.get("last_error"):
        bits.append(f"last error: {str(st['last_error'])[:100]}")
    line = ", ".join(bits)
    if kinds := st.get("kinds"):  # per kind of work: code, tests, review... (the team lead's question)
        per = []
        for k, v in sorted(kinds.items(), key=lambda kv: -kv[1].get("tasks", 0)):
            ok_pct = round(100 * v.get("ok", 0) / v["tasks"]) if v.get("tasks") else 0
            per.append(f"{k} {v.get('tasks', 0)}x {ok_pct}% ok" + (f" {v['turn_ms'] / 1000:.1f} s" if v.get("turn_ms") else "")
                       + (f" {v['tps']:.0f} t/s" if v.get("tps") else ""))
        line += "; by kind: " + ", ".join(per)
    return line


async def list_models() -> str:
    from . import external_agents as ext
    from .cli_agents import REGISTRY
    from .llm import modelstats, router
    stats = modelstats.all_stats()
    shown: set[str] = set()
    pool = router.pool()
    lines = []
    if pool:
        lines.append("Multi-model pool (ask_model / ask_models model=..., or empty to let the app pick by need):")
        for e in pool:
            ok, why = router.availability(e["model"])
            try:
                info = await asyncio.wait_for(router.context_info(e["model"]), 5)
            except Exception:  # noqa: BLE001
                info = {}
            bits = ["usable now" if ok else f"not usable now: {why}"]
            if info.get("max"):
                bits.append(f"context {int(info['max']):,} tokens")
            if info.get("vision") or "vision" in e["tags"]:
                bits.append("reads images")
            lines.append(f"- {e['model']}" + (f" [{', '.join(e['tags'])}]" if e["tags"] else "") + " - " + ", ".join(bits))
            lines.append(f"  used: {_use_line(e['model'])}")
            lines.append(f"  performance: {_perf(stats.get(e['model']))}")
            shown.add(e["model"])
    else:
        lines.append("The multi-model pool is off or empty: the user turns it on in AI IQ 300, Settings > Models > "
                     "Multi-model. ask_model / ask_models cannot be used until then.")
    agents = ext.enabled()
    if agents:
        cfg_a = ext._cfg()
        lines.append("Coding agents on this computer (external_agent agent=...):")
        for a in agents:
            model = (cfg_a.get(a) or {}).get("model") or ""
            key = f"{REGISTRY[a].pid}:{model}" if model else ""
            mine = [k for k in stats if k.startswith(REGISTRY[a].pid + ":")]
            lines.append(f"- {a} = {ext.NAMES[a]}, model {model or 'its default'}")
            for k in ([key] if key in stats else []) + [k for k in mine if k != key]:
                lines.append(f"  performance ({k.split(':', 1)[1]}): {_perf(stats[k])}")
                shown.add(k)
    providers = load_settings()["providers"]
    rest = sorted((k for k in stats if k not in shown and stats[k].get("tasks")), key=lambda k: -(stats[k].get("last") or 0))
    if rest:  # the main models the user chats with: local (Ollama, llama.cpp) and cloud, as the app measured them
        lines.append("Other models' performance in this app (main chat models, local and cloud; not callable here "
                     "unless in the pool):")
        for k in rest[:20]:
            prov = providers.get(k.partition(":")[0]) or {}
            kind = "CLI" if k.split(":", 1)[0] in modelstats.CLI_PREFIXES else ("local" if prov.get("local") else "cloud")
            lines.append(f"- {k} ({kind}): {_perf(stats[k])}")
    local = {k: v for k, v in providers.items() if v.get("local") and router.usable(k, v)}
    for pid, v in local.items():  # installed local models, measured or not (they run on this computer's CPU/GPU)
        try:
            got = await asyncio.wait_for(router.models_for(pid), 5)
        except Exception:  # noqa: BLE001
            got = {}
        names = [m.get("id") or m.get("name") for m in (got.get("models") or []) if isinstance(m, dict)]
        names = [n for n in names if n and f"{pid}:{n}" not in shown and f"{pid}:{n}" not in rest[:20]]
        if names:
            lines.append(f"Local models installed in {v.get('name', pid)} (main chat models; ask_model uses the cloud "
                         "pool only):")
            lines += [f"- {pid}:{n}: {_perf(stats.get(f'{pid}:{n}'))}" for n in names[:20]]
    lines.append("Performance is the app's own measure over real tasks (Settings > Models): first token and turn time "
                 "are averages that follow recent use; tokens/s is output speed while writing.")
    return "\n".join(lines)


async def ask_models(ctx, arguments: dict) -> tuple[bool, str, str]:
    """The parts at the same time, each reserved its own pool model first (so two parts do not land on one model while
    others are free), then the optional review. (ok, text, the models used for the log)."""
    from .llm import router
    from .tools.agent_tools import ask_one
    parts = [p for p in (arguments.get("parts") or []) if isinstance(p, dict) and str(p.get("task") or "").strip()][:6]
    if not parts:
        return False, "parts is empty: give 1-6 parts, each with a task.", ""
    if not router.pool():
        return False, ("The multi-model pool is off or empty: the user turns it on in AI IQ 300, Settings > Models > "
                       "Multi-model."), ""
    taken: set[str] = set()
    chosen: list[str] = []
    for p in parts:  # the named ones first, then the rest spread over the models still free
        mid = router.find_pool(p["model"])[0] if str(p.get("model") or "").strip() else ""
        chosen.append(mid or "")
        taken |= {mid} if mid else set()
    for i, p in enumerate(parts):
        if str(p.get("model") or "").strip():
            continue
        mid, _ = await router.pick(p.get("need") or None, len(str(p["task"])) // 3 + 2000, exclude=taken)
        chosen[i] = mid or ""
        taken |= {mid} if mid else set()
    t0 = time.monotonic()

    async def one(i: int, p: dict):
        named = str(p.get("model") or "").strip()
        kind = str(p.get("kind") or "")
        res = await ask_one(ctx, str(p["task"]), named or chosen[i], p.get("need") or None, kind=kind)
        if not res.ok and not named and chosen[i]:  # the reserved model failed: any other free one
            res = await ask_one(ctx, str(p["task"]), "", p.get("need") or None, avoid={chosen[i]}, kind=kind)
        return res

    results = await asyncio.gather(*(one(i, p) for i, p in enumerate(parts)))
    out, used = [], []
    tok_in = tok_out = 0
    for i, (p, r) in enumerate(zip(parts, results, strict=True), 1):
        title = str(p.get("title") or f"Part {i}")
        out.append(f"## {i}. {title}\n{r.output}")
        if r.ok:
            used.append(r.data.get("model") or "")
            tok_in += int(r.data.get("input") or 0)
            tok_out += int(r.data.get("output") or 0)
    if arguments.get("review") and any(r.ok for r in results):
        answers = "\n\n".join(f"### Part {i}: {p.get('title') or ''}\nTask:\n{p['task']}\n\nAnswer ({r.data.get('model')}):\n"
                              f"{r.output}" for i, (p, r) in enumerate(zip(parts, results, strict=True), 1) if r.ok)
        reviewer = str(arguments.get("review_model") or "").strip()
        rev = await ask_one(ctx, answers, reviewer, "reasoning", avoid=set(used), kind="review",
                            system="You review answers that other AI models wrote for the tasks given. For each part: "
                                   "the concrete problems (bugs, wrong results, unhandled cases, claims that are not "
                                   "true) with the fix, or 'no problems found'. Be specific and short; do not rewrite "
                                   "answers that are right.")
        out.append(f"## Review\n{rev.output}")
        if rev.ok:
            used.append("review " + str(rev.data.get("model") or ""))
            tok_in += int(rev.data.get("input") or 0)
            tok_out += int(rev.data.get("output") or 0)
    done = sum(r.ok for r in results)
    out.append(f"## Totals\n{done} of {len(parts)} parts answered · {tok_in:,} in / {tok_out:,} out tokens · "
               f"{time.monotonic() - t0:.1f} s (parts ran at the same time)")
    return done > 0, "\n\n".join(out), ", ".join(dict.fromkeys(m for m in used if m))


async def health_check(fields=None, compact=False) -> str:
    import shutil

    import httpx

    from . import external_agents as ext
    from . import mcp_client
    from .config import VERSION
    from .llm import router, usage
    from .tools import info_fields
    selected, compact, unknown = info_fields.options({"fields": fields, "compact": compact}, info_fields.HEALTH)
    wanted = set(info_fields.HEALTH) if selected is None else selected
    default = selected is None and not compact
    lines, data = [], {}
    if wanted & {"app", "version", "access", "workspace", "disk"}:
        c = cfg()
        if default:
            lines.append(f"AI IQ 300 {VERSION} · MCP access: {c['access']} · workspace: {c['root']}")
        else:
            for k, v in (("app", "AI IQ 300"), ("version", VERSION), ("access", c["access"]), ("workspace", c["root"])):
                if k in wanted:
                    data[k] = v
    if "disk" in wanted:
        try:
            free = shutil.disk_usage(Path(c["root"]) if Path(c["root"]).exists() else DATA_DIR).free
            if default:
                lines.append(f"Free disk space there: {free / 1e9:.1f} GB")
            else:
                data["disk"] = f"{free / 1e9:.1f} GB"
        except OSError:
            pass

    async def reach(url: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=3) as cl:
                await cl.get(url.rstrip("/"))
            return "reachable"
        except Exception as e:  # noqa: BLE001
            return f"NOT reachable ({type(e).__name__})"

    if "providers" in wanted:
        providers = load_settings()["providers"]
        usable = {k: v for k, v in providers.items() if router.usable(k, v)}
        if default:
            lines.append("AI providers:" if usable else "AI providers: none set up (Settings > Models).")
        else:
            data["providers"] = {}
        for k, v in usable.items():
            st = await reach(v.get("base_url") or "") if v.get("local") and v.get("base_url") else ""
            cds = [f"{m} until {time.strftime('%H:%M', time.localtime(d['until']))} ({d.get('code')})"
                   for m, d in (usage._load().get("cooldowns") or {}).items()
                   if (m == f"{k}:*" or m.startswith(k + ":")) and d.get("until", 0) > time.time()]
            status = (f"{v.get('name', k)} ({'local' if v.get('local') else 'cloud'})" + (f", server {st}" if st else "")
                      + (f", cooling down: {'; '.join(cds)}" if cds else ", no cooldown")
                      + ("" if v.get("local") else f" · used {_use_line(k + ':')}"))
            if default:
                lines.append("- " + status)
            else:
                data["providers"][k] = status
    if "pool" in wanted:
        models = []
        for entry in router.pool():
            model = entry["model"]
            ok, reason = router.availability(model)
            models.append(f"{model} ({'ok' if ok else reason})")
        if default:
            lines.append("Model pool: " + (", ".join(models) or "off or empty."))
        else:
            data["pool"] = models
    st = mcp_client.status() if "mcp" in wanted else {}
    if st or ("mcp" in wanted and not default):
        on = [k for k, s in st.items() if s["enabled"]]
        run = [k for k in on if st[k]["running"]]
        bad = [f"{k} ({str(st[k]['error'])[:80]})" for k in on if not st[k]["running"] and st[k]["error"]]
        # the app starts a server the first time a tool of it is needed: not started yet is not an error
        if default:
            lines.append(f"Connected MCP servers: {len(on)} switched on, {len(run)} running, "
                         f"{len(on) - len(run) - len(bad)} start when first used"
                         + (f"; with an error: {', '.join(bad)}" if bad else ""))
        else:
            data["mcp"] = {"enabled": len(on), "running": len(run), "pending": len(on) - len(run) - len(bad),
                           "errors": bad}
    if "agents" in wanted:
        agents = ext.enabled()
        if default:
            lines.append("Coding agents: " + (", ".join(ext.NAMES[a] for a in agents) if agents else "none switched on"))
        else:
            data["agents"] = [ext.NAMES[a] for a in agents]
    if default:
        return "\n".join(lines)
    return info_fields.render(data, compact, info_fields.HEALTH, unknown)


def schemas(access: str | None = None) -> list[dict]:
    """The tools in MCP form: whole descriptions (an outside client has no app prompt that explains them) and the
    standard annotations (read-only, destructive, open world) a client uses to decide what to confirm."""
    from .agent_bridge import _lean
    from .tools.registry import tool_schemas
    return [{"name": s["name"], "title": s["name"].replace("_", " ").capitalize(),
             "description": s["description"] + (_pool_note() if s["name"] in ("ask_model", "team") else ""),
             "inputSchema": _lean({"type": "object", **{k: v for k, v in s["parameters"].items() if k != "type"}}),
             "annotations": {"readOnlyHint": s["name"] in READ_TOOLS,
                             "destructiveHint": s["name"] in DESTRUCTIVE,
                             "openWorldHint": s["name"] in OPEN_WORLD}}
            for s in tool_schemas(set(tool_names(access)))] + [OWN_TOOLS[n] for n in tool_names(access) if n in OWN_TOOLS]


def allowed_request(headers, client_host: str, remote: bool) -> str:
    """'' when the request may use the server, else why not (the answer's message)."""
    if not cfg()["enabled"]:
        return "The AI IQ 300 MCP server is off (Settings > MCP > AI IQ 300 MCP)."
    if remote or headers.get("cf-connecting-ip") or headers.get("x-forwarded-for") or \
            client_host not in ("127.0.0.1", "::1", "localhost"):
        return "The AI IQ 300 MCP server answers programs on this computer only."
    origin = (headers.get("origin") or "").lower()
    if origin and not any(origin.startswith(p) for p in ("http://127.0.0.1", "http://localhost", "http://[::1]")):
        return "Origin not allowed."
    got = (headers.get("authorization") or "").removeprefix("Bearer ").removeprefix("bearer ").strip()
    want = token(create=False)
    if not want or not hmac.compare_digest(got.encode(), want.encode()):
        return "Missing or wrong token (Authorization: Bearer ...)."
    return ""


def _ok(rid, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _err(rid, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


INSTRUCTIONS = ("AI IQ 300 lends its tools: files in its MCP workspace folder (read, write, edit, search, code symbols), "
                "commands and servers, web search, page reading and research, documents (Word, Excel, PowerPoint, "
                "PDF), images and video, the computer's hardware and software, the browser, other MCP servers the "
                "user connected, its memory, its model pool and the installed coding agents. list_models shows the "
                "pool (with quota use) and the agents; ask_model asks one pool model, ask_models several at the same "
                "time with an optional review by another model, external_agent hands a task to Codex / Claude Code / "
                "Antigravity; health_check tells what works now. Paths are relative to the workspace folder. Which tools are listed depends on the "
                "access level the user chose.")


async def handle(msg, session_id: str = "", access: str | None = None, via: str = "") -> dict | None:
    """One JSON-RPC message -> its answer (None for a notification). access: the level of a connection that has its own
    (duet.py), else the one set for the programs on this computer. via: shown with the program's name in Activity."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid request")
    rid, method, params = msg.get("id"), msg["method"], msg.get("params") or {}
    if session_id in _sessions:
        _sessions[session_id]["last"] = time.time()
    if rid is None:  # notifications/initialized, notifications/cancelled: nothing to answer
        return None
    if method == "initialize":
        from .config import VERSION
        want = str(params.get("protocolVersion") or "")
        client = (params.get("clientInfo") or {}) if isinstance(params, dict) else {}
        if session_id:
            if len(_sessions) > 200:  # forgotten sessions of clients that never said goodbye
                for k in sorted(_sessions, key=lambda k: _sessions[k].get("last") or 0)[:100]:
                    _sessions.pop(k, None)
            _sessions[session_id] = {"client": (str(client.get("title") or client.get("name") or "")[:60]
                                                + (f" ({via})" if via else "")).strip(),
                                     "version": str(client.get("version") or "")[:20], "at": time.time(),
                                     "last": time.time(), "calls": 0}
        return _ok(rid, {"protocolVersion": want if want in PROTOCOLS else PROTOCOLS[0],
                         "capabilities": {"tools": {"listChanged": False}},
                         "serverInfo": {"name": "AI IQ 300", "title": "AI IQ 300", "version": VERSION},
                         "instructions": INSTRUCTIONS})
    if method == "ping":
        return _ok(rid, {})
    if method == "tools/list":
        tools = schemas(access)
        if session_id in _sessions:  # shown in Activity: the program really received the tools
            _sessions[session_id]["listed"] = len(tools)
        return _ok(rid, {"tools": tools})
    if method == "tools/call":
        name, args = str(params.get("name") or ""), params.get("arguments") or {}
        if name not in tool_names(access):
            return _err(rid, -32602, f"Unknown tool or not allowed at this access level: {name}")
        if session_id in _sessions:
            _sessions[session_id]["calls"] = _sessions[session_id].get("calls", 0) + 1
        ok, text, ms = await call(name, args if isinstance(args, dict) else {},
                                  (_sessions.get(session_id) or {}).get("client", "") or via, access)
        return _ok(rid, {"content": [{"type": "text", "text": text}], "isError": not ok})
    # the other list requests clients send at start (Codex asks for resource templates too): empty, never an error
    # that a strict client could count as a broken server
    empty = {"resources/list": "resources", "resources/templates/list": "resourceTemplates", "prompts/list": "prompts"}
    if method in empty:
        return _ok(rid, {empty[method]: []})
    if method in ("logging/setLevel", "completion/complete"):
        return _ok(rid, {} if method == "logging/setLevel" else {"completion": {"values": [], "hasMore": False}})
    return _err(rid, -32601, f"Method not found: {method}")


async def call(name: str, arguments: dict, client: str = "", access: str | None = None) -> tuple[bool, str, int]:
    from .agents.tooling import path_alias
    from .tools.registry import (
        TOOLS,
        ToolContext,
        ToolResult,
        clip,
        invalid_call,
        split_args,
    )
    c = cfg()
    c["access"] = access or c["access"]
    root = Path(c["root"])
    root.mkdir(parents=True, exist_ok=True)
    ctx = ToolContext(run_id="mcp:" + secrets.token_hex(4), root=root, mode="full" if c["access"] == "full" else "auto",
                      cancel=asyncio.Event(), session_dir=root / ".aiiq", owner="mcp-server",
                      lang=str(load_settings().get("language") or "en"), goal=f"A call from an MCP client ({client or 'unknown'})")
    t0 = time.monotonic()
    used = ""
    try:
        if name == "ask_models":
            ok, text, used = await ask_models(ctx, arguments)
        else:
            args, body = split_args(name, path_alias(name, arguments))
            issue = invalid_call(name, args, body)
            res = ToolResult(False, issue) if issue else await TOOLS[name].fn(ctx, args, body)
            ok, text, used = res.ok, res.output or "", str((res.data or {}).get("model") or "")
    except PermissionError as e:
        ok, text = False, f"DENIED: {e}"
    except KeyError as e:
        ok, text = False, f"Missing required argument: {e}"
    except Exception as e:  # noqa: BLE001 - a tool bug goes back to the caller as its result
        ok, text = False, f"{type(e).__name__}: {e}"
    finally:
        if getattr(ctx, "scratch", None):
            from .process_manager import manager
            from .tools.task_scratch import cleanup
            if not any(p.owner == ctx.owner and p.state in ("running", "queued") for p in manager.procs.values()):
                cleanup(ctx)
    ms = int((time.monotonic() - t0) * 1000)
    # the target shown in Settings > MCP: the model that answered (ask_model), the agent, the path / address / query
    what = used or next((str(arguments.get(k)) for k in ("path", "url", "query", "command", "name", "model", "agent",
                                                          "server", "action") if arguments.get(k)), "")
    LOG.appendleft({"at": time.time(), "tool": name, "ok": ok, "ms": ms, "client": client_label(client) if client else "", "what": what[:120]})
    return ok, clip(redact(text), 60_000), ms


def set_config(enabled: bool | None = None, access: str | None = None, root: str | None = None) -> dict:
    patch = cfg()
    if enabled is not None:
        patch["enabled"] = bool(enabled)
        if enabled:
            token()  # a token exists before the first client asks
    if access is not None:
        if access not in ACCESS:
            raise ValueError("access must be read, auto or full")
        patch["access"] = access
    if root is not None:
        p = Path(root.strip()).expanduser()
        if not p.is_absolute():
            raise ValueError("Give the folder as a full path")
        p.mkdir(parents=True, exist_ok=True)
        patch["root"] = str(p)
    save_settings({"mcp_server": patch})
    return cfg()


def proxy_script() -> Path:
    return Path(__file__).with_name("mcp_stdio_proxy.py")
