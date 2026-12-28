"""Sections 3-6 of docs/DENETIM_2026-12-09: every tool a skill / agent text names is in its list, the capability map
names every browser tool and doc_template, remember lives in one place, empty MCP entries are shown as broken and
MCP servers that overlap a built-in tool get a routing note."""
import re

from app import mcp_client
from app.agents import catalog
from app.agents.checks import CORE_TOOLS, GROUP_TOOLS, SKILL_COMPANIONS, groups_of
from app.agents.orchestrator import SKILL_BASE
from app.agents.prompts import CAPABILITIES, CAPABILITIES_LEAN
from app.tools.pw_bridge import PLAYWRIGHT_NAMES
from app.tools.registry import TOOLS


def test_skill_and_agent_texts_match_their_tool_lists():
    bad = []
    for items in (catalog.skills(), catalog.agents()):
        for name, v in items.items():
            listed = set(v.get("tools") or [])
            if not listed or name in ("skill-maker", "agent-maker") or v.get("pack"):  # a pack's own words ("team") are no tool names
                continue
            assert not listed - set(TOOLS) - PLAYWRIGHT_NAMES, name
            # what the task really offers: the list, its companions, the base every skill keeps and the groups the text opens
            have = listed | SKILL_BASE | set().union(*(SKILL_COMPANIONS.get(t, set()) for t in listed)) \
                | set().union(*(GROUP_TOOLS[g] for g in groups_of(catalog.uses(v))))
            # a one-word name (places, google) is an ordinary word unless it stands in backticks, as in catalog.uses
            said = {t for t in TOOLS if t not in ("start", "process") and ("_" in t or f"`{t}" in v["prompt"]) and re.search(rf"(?<![\w/]){re.escape(t)}(?![\w])", v["prompt"])}
            if said - have:
                bad.append((name, sorted(said - have)))
    assert bad == []


def test_capability_map_names_browser_tools_and_doc_template():
    for t in ("browser_inspect", "browser_screenshot", "browser_scroll", "browser_tabs", "browser_wait", "doc_template"):
        assert t in CAPABILITIES, t
    assert "doc_template" in CAPABILITIES_LEAN


def test_remember_is_only_a_core_tool():
    assert "remember" in CORE_TOOLS
    assert not any("remember" in names for names in GROUP_TOOLS.values())


def test_tool_descriptions_say_what_they_do():
    assert "Undo" in TOOLS["delete_file"].description and "full access" in TOOLS["delete_file"].description
    assert len(TOOLS["stop"].description) > 120


def test_empty_mcp_entry_is_skipped_and_shown_broken(monkeypatch):
    cfg = {"mcp_servers": {"microsoft-learn": {}, "deepwiki": {"name": "DeepWiki", "transport": "http",
                                                               "url": "https://mcp.deepwiki.com/mcp"}}}
    monkeypatch.setattr(mcp_client, "load_settings", lambda: cfg)
    monkeypatch.setattr(mcp_client, "secret_parts", lambda k: {})
    assert set(mcp_client.servers_cfg()) == {"deepwiki"}
    from app import main
    monkeypatch.setattr(main, "load_settings", lambda: cfg)
    view = main._mcp_view()
    assert view["microsoft-learn"]["broken"] and view["microsoft-learn"]["error"]
    assert not view["deepwiki"].get("broken")


class _Srv:
    def __init__(self, cfg):
        self.ready = True
        self.cfg, self.alive, self.tools = cfg, True, []


def test_mcp_section_is_built_from_the_servers_own_descriptions(monkeypatch):
    # user decision 2026-12-09: nothing written per package; any added server describes itself
    jira = _Srv({"command": "npx", "args": ["-y", "some-new-mcp"], "_instructions": "Reads Jira tickets. Needs a key."})
    jira.tools = [{"name": "get_issue", "description": "Get one Jira issue by key. Returns JSON.",
                   "inputSchema": {"properties": {"key": {"type": "string"}}, "required": ["key"]}}]
    js = _Srv({"command": "npx", "args": ["x"]})
    js.tools = [{"name": f"t{i}", "description": f"Tool number {i}. Details."} for i in range(60)]
    monkeypatch.setattr(mcp_client, "_servers", {"jira": jira, "js": js})
    monkeypatch.setattr(mcp_client, "hidden_servers", lambda: set())
    sec = mcp_client.prompt_section("")
    assert "- jira: Reads Jira tickets." in sec and "Needs a key" not in sec
    assert "- jira/get_issue: Get one Jira issue by key" in sec and "key:string" in sec
    assert "- js/t59: Tool number 59." in sec  # past the 40 detailed ones: still its own description
    assert "fetch_url" not in sec and "deepwiki" not in sec  # no per-package text
