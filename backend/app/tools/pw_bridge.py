"""Playwright MCP as THE browser of the agent.

The user's request (2026-12-06): "our own Playwright layer is junk - Playwright MCP is installed, why is it not used?"
When a Playwright MCP server is connected (settings > MCP, `@playwright/mcp`), its own tools - with their own names
and arguments (browser_navigate, browser_snapshot, browser_click target=e3, browser_type, browser_press_key,
browser_wait_for, browser_console_messages ...) - replace the built-in browser_* tools. Models know these tools from
training, so the calls they write fit; the app only adds what its checks need:
  - the page snapshot inline (the server writes it to a .yml file and only links it),
  - new console errors spelled out (the server only counts them: "Console: 3 errors"),
  - a plain word on a ref that is gone (often the model's own delete worked).
Settings > browser > engine: "auto" (default: Playwright MCP when connected), "playwright_mcp", "builtin".
If the server is not running, the built-in browser stays (nothing breaks)."""
from __future__ import annotations

import re
import json
from pathlib import Path

from ..config import load_settings
from .registry import TOOLS, ToolResult, ToolSpec, _network_gate

EXCLUDE = {"browser_run_code_unsafe", "browser_install"}  # arbitrary Node code on the machine / installs
_BUILTIN: dict[str, ToolSpec] = {}  # the built-in specs replaced while the bridge is on
MCP_NAMES: set[str] = set()  # tool names served by Playwright MCP right now
# Playwright MCP's own browser tool names: a skill or agent may list them beside the built-in ones (site-test does).
# They are real tools whenever the server is connected, so a 'tools:' list naming them is valid while it is not.
PLAYWRIGHT_NAMES = frozenset({
    "browser_navigate", "browser_navigate_back", "browser_snapshot", "browser_click", "browser_type", "browser_hover",
    "browser_press_key", "browser_wait_for", "browser_console_messages", "browser_network_requests",
    "browser_network_request", "browser_take_screenshot", "browser_fill_form", "browser_handle_dialog",
    "browser_select_option", "browser_drag", "browser_evaluate", "browser_file_upload", "browser_resize",
    "browser_tabs", "browser_close", "browser_install"})
_state = {"server": None, "errors": {}}
SNAP_LINK = re.compile(r"- \[Snapshot\]\(([^)\n]+\.ya?ml)\)")
CONSOLE_COUNT = re.compile(r"- Console: (\d+) errors?")
PAGE_URL = re.compile(r"- Page URL: (\S+)")
SNAP_MAX = 9000


def server_key() -> str | None:
    """The configured, enabled Playwright MCP server (by id or by its package)."""
    from .. import mcp_client
    for k, cfg in (mcp_client.servers_cfg() or {}).items():
        if not cfg.get("enabled", True):
            continue
        blob = " ".join([k, str(cfg.get("command") or ""), *map(str, cfg.get("args") or [])]).lower()
        if k.lower() == "playwright" or "@playwright/mcp" in blob or "playwright-mcp" in blob:
            return k
    return None


def engine() -> str:
    return str((load_settings().get("browser") or {}).get("engine") or "auto").lower()


def active() -> bool:
    return bool(_state["server"]) and bool(MCP_NAMES)


