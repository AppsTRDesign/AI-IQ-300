"""P2 of docs/DENETIM_2026-12-09: software_info is short with query= for details, need_tools files, the Playwright
scroll alias keeps the amount / element, skill lists name only real tools."""
import json

from app.agents import catalog
from app.tools import pw_bridge, sysinfo
from app.tools.registry import TOOLS


def test_software_info_summary_and_query(monkeypatch):
    monkeypatch.setattr(sysinfo, "_python_packages", lambda: ["fpdf2 2.9.0", "pypdf 7.1.1", "httpx 0.28"])
    monkeypatch.setattr(sysinfo, "_cached", lambda key, ttl, fn: fn())
    short = json.loads(sysinfo.report("software"))["software"]
    assert short["python_packages"]["count"] == 3 and "query=" in short["python_packages"]["note"]
    assert "counts" in short
    hit = json.loads(sysinfo.report("software", None, "pdf"))["software"]["python_packages"]
    assert hit["matching"] == ["fpdf2 2.9.0", "pypdf 7.1.1"]


def test_software_info_has_query_argument():
    assert "query" in TOOLS["software_info"].params


def test_scroll_alias_keeps_amount_and_element(monkeypatch):
    monkeypatch.setattr(pw_bridge, "active", lambda: True)
    monkeypatch.setattr(pw_bridge, "MCP_NAMES", {"browser_press_key", "browser_hover"})
    assert pw_bridge.alias("browser_scroll", {"direction": "down"}, "")[1] == {"key": "PageDown"}
    assert pw_bridge.alias("browser_scroll", {"direction": "down", "amount": 10}, "")[1] == {"key": "End"}
    assert pw_bridge.alias("browser_scroll", {"direction": "up", "amount": 9}, "")[1] == {"key": "Home"}
    assert pw_bridge.alias("browser_scroll", {"direction": "left"}, "")[1] == {"key": "ArrowLeft"}
    name, args, _ = pw_bridge.alias("browser_scroll", {"ref": "e12"}, "")
    assert name == "browser_hover" and args["ref"] == "e12"


def test_docs_skill_lists_real_tools_and_no_triggers():
    docs = catalog.skills()["docs"]
    assert {"hardware_info", "software_info", "make_doc"} <= set(docs["tools"])
    assert not docs.get("triggers")
    assert set(docs["tools"]) <= set(TOOLS)
