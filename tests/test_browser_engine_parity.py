"""Both browser engines look the same to the rest of the app (user, 2026-12-06: "the tools send the models the wrong
way"; each engine is the other's fallback). No browser is started here: the bridge is switched on by hand."""


def _fake_bridge(monkeypatch, names=("browser_navigate", "browser_click", "browser_press_key", "browser_batch")):
    from app.agents import checks
    from app.tools import pw_bridge
    monkeypatch.setitem(pw_bridge._state, "server", "playwright")
    monkeypatch.setattr(pw_bridge, "MCP_NAMES", set(names))
    monkeypatch.setitem(checks.GROUP_TOOLS, "browser", set(names))


def test_tools_package_loads_registry_first():
    # importing shell_tools first used to stop on a circular import and build a second TOOLS without the browser
    import app.tools.shell_tools as st
    from app.tools.registry import TOOLS
    assert st.tool and "browser_key" in TOOLS and "run" in TOOLS


def test_is_browser_tool_covers_both_engines():
    from app.tools.browser_tools import is_browser_tool
    assert is_browser_tool("browser_key") and is_browser_tool("browser_press_key")
    assert is_browser_tool("browser_wait_for") and not is_browser_tool("browser_check")
    assert not is_browser_tool("web_screenshot") and not is_browser_tool(None)


def test_guide_names_the_tools_of_the_engine_in_use(monkeypatch):
    from app.agents import prompting
    assert "browser_key" in prompting.browser_guide(False)  # built-in engine
    _fake_bridge(monkeypatch)
    full, lean = prompting.browser_guide(False), prompting.browser_guide(True)
    for g in (full, lean):
        assert "browser_press_key" in g and "target=" in g
        assert "browser_key " not in g and "browser_handoff" not in g and "browser_find" not in g


def test_team_members_get_the_engine_s_browser_tools(monkeypatch):
    from app.agents import team
    from app.tools.registry import TOOLS, ToolSpec
    spec = ToolSpec("browser_press_key", "", "", None, {}, None, ())
    monkeypatch.setitem(TOOLS, "browser_press_key", spec)
    _fake_bridge(monkeypatch)
    got = team.member_tools()
    assert "browser_press_key" in got and "browser_key" not in got and "read_file" in got


def test_deleted_element_is_not_a_failed_browser_step():
    from app.verification import browser_verify
    r = browser_verify.verify("browser_click", False, "Error: Ref e7 not found\n[App note] That element is not on the "
                                                     "page any more. If your last action deleted it, that action "
                                                     "WORKED - it is the expected result")
    assert not r.findings
    r = browser_verify.verify("browser_click", False, "Error: Timeout 5000ms exceeded")
    assert r.findings and r.findings[0].code == "BROWSER_FAILED"


def test_mcp_steps_are_browser_steps(monkeypatch):
    from app.agents import tooling
    assert (tooling.TOOL_TITLES.get("browser_press_key") or
            ("browser" if tooling.is_browser_tool("browser_press_key") else "x")) == "browser"


def test_a_built_page_is_known_by_its_file_kind():
    # "make me a shop site" with no "test" word: the answer still waits until a page was opened (orchestrator)
    from app.agents.tooling import page_changed
    assert page_changed(["shop/index.php", "shop/app.js"]) and page_changed(["src/App.jsx"])
    assert not page_changed(["report.pdf", "data.py", "style.css"])
    assert not page_changed(["node_modules/x/index.html", "a.doc-sources/x.html"])