def sync(force: bool = False) -> bool:
    """Called at the start of every task: Playwright MCP's tools in, the built-in ones out (or back, when the server
    is off / failed / the setting says builtin). force: the built-in browser cannot run, MCP takes over whatever the
    setting says. Returns whether the bridge is on."""
    from .. import mcp_client
    key = server_key()
    want = key and (force or engine() != "builtin")
    tools = []
    if want:
        s = mcp_client._servers.get(key)
        if s and s.ready:
            tools = [t for t in s.tools if t["name"].startswith("browser_") and t["name"] not in EXCLUDE]
    if not tools:
        _restore()
        return False
    if _state["server"] == key and MCP_NAMES - {"browser_batch"} == {t["name"] for t in tools}:
        return True
    _restore()
    for t in tools:
        name = t["name"]
        if name in TOOLS and name not in _BUILTIN:
            _BUILTIN[name] = TOOLS[name]
        schema = t.get("inputSchema") or {}
        required = schema.get("required") or []
        usage = " ".join(f'{k}="{(schema.get("properties") or {}).get(k, {}).get("type", "value")}"' for k in required)
        TOOLS[name] = ToolSpec(name, f'<tool name="{name}"{(" " + usage) if usage else ""}></tool>', (t.get("description") or "").strip(),
                               _proxy(name), dict(schema.get("properties") or {}), None,
                               tuple(schema.get("required") or ()))
        MCP_NAMES.add(name)
    # built-in browser tools Playwright MCP has no tool for are taken out too: one browser, one set of refs
    for name in list(_builtin_names()):
        if name not in MCP_NAMES and name in TOOLS:
            _BUILTIN[name] = TOOLS.pop(name)
    # one batch tool on top (Playwright MCP has none): weak models plan "type, click, check" as one call, and one
    # call is one model turn instead of three
    if "browser_batch" in TOOLS and "browser_batch" not in _BUILTIN:
        _BUILTIN["browser_batch"] = TOOLS["browser_batch"]
    TOOLS["browser_batch"] = ToolSpec(
        "browser_batch", '<tool name="browser_batch">[{"tool": "browser_type", "target": "e2", "text": "Süt al"}, '
        '{"tool": "browser_click", "target": "e3"}]</tool>',
        "Several browser steps in one call, run in order; stops at the first one that fails. Each step is one of the "
        "browser_ tools with its own arguments (target = a ref from the last snapshot). The page after the last step "
        "is returned.", _batch,
        {"steps": {"type": "array", "description": "Steps: {\"tool\": \"browser_click\", \"target\": \"e3\"} ...",
                   "items": {"type": "object"}}}, "steps", ())
    MCP_NAMES.add("browser_batch")
    # browser_check (always offered) opens the page in the same browser: two browsers had two localStorages
    if "browser_check" in TOOLS and "browser_check" not in _BUILTIN:
        _BUILTIN["browser_check"] = TOOLS["browser_check"]
        old = _BUILTIN["browser_check"]
        TOOLS["browser_check"] = ToolSpec("browser_check", old.usage, old.description, _check, old.params, old.main,
                                          old.required)
    _state["server"] = key
    _groups()
    return True


# The built-in tool names models already use, sent on to Playwright MCP's tool for the same thing
ALIASES = {"browser_key": "browser_press_key", "browser_wait": "browser_wait_for",
           "browser_screenshot": "browser_take_screenshot", "browser_form": "browser_fill_form",
           "browser_inspect": "browser_console_messages", "browser_scroll": "browser_press_key"}


def alias(name: str, args: dict, body: str):
    """(name, args) for Playwright MCP when a built-in browser tool name is called while the bridge is on."""
    if not active() or name in MCP_NAMES or name not in ALIASES:
        return None
    a = dict(args or {})
    new = ALIASES[name]
    if name == "browser_wait":
        if a.get("gone"):
            a["textGone"] = a.pop("gone")
        if a.get("ms") and not a.get("text"):
            try:
                a["time"] = max(0.1, float(re.sub(r"[^\d.]", "", str(a.pop("ms"))) or 1000) / 1000)
            except ValueError:
                a["time"] = 1
        a = {k: v for k, v in a.items() if k in ("text", "textGone", "time")}
    elif name == "browser_scroll":
        # Playwright MCP has no scroll tool: an element (ref) is brought into view by hovering it; a long scroll
        # (amount >= 8 steps of 300px) goes to the end / start; left / right use the arrow keys (P2 audit: the
        # amount and the ref were lost, every scroll was one PageDown).
        if a.get("ref") and "browser_hover" in MCP_NAMES:
            return "browser_hover", {"ref": a["ref"], "element": str(a.get("element") or a["ref"])}, body
        d = str(a.get("direction", "")).lower()
        try:
            far = int(a.get("amount") or 3) >= 8
        except (TypeError, ValueError):
            far = False
        a = {"key": {"up": "Home" if far else "PageUp", "left": "ArrowLeft", "right": "ArrowRight"}.get(
            d, "End" if far else "PageDown")}
    elif name == "browser_inspect":
        what = args.get("what", "console")
        if what == "network" and "browser_network_requests" in MCP_NAMES:
            return "browser_network_requests", {}, body
        if what != "console":
            return None
        a = {"level": "error"}
    return new, a, body


