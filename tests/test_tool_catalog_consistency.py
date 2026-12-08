"""Every tool name the engine, the skills, the agents and the prompts refer to is a real tool (2026-12-08 audit).

A name that no longer exists is silently dropped from an offer (the model never gets the tool) or refused when the model
calls it; a registered tool in no group can never be offered at all."""
import re
from pathlib import Path

from backend.app import main  # noqa: F401  (registers every tool module)
from backend.app import policy
from backend.app.agents import checks, orchestrator, team
from backend.app.tools import browser_tools, registry
from backend.app.tools.pw_bridge import PLAYWRIGHT_NAMES
from backend.app.verification import engine

ROOT = Path(__file__).resolve().parents[1]
TOOLS = set(registry.TOOLS)
# + the browser engine's other names and the team-only tools (handled inside a team run, not in the registry)
KNOWN = TOOLS | PLAYWRIGHT_NAMES | {t["name"] for t in team.TEAM_TOOLS}


def test_core_and_groups_are_registered_and_cover_every_tool():
    offered = set(checks.CORE_TOOLS) | set(checks.GROUPED)
    assert offered - TOOLS == set()
    assert TOOLS - offered == set(), "a registered tool no group or core list offers"


def test_need_tools_names_every_group():
    # a group missing from need_tools' list can never be asked for (google was left out of it)
    from backend.app.tools.agent_tools import NEED_GROUPS
    assert set(NEED_GROUPS) == set(checks.GROUP_TOOLS)
    desc = registry.TOOLS["need_tools"].description
    assert [g for g in NEED_GROUPS if f"{g} (" not in desc] == []


def test_engine_sets_name_real_tools():
    assert set(orchestrator.SKILL_BASE) - TOOLS == set()
    for tool, companions in orchestrator.SKILL_COMPANIONS.items():
        assert {tool, *companions} - TOOLS == set(), tool
    assert set(registry.READ_ONLY) - KNOWN == set()
    assert set(browser_tools.BROWSER_TOOLS) - TOOLS == set()
    assert set(engine.BROWSER_TOOLS) - KNOWN == set()
    shell_like = {n for n in policy.READ_ONLY if re.fullmatch(r"[a-z_]+", n)}
    assert shell_like - KNOWN - {n for n in shell_like if "_" not in n} == set()


def _frontmatter_tools(text: str) -> list[str]:
    m = re.match(r"---\n(.*?)\n---", text.replace("\r\n", "\n"), re.S)
    if not m:
        return []
    t = re.search(r"^tools:\s*(.*(?:\n\s+-.*)*)", m.group(1), re.M)
    return re.findall(r"[a-z][\w-]*", t.group(1)) if t else []


def test_skill_and_agent_tool_lists_name_real_tools():
    bad = {}
    for folder in ("skills", "agents"):
        for f in (ROOT / folder).rglob("*.md"):
            unknown = [t for t in _frontmatter_tools(f.read_text(encoding="utf-8", errors="replace"))
                       if t not in KNOWN and not t.startswith("mcp")]
            if unknown:
                bad[f"{folder}/{f.name}"] = unknown
    assert bad == {}


def test_tool_call_examples_name_real_tools():
    """<tool name="x"> examples in the prompts, tool notes, skills and agents: a stale name teaches a dead call."""
    rx = re.compile(r'<tool name=\\?"([a-z_]+)\\?"')
    bad = set()
    files = list((ROOT / "backend" / "app").rglob("*.py")) + list((ROOT / "skills").rglob("*.md")) \
        + list((ROOT / "agents").rglob("*.md"))
    for f in files:
        if "tests" in f.parts:
            continue
        for name in rx.findall(f.read_text(encoding="utf-8", errors="replace")):
            if name not in KNOWN and name not in {"x", "name", "tool", "foo"}:
                bad.add(f"{f.relative_to(ROOT).as_posix()}: {name}")
    assert sorted(bad) == []
