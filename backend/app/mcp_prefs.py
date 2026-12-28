"""app_settings: the user's own choices in AI IQ 300, for whoever works with its tools (2026-12-20: a program that connects
over MCP knew nothing of them and worked by its own defaults).

Only what changes how a task should be done, each value named here one by one. Nothing is ever copied from the settings
as a whole, so a key, a token, a password or the secret internet address cannot come along with a new setting."""
from __future__ import annotations

import time
from pathlib import Path

from .config import load_settings, redact, ui_lang

RULES_MAX = 6000
ACCESS = {"read": "reading only: files and settings cannot be changed, commands cannot be run",
          "auto": "working: files in the workspace and commands; risky commands are refused",
          "full": "full: files and commands on the whole computer"}


def _language() -> str:
    from .agents.checks import LANG_NAMES
    return LANG_NAMES.get(ui_lang(), ui_lang())


def rules() -> str:
    return redact(str(load_settings().get("rules") or "").strip())


def hint() -> str:
    """The part every connected program gets with its first answer, without calling anything."""
    r = rules()
    return (f"\nThe user's settings: language {_language()} - write to the user, and name files, documents and cards, in it unless "
            "they use another one. " + (f"Their standing rules, which apply to every task:\n{r[:1500]}\n" if r else "")
            + "app_settings has the rest (models, agents, services, limits): read it once before larger work and go by it.")


def text(access: str = "", folder: Path | None = None) -> str:
    from . import external_agents, mcp_client
    from .llm import router
    from .tools import services, web
    from .voice import cloud
    s = load_settings()
    get = lambda k: s.get(k) or {}  # noqa: E731
    out = [f"Language: {_language()}. Write to the user, and name files, documents and cards, in it unless they use another one.",
           f"Date and time here: {time.strftime('%Y-%m-%d %H:%M %z')}"]
    if access:
        out.append(f"Access of this connection: {ACCESS.get(access, access)}")
    if folder:
        out.append(f"Working folder: {folder}")
        from . import places
        out.append("Commands (run, start) work on: " + places.line(places.of("s:mcp-server")))
    if r := rules():
        out.append(f"The user's standing rules (they apply to every task):\n{r[:RULES_MAX]}")
    out.append("\nModels")
    if s.get("active_model"):
        out.append(f"- the user's main model in the app: {s['active_model']}")
    if s.get("vision_model"):
        out.append(f"- for pictures: {s['vision_model']}")
    pool, mm = router.pool(), get("multi_model")
    out.append("- model pool: " + ("; ".join(e["model"] + (f" ({', '.join(e['tags'])})" if e["tags"] else "") for e in pool)
                                   + (". The user prefers the fast ones" if mm.get("prefer_fast") else "") if pool else "off or empty"))
    agents = external_agents.enabled()
    cfg = get("external_agents")
    out.append("- coding agents: " + (", ".join(
        external_agents.NAMES[a] + f" ({', '.join(x for x in ((cfg.get(a) or {}).get('model'), (cfg.get(a) or {}).get('effort')) if x) or 'its default'})"
        for a in agents) if agents else "none switched on"))
    out.append("\nServices set up by the user")
    engines = [n for n, _ in web.api_engines("settings")]
    off = get("search").get("disabled") or []
    out.append("- web search: " + (", ".join(engines) + ", then " if engines else "") + "the free engines"
               + (f"; switched off: {', '.join(off)}" if off else ""))
    for kind, name in (("image", "images"), ("video", "AI video"), ("stock", "photos"), ("voice", "cloud voices")):
        try:
            on = sorted(cloud.active()) if kind == "voice" else services.usable(kind)
        except KeyError:
            continue
        out.append(f"- {name}: " + (", ".join(on) if on else "none switched on" if kind == "voice" or services._disabled(kind) else "the free ones"))
    from . import social
    if accounts := social.note():
        out.append("- " + accounts)
    voice = get("voice")
    from .voice.render import usable
    if d := {k: v for k, v in (voice.get("defaults") or {}).items() if v and usable(v)}:  # not a removed or switched-off one
        out.append("- voices for speech: " + ", ".join(f"{k} = {v}" for k, v in d.items())
                   + (f", speed {voice['rate']}" if voice.get("rate") not in (None, 1, 1.0) else ""))
    on = [k for k, v in mcp_client.status().items() if v.get("enabled")]
    out.append("- other MCP servers (tool mcp): " + (", ".join(on) if on else "none"))
    agent, br = get("agent"), get("browser")
    out.append("\nHow tasks run")
    out.append(f"- a command is stopped after {agent.get('command_timeout', 300)} s (longer work: start, or run with a longer timeout)")
    out.append("- browser window: " + ("shown for the user's own pages and forms, hidden for web research" if br.get("visible", True)
                                       and br.get("channel") != "fast" else "always hidden"))
    out.append("\nKeys, tokens, passwords and private addresses are never shown here. The user changes settings in the app.")
    return redact("\n".join(out))