async def _check(ctx, args: dict, body: str) -> ToolResult:
    """browser_check on Playwright MCP: open the page, report its console errors (failed loads included)."""
    url = str(args.get("url") or body or "").strip()
    if not url:
        return ToolResult(False, "browser_check needs url=")
    res = await call(ctx, "browser_navigate", {"url": url}, "")
    if not res.ok:
        return res
    bad = re.findall(r"\[\d+ new console error[^\n]*", res.output)
    if "browser_network_requests" in MCP_NAMES:
        network = await call(ctx, "browser_network_requests", {}, "")
        if network.ok:
            failures = [line for line in network.output.splitlines()
                        if re.search(r"=>\s*\[(?:[45]\d\d\b|FAILED\b)", line, re.I)]
            if failures:
                bad.append(f"[{len(failures)} failed request(s): " + " | ".join(failures[:3])[:500] + "]")
        else:
            return ToolResult(False, "Network check unavailable: " + network.output[:300], network.data)
    from .browser import is_local
    if bad and not is_local(url) and not url.lower().startswith("file:") and "://" in url:
        # someone else's site: its console is not the task's code (big test 2026-12-08, B8)
        return ToolResult(True, "PAGE CHECK: the page loaded. Its console has errors, but this is a third-party site, "
                                "not the task's project - nothing to fix there:\n" + "\n".join(bad) + "\n\n" + res.output,
                          {"tool": "browser_check", "engine": "playwright_mcp"})
    verdict = ("PAGE CHECK: errors on the page - fix them, then check again:\n" + "\n".join(bad) if bad else
               "PAGE CHECK: the page loaded with no console errors.")
    return ToolResult(not bad, verdict + "\n\n" + res.output, {"tool": "browser_check", "engine": "playwright_mcp"})


STEP_WORD = {"browser_click": "click", "browser_type": "type", "browser_press_key": "press", "browser_hover": "hover",
             "browser_select_option": "select", "browser_fill_form": "fill", "browser_drag": "drag",
             "browser_navigate": "navigate", "browser_wait_for": "wait", "browser_snapshot": "snapshot",
             "browser_console_messages": "console", "browser_take_screenshot": "screenshot"}


async def _batch(ctx, args: dict, body: str) -> ToolResult:
    import json
    raw = args.get("steps") or args.get("actions") or body or "[]"
    try:
        steps = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return ToolResult(False, 'steps must be a JSON list like [{"tool": "browser_click", "target": "e3"}]')
    if isinstance(steps, dict):
        steps = steps.get("steps") or steps.get("actions") or [steps]
    lines, last, ok, errs = [], "", True, []
    assertions = []
    completed_actions = []
    for i, st in enumerate(steps if isinstance(steps, list) else [], 1):
        if not isinstance(st, dict):
            continue
        st = dict(st)
        tool = str(st.pop("tool", "") or st.pop("action", "") or st.pop("name", ""))
        tool = tool if tool.startswith("browser_") else f"browser_{tool}"
        tool = {"browser_key": "browser_press_key", "browser_wait": "browser_wait_for",
                "browser_fill": "browser_fill_form", "browser_select": "browser_select_option"}.get(tool, tool)
        if tool not in MCP_NAMES or tool == "browser_batch":
            lines.append(f"{i}. {tool}: unknown step")
            ok = False
            break
        res = await call(ctx, tool, st, "")
        word = STEP_WORD.get(tool, tool.removeprefix("browser_"))
        head = re.sub(r"\s+", " ", re.sub(r"```[\s\S]*?```|### \w[^\n]*", " ", res.output))[:200].strip()
        if not res.ok:
            lines.append(f"stopped at step {i} ({word}): {res.output[:600]}")
            ok = False
            break
        assertions.extend(res.data.get("assertions", []))
        completed_actions.append(word)
        lines.append(f"{i}. {word}: ok {head}")
        errs += re.findall(r"\[\d+ new console error[^\n]*", res.output)
        last = res.output
    # a console error of a middle step is not lost in its one-line summary
    extra = [e for e in errs if e not in last]
    text = "\n".join(lines) + ("\n" + "\n".join(extra) if extra else "") + ("\n\n" + last if last else "")
    return ToolResult(ok, text, {"tool": "browser_batch", "engine": "playwright_mcp", "assertions": assertions,
                                 "completed_actions": completed_actions})


