"""Playwright MCP as the agent's browser (user, 2026-12-06: "MCP has Playwright, why is it not used?").
Real server (npx @playwright/mcp) against a to-do page on a free port; skipped when npx / the package is missing.
Run: python -m pytest tests/test_pw_bridge.py"""
import asyncio
import http.server
import shutil
import threading
from types import SimpleNamespace

import pytest

PAGE = """<!doctype html><html><head><meta charset="utf-8"></head><body>
<input id=t placeholder="Yeni görev"><button id=add>Ekle</button><ul id=l></ul>
<script>
document.getElementById('add').onclick = () => {
  const li = document.createElement('li'); li.textContent = document.getElementById('t').value + ' ';
  const b = document.createElement('button'); b.textContent = 'Sil'; b.onclick = () => li.remove();
  li.append(b); document.getElementById('l').append(li);
  if (li.textContent.includes('hata')) document.querySelector(`li:has(text("${li.textContent}"))`);
};
</script></body></html>"""


def test_builtin_launch_failure_hands_over_to_mcp(monkeypatch, tmp_path):
    from app.tools import browser_tools, pw_bridge
    from app.tools.registry import ToolResult
    seen = {}

    async def broken():
        raise RuntimeError("Executable doesn't exist at C:/ms-playwright/chromium/chrome.exe")

    async def takeover(ctx, action, args, why):
        seen.update(action=action, args=args, why=why)
        return ToolResult(True, "[App note] Playwright MCP took over")
    monkeypatch.setattr(browser_tools.AGENT, "ensure", broken)
    monkeypatch.setattr(pw_bridge, "takeover", takeover)
    ctx = SimpleNamespace(root=tmp_path, mode="full", goal="")
    ctx.looked_at = ["http://127.0.0.1:9/"]  # the page this task was on
    r = asyncio.run(browser_tools.act(ctx, "click", {"ref": "e3"}))
    assert r.ok and seen["action"] == "click" and "Executable" in seen["why"]


@pytest.mark.real_ports
def test_playwright_mcp_is_the_browser(tmp_path, free_port):
    if not shutil.which("npx"):
        pytest.skip("npx not installed")
    from app import config, mcp_client
    from app.tools import pw_bridge
    from app.tools.registry import TOOLS
    from app.agents.tooling import _auto_todo

    (tmp_path / "index.html").write_text(PAGE, encoding="utf-8")
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(tmp_path), **k)  # noqa: E731
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", free_port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    old = config.load_settings().get("mcp_servers")
    config.save_settings({"mcp_servers": {"playwright": {"transport": "stdio", "command": "npx",
                                                          "args": ["-y", "@playwright/mcp@latest", "--headless"],
                                                          "enabled": True}}})
    ctx = SimpleNamespace(root=tmp_path, mode="full", goal="", lang="tr")
    run = type("R", (), {})()
    run.todos = []

    async def go():
        assert "browser_key" in TOOLS  # one registry: the built-in tools are there before the bridge
        await mcp_client.ensure("playwright")
        if not pw_bridge.sync():
            pytest.skip("Playwright MCP did not start: " + str(mcp_client.status().get("playwright", {}).get("error")))
        assert "browser_press_key" in TOOLS and "browser_key" not in TOOLS  # its own tools, ours out
        url = f"http://127.0.0.1:{free_port}/"
        nav = await TOOLS["browser_navigate"].fn(ctx, {"url": url}, "")
        assert nav.ok and 'textbox "Yeni görev"' in nav.output  # the snapshot inline, not a file link
        import re
        box = re.search(r'textbox "Yeni görev" \[ref=(e\d+)\]', nav.output).group(1)
        add = re.search(r'button "Ekle" \[ref=(e\d+)\]', nav.output).group(1)
        # our old argument name (ref) still works
        r = await TOOLS["browser_batch"].fn(ctx, {"steps": [{"tool": "browser_type", "ref": box, "text": "Süt al"},
                                                             {"tool": "browser_click", "target": add}]}, "")
        assert r.ok and "1. type: ok" in r.output and "2. click: ok" in r.output, r.output
        _auto_todo(run, "browser_batch", {}, r, 1)
        sil = re.search(r'button "Sil" \[ref=(e\d+)\]', r.output).group(1)
        r = await TOOLS["browser_click"].fn(ctx, {"target": sil}, "")
        assert r.ok
        gone = await TOOLS["browser_click"].fn(ctx, {"target": sil}, "")
        assert not gone.ok and "WORKED" in gone.output
        # a console error is spelled out (the server only counts it)
        snap = await TOOLS["browser_snapshot"].fn(ctx, {}, "")
        box = re.search(r'textbox "Yeni görev" \[ref=(e\d+)\]', snap.output).group(1)
        add = re.search(r'button "Ekle" \[ref=(e\d+)\]', snap.output).group(1)
        await TOOLS["browser_type"].fn(ctx, {"target": box, "text": "hata"}, "")
        r = await TOOLS["browser_click"].fn(ctx, {"target": add}, "")
        assert "new console error" in r.output and "is not a valid selector" in r.output, r.output
        chk = await TOOLS["browser_check"].fn(ctx, {"url": url}, "")
        assert chk.ok and "no console errors" in chk.output
        await mcp_client.call("playwright", "browser_close", {})
        # MCP dies mid-task: the built-in browser takes the same call at once
        await mcp_client.shutdown()

        async def dead(*a, **k):
            raise mcp_client.MCPError("server gone")
        orig = mcp_client.call
        mcp_client.call = dead
        try:
            r = await TOOLS["browser_snapshot"].fn(ctx, {}, "")
        finally:
            mcp_client.call = orig
        assert "built-in browser took over" in r.output, r.output
        assert "browser_key" in TOOLS and not pw_bridge.active(), r.output[:1500]

    try:
        asyncio.run(go())
    finally:
        try:
            asyncio.run(mcp_client.shutdown())
        except Exception:  # noqa: BLE001
            pass
        pw_bridge._restore()
        config.save_settings({"mcp_servers": old or {}})
        srv.shutdown()
    assert "browser_key" in TOOLS and "browser_press_key" not in TOOLS  # built-in back when the server is gone
