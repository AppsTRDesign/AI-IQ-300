"""Skills and agents name only tools the app has, and carry both a Turkish and an English description
(scan 2026-12-09, YAPILACAKLAR 5. bölüm)."""
import re

from backend.app.agents import catalog
from backend.app.tools.registry import TOOLS

from backend.app.tools.pw_bridge import PLAYWRIGHT_NAMES  # the Playwright engine's own names (dual browser)

KNOWN = set(TOOLS) | set(PLAYWRIGHT_NAMES)


def _all():
    return {**{f"skill:{k}": v for k, v in catalog.skills().items()},
            **{f"agent:{k}": v for k, v in catalog.agents().items()}}


def test_listed_tools_exist():
    bad = {k: [t for t in v.get("tools") or [] if t not in KNOWN] for k, v in _all().items()}
    assert not {k: v for k, v in bad.items() if v}


def test_tool_calls_in_text_exist():
    """A `name(...)` / `name path=` written in a skill as a tool call is a real tool (MCP server tools excepted)."""
    call = re.compile(r"(?<![\w.])([a-z]+_[a-z_]+)\s+(?:path|query|action|url|source|shell)=")
    bad = {}
    for k, v in _all().items():
        names = {m for m in call.findall(v.get("prompt") or "") if m not in KNOWN}
        if names:
            bad[k] = sorted(names)
    assert not bad


def test_both_languages():
    missing = [k for k, v in catalog.skills().items() if not (v.get("description_tr") and v.get("description_en"))]
    assert not missing