def _builtin_names() -> set[str]:
    from .browser_tools import BROWSER_TOOLS
    return set(BROWSER_TOOLS) | set(_BUILTIN)


def _restore() -> None:
    for name in list(MCP_NAMES):
        TOOLS.pop(name, None)
    MCP_NAMES.clear()
    TOOLS.update(_BUILTIN)
    _BUILTIN.clear()
    _state["server"] = None
    _groups()


def _groups() -> None:
    """The browser tool group, the read-only set and the browser-action set follow the engine."""
    from ..agents import checks
    from .browser_tools import BROWSER_TOOLS
    from . import registry
    names = set(MCP_NAMES) if MCP_NAMES else set(BROWSER_TOOLS)
    checks.GROUP_TOOLS["browser"] = names
    checks.GROUPED.clear()
    checks.GROUPED.update(set().union(*checks.GROUP_TOOLS.values()) | checks.STATE_TOOLS)
    registry.READ_ONLY.update({"browser_snapshot", "browser_console_messages", "browser_network_requests",
                               "browser_network_request", "browser_take_screenshot", "browser_wait_for", "browser_find"})


def _proxy(name: str):
    async def fn(ctx, args: dict, body: str) -> ToolResult:
        return await call(ctx, name, args, body)
    return fn


def _args(name: str, args: dict, body: str) -> dict:
    a = {k: v for k, v in (args or {}).items() if not str(k).startswith("_")}
    # our old argument names, as models used them with the built-in tools
    spec = TOOLS.get(name)
    params = spec.params if spec else {}
    if body and body.lstrip().startswith("{"):
        try:
            supplied = json.loads(body)
            if isinstance(supplied, dict):
                a = {**supplied, **a}
                body = ""
        except ValueError:
            pass
    for key, value in list(a.items()):
        if isinstance(value, str):
            kind = params.get(key, {}).get("type")
            if kind == "boolean" and value.lower() in ("true", "false"):
                a[key] = value.lower() == "true"
            elif kind in ("array", "object", "integer", "number"):
                try:
                    a[key] = json.loads(value)
                except ValueError:
                    pass
    if "ref" not in params and "target" not in a and a.get("ref"):
        a["target"] = a.pop("ref")
    if name == "browser_navigate" and not a.get("url") and (body or "").strip():
        a["url"] = body.strip()
    if name == "browser_press_key" and not a.get("key") and (a.get("keys") or body):
        a["key"] = str(a.pop("keys", "") or body).strip()
    if name == "browser_type" and "text" not in a and (body or "").strip():
        a["text"] = body.strip()
    if "ref" not in params:
        a.pop("ref", None)
    return a


def _sign_in(ctx, name: str, a: dict, text: str) -> None:
    """What was typed last on a page of the task's own site, kept when the next page comes: the look at the pages tries it as a sign-in on
    its copy of the site and drops it when it is none."""
    from . import pagewalk
    from .browser import is_local
    url = (PAGE_URL.search(text) or [None, ""])[1]
    at, words = _state.get("typed") or ("", [])
    if name in ("browser_fill_form", "browser_type"):
        new = [str(f.get("value") or "") for f in a.get("fields") or [] if isinstance(f, dict) and f.get("type") == "textbox"] or [str(a.get("text") or "")]
        words = [*words, *(w for w in new if w)][-2:]
        at = at or url
    if url and at and url != at and len(words) == 2 and is_local(at):
        pagewalk.door(ctx.root, at, {"#0": words[0], "#1": words[1]})
    _state["typed"] = (url, []) if url and url != at else (at or url, words)


async def call(ctx, name: str, args: dict, body: str = "") -> ToolResult:
    from .. import mcp_client
    from .browser import is_local
    key = _state["server"] or server_key()
    a = _args(name, args, body)
    if name == "browser_navigate":
        url = str(a.get("url") or "")
        if url and not re.match(r"[a-z]+://", url, re.I) and (ctx.root / url).is_file():
            a["url"] = (ctx.root / url).resolve().as_uri()  # a page of the working folder
        elif url and not is_local(url) and re.match(r"https?://", url, re.I):
            if msg := await _network_gate(ctx, {"tool": name, "url": url}):
                return ToolResult(False, msg)
    try:
        ok, text = await mcp_client.call(key, name, a)
    except Exception as e:  # noqa: BLE001 - the server is gone: the built-in browser takes over at once
        return await _to_builtin(ctx, name, a, body, str(e)[:200])
    if not ok and name == "browser_navigate" and str(a.get("url") or "").lower().startswith("file:"):
        # Playwright MCP blocks file: pages by default ("### Error ... file: URL is blocked"); the user's own page
        # opens in the built-in engine instead of failing the task (big test 2026-12-08, B1)
        return await _to_builtin(ctx, name, a, body, "it does not open file: pages")
    text = await _enrich(key, name, text or "")
    if ok:
        _sign_in(ctx, name, a, text)
    if not ok and re.search(r"Ref e?\d+ not found", text):
        text += ("\n[App note] That element is not on the page any more. If your last action deleted, removed or "
                 "closed it, that action WORKED - it is the expected result, not a bug. Call browser_snapshot for the "
                 "current refs.")
    if not ok and name == "browser_wait_for" and "Timeout" in text and a.get("text"):
        text += (f"\n[App note] '{a['text']}' did not appear. If your last action removed it, that is the expected "
                 f"result: check a removal with textGone=\"{a['text']}\".")
    data = {"tool": name, "engine": "playwright_mcp"}
    if ok and name == "browser_wait_for":
        condition = {k: a[k] for k in ("text", "textGone") if a.get(k)}
        if condition:
            if match := PAGE_URL.search(text):
                condition["page_url"] = match.group(1)
            data["assertions"] = [condition]
    return ToolResult(ok, text, data)


# Playwright MCP tool -> the built-in tool for the same thing (the fallback when the server stops answering)
TO_BUILTIN = {"browser_press_key": "browser_key", "browser_wait_for": "browser_wait",
              "browser_take_screenshot": "browser_screenshot", "browser_fill_form": "browser_form",
              "browser_console_messages": "browser_inspect", "browser_hover": "browser_click", "browser_navigate_back": "browser_navigate"}


def builtin_args(name: str, a: dict) -> dict:
    b = dict(a)
    if "target" in b:
        b["ref"] = b.pop("target")
    b.pop("element", None)
    if name == "browser_press_key":
        b = {"keys": b.get("key", "")}
    elif name == "browser_wait_for":
        b = {k2: b[k1] for k1, k2 in (("text", "text"), ("textGone", "gone")) if b.get(k1)} or \
            {"ms": int(float(b.get("time") or 1) * 1000)}
    elif name == "browser_hover":
        b["hover"] = True
    elif name == "browser_console_messages":
        b = {"what": "console"}
    elif name == "browser_navigate_back":
        b = {"url": "back"}
    return b


async def _to_builtin(ctx, name: str, a: dict, body: str, why: str) -> ToolResult:
    """Playwright MCP stopped answering: the built-in browser takes over for this call and the rest of the task."""
    _restore()
    bname = TO_BUILTIN.get(name, name)
    spec = TOOLS.get(bname)
    note = (f"[App note] Playwright MCP could not do this ({why}). The built-in browser took over for this and the "
            "next browser steps; its refs are its own - if a ref fails, take browser_snapshot first.")
    if not spec or name == "browser_batch":
        return ToolResult(False, note + f" Call {bname if spec else 'browser_navigate'} again.")
    try:
        res = await spec.fn(ctx, builtin_args(name, a), body)
    except Exception as e:  # noqa: BLE001
        return ToolResult(False, note + f"\nThe built-in browser failed too: {str(e)[:200]}")
    return ToolResult(res.ok, note + "\n" + res.output, {**(res.data or {}), "engine": "builtin"})


async def takeover(ctx, action: str, args: dict, why: str) -> ToolResult | None:
    """The built-in browser cannot run (no browser binary, launch failure, crashes): Playwright MCP takes over when
    it is connected, even with engine=builtin. None when it cannot."""
    from .. import mcp_client
    key = server_key()
    if not key:
        return None
    try:
        await mcp_client.ensure(key)
    except Exception:  # noqa: BLE001
        return None
    if not sync(force=True):
        return None
    name = {"key": "browser_press_key", "wait": "browser_wait_for", "screenshot": "browser_take_screenshot",
            "form": "browser_fill_form", "inspect": "browser_console_messages"}.get(action, f"browser_{action}")
    a = dict(args or {})
    if a.get("ref") and "target" not in a:
        a["target"] = a.pop("ref")
    if name == "browser_press_key":
        a = {"key": a.get("keys") or a.get("key") or ""}
    elif name == "browser_wait_for":
        a = {"text": a["text"]} if a.get("text") else {"textGone": a["gone"]} if a.get("gone") else \
            {"time": max(0.1, float(a.get("ms") or 1000) / 1000)}
    elif name == "browser_console_messages":
        a = {"level": "error"}
    note = (f"[App note] The built-in browser could not run ({why}). Playwright MCP took over for this and the next "
            "browser steps (its tools: browser_click target=..., browser_type, browser_press_key ...); refs come "
            "from its snapshot.")
    if name not in MCP_NAMES:
        return ToolResult(False, note + " Open the page again with browser_navigate.")
    res = await call(ctx, name, a, "")
    return ToolResult(res.ok, note + "\n" + res.output, res.data)


async def _enrich(key: str, name: str, text: str) -> str:
    from .. import mcp_client
    from .browser import AUTO_REQUEST
    # 1. the snapshot inline: the server only links the .yml file it wrote
    if m := SNAP_LINK.search(text):
        base = Path(mcp_client.server_dir(key) or ".")
        p = Path(m.group(1))
        p = p if p.is_absolute() else base / p
        try:
            snap = p.read_text(encoding="utf-8", errors="replace")
            if len(snap) > SNAP_MAX:
                snap = snap[:SNAP_MAX] + "\n... (cut: call browser_snapshot for the whole page)"
            text = text.replace(m.group(0), "```yaml\n" + snap.rstrip() + "\n```")
        except OSError:
            pass
    # 2. new console errors spelled out (the app's checks and the model both need the words, not a count)
    url = (PAGE_URL.search(text) or [None, ""])[1]
    if (m := CONSOLE_COUNT.search(text)) and name != "browser_console_messages":
        n = int(m.group(1))
        seen = _state["errors"].get(url, 0)
        if name == "browser_navigate":
            seen = 0  # a fresh load: its own errors count from zero
        if n > seen:
            try:
                ok, msgs = await mcp_client.call(key, "browser_console_messages", {"level": "error"})
            except Exception:  # noqa: BLE001
                ok, msgs = False, ""
            if ok and msgs:
                lines = [ln for ln in msgs.splitlines() if ln.startswith("[ERROR]") or re.match(r"\w*Error\b", ln)]
                new = [ln for ln in lines[-(n - seen):] if not AUTO_REQUEST.search(ln)]
                if new:
                    text += (f"\n[{len(new)} new console error/warning: " + " | ".join(x[:300] for x in new) + "]")
        _state["errors"][url] = n
    return text
