"""Round 2026-12-04: multi-block edits whose closing marker was left out, near-match edits that would duplicate a
function, JSON-object tool bodies, WSL /mnt paths, Claude-safe prompts, database names, native tools for every
first-party provider."""
import os
from pathlib import Path

import pytest

from app import policy
from app.agents.tooling import _json_body_args
from app.llm import families, router
from app.llm.providers import claude_safe
from app.tools import editing, wsl


def test_line_blocks_missing_replace_marker():
    body = ("<<<<<<< SEARCH\na = 1\n=======\na = 2\n"          # no >>>>>>> REPLACE here
            "<<<<<<< SEARCH\nb = 1\n=======\nb = 2\n>>>>>>> REPLACE\n")
    assert editing.parse_blocks(body) == [("a = 1", "a = 2"), ("b = 1", "b = 2")]


def test_line_blocks_last_marker_missing():
    body = "<<<<<<< SEARCH\nx = 1\n=======\nx = 3\n"
    assert editing.parse_blocks(body) == [("x = 1", "x = 3")]


def test_near_match_never_duplicates_a_function():
    text = "def a():\n    return 1\n\n\ndef b():\n    return 2\n"
    # an old text naming another function than the file region it resembles: refused, not "fuzzily" applied
    assert editing._near_unique(text, "def c():\n    return 2\n") is None
    assert editing._defs("def a():\n  pass\nconst f = () => 1\nclass K:\n") == {"a": 1, "f": 1, "K": 1}


def test_json_body_lifted_into_args():
    args, body = _json_body_args("wsl_env", {"action": "db"}, '{"name": "shop"}')
    assert args.get("name") == "shop" and args.get("action") == "db"
    # a body that is the tool's content (unknown keys) stays as it is
    args, body = _json_body_args("wsl_env", {"action": "sql"}, '{"rows": 1}')
    assert "rows" not in args and body == '{"rows": 1}'


@pytest.mark.skipif(os.name != "nt", reason="Windows path mapping")
def test_mnt_path_maps_to_drive(tmp_path):
    rel = "/mnt/" + str(tmp_path)[0].lower() + "/" + str(tmp_path)[3:].replace("\\", "/")
    assert policy.resolve_in(tmp_path, rel) == tmp_path.resolve()


@pytest.mark.skipif(os.name != "nt", reason="Windows path mapping")
def test_url_style_windows_path(tmp_path):
    rel = "/" + str(tmp_path).replace("\\", "/")
    assert policy.resolve_in(tmp_path, rel) == tmp_path.resolve()


def test_native_body_argument_becomes_the_body():
    from app.agents.tooling import _unwrap_args
    args, body = _unwrap_args("wsl_env", {"action": "run", "body": "php -v"}, "")
    assert body == "php -v" and "body" not in args and args["action"] == "run"


def test_db_name_cleaned_and_explained():
    assert wsl._ident(" `shop` ") == "shop"
    with pytest.raises(wsl.WslError, match="no database name"):
        wsl._ident("")
    with pytest.raises(wsl.WslError, match="letters, digits"):
        wsl._ident("my-shop")


def test_claude_safe_drops_thinking_instructions():
    s = claude_safe("Rules.\n(Think and reply in Turkish.)\nThink, write notes, to-do items and the reply ONLY in Turkish.")
    assert "Think" not in s and "(Reply in Turkish.)" in s and "Write notes, to-do items and the reply ONLY in Turkish" in s
    assert claude_safe("plain text") == "plain text"


def test_factory_keeps_its_eight_stages_when_the_list_is_retyped(monkeypatch, tmp_path):
    import asyncio
    import json
    from app.agents import factory, tooling
    from app.agents.runstate import Run
    from app.tools.registry import ToolContext
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = Run(id="r1", session={"id": "s1"})
    run.factory = True
    run.todos = factory.todos(lambda k, fb: fb)
    own = [{"content": f"{i}. own words {i}", "status": "completed" if i == 1 else "in_progress" if i == 2 else "pending"}
           for i in range(1, 9)]
    ctx = ToolContext("t", tmp_path, "full", asyncio.Event())
    assert asyncio.run(tooling._run_tool_once(run, ctx, "todo", {}, json.dumps(own))).ok
    assert len(run.todos) == 8 and run.todos[0]["content"].startswith("System architect")
    assert [t["status"] for t in run.todos[:3]] == ["completed", "in_progress", "pending"]


def test_first_party_providers_stream_native_tools():
    for p in ("anthropic", "openai", "gemini", "evren"):
        assert p in router._STREAMS_ARGS
    assert families.frontier("anthropic:claude-haiku-5-5") and families.frontier("openai:gpt-5")
    assert not families.frontier("nvidia:nvidia/nemotron-3-ultra-550b-a55b")


def test_extra_folders_are_usable_and_listed(tmp_path):
    import asyncio
    from fastapi.testclient import TestClient
    from app import environment, workspace
    from app.main import app
    from app.tools.registry import ToolContext, _path
    main_dir, other = tmp_path / "main", tmp_path / "other"
    main_dir.mkdir()
    other.mkdir()
    proj = workspace.create_project("Multi", str(main_dir))
    c = TestClient(app)
    r = c.put("/api/environment/folders", json={"project_id": proj["id"], "folders": [str(other), str(main_dir)]})
    assert r.status_code == 200 and [f["path"] for f in r.json()["folders"]] == [str(other.resolve())]
    env = c.get("/api/environment", params={"project_id": proj["id"]}).json()
    assert env["folders"][0]["name"] == "other"
    ctx = ToolContext("t", main_dir, "ask", asyncio.Event())
    ctx.project = proj
    assert _path(ctx, str(other / "x.txt")) == (other / "x.txt").resolve()
    with pytest.raises(PermissionError):
        _path(ctx, str(tmp_path / "elsewhere" / "y.txt"))
    assert c.put("/api/environment/folders", json={"project_id": proj["id"], "folders": [str(tmp_path / "nope")]}).status_code == 400
    c.delete(f"/api/projects/{proj['id']}")
    assert environment.extra_folders(f"p:{proj['id']}") == []


def test_new_project_goal_becomes_instructions(tmp_path):
    from fastapi.testclient import TestClient
    from app import workspace
    from app.main import app
    d = tmp_path / "proj"
    d.mkdir()
    p = TestClient(app).post("/api/projects", json={"name": "Speed", "path": str(d), "goal": "p95 under 200 ms"}).json()
    text = workspace.read_rules(p)
    assert text.startswith("# Speed") and "p95 under 200 ms" in text


def test_project_history_note_keeps_newest_first():
    from app import memory
    memory.log_event("histproj", "built the shop", "en")
    memory.log_event("histproj", "added login", "en")
    notes = [n for n in memory.notes_for("histproj") if n["scope"] == "project:histproj"]
    assert len(notes) == 1 and notes[0]["name"] == "Project history"
    lines = notes[0]["body"].splitlines()
    assert "added login" in lines[0] and "built the shop" in lines[1]
    memory.delete(notes[0]["id"])


@pytest.mark.skipif(os.name != "nt", reason="Git Bash paths on Windows")
def test_git_bash_paths_map_to_windows(tmp_path):
    import tempfile
    drive = str(tmp_path)[0].lower()
    rel = f"/{drive}/" + str(tmp_path)[3:].replace(chr(92), "/")
    assert policy.resolve_in(tmp_path, rel) == tmp_path.resolve()
    t = policy.resolve_in(tmp_path, "/tmp/x.txt", allow_outside=True)
    assert t == (Path(tempfile.gettempdir()) / "x.txt").resolve()


def test_linux_server_commands_are_not_run_in_git_bash():
    from app.tools.shell_tools import LINUX_SERVER_CMD
    for cmd in ("ls -la /var/www/aiiq", "apache2ctl -S", "service apache2 status", "tail /var/log/apache2/error.log"):
        assert LINUX_SERVER_CMD.search(cmd), cmd
    for cmd in ("php -l index.php", "ls /mnt/c/x", "npm run build", "curl http://localhost:8091/var/www"):
        assert not LINUX_SERVER_CMD.search(cmd), cmd


def _fake_sites(monkeypatch, stopped=False):
    st = {"db_password": "x", "sites": {"shop": {"port": 8093, "src": "/mnt/c/shop", "windows_path": "C:/shop"}}}
    if stopped:
        st["stopped"] = True
    monkeypatch.setattr(wsl, "windows", lambda: True)
    monkeypatch.setattr(wsl, "load", lambda: dict(st))
    monkeypatch.setattr(wsl, "save", lambda s: st.clear() or st.update(s))
    return st


@pytest.mark.parametrize("stopped,expect", [(False, 1), (True, 0)])
def test_wsl_watch_brings_sites_back_unless_stopped(monkeypatch, stopped, expect):
    """WSL stops its VM when the app restarts: the watch starts it again while sites are served (not when stopped)."""
    import asyncio
    _fake_sites(monkeypatch, stopped)
    calls = []

    async def ensure(distro=None):
        calls.append(1)
        return "Ubuntu"

    async def answers(port, timeout=1.5):
        return False
    real_sleep = asyncio.sleep

    async def sleep(s):
        if calls or s == 0.01:
            raise asyncio.CancelledError
        await real_sleep(0)
    monkeypatch.setattr(wsl, "ensure", ensure)
    monkeypatch.setattr(wsl, "answers", answers)
    monkeypatch.setattr(wsl.asyncio, "sleep", sleep)

    async def go():
        task = asyncio.ensure_future(wsl.watch(interval=0.01))
        try:
            await asyncio.wait_for(task, 2)
        except asyncio.CancelledError:
            pass
    asyncio.run(go())
    assert len(calls) == expect


def test_servers_api_lists_sites_and_checks_stop_name(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    _fake_sites(monkeypatch)

    async def answers(port, timeout=1.5):
        return port == 8093
    monkeypatch.setattr(wsl, "answers", answers)
    c = TestClient(app)
    r = c.get("/api/servers").json()
    assert r["sites"] == [{"name": "shop", "port": 8093, "url": "http://localhost:8093/", "path": "C:/shop", "up": True, "stopped": False}]
    assert c.post("/api/servers/sites/x;rm -rf/stop").status_code == 404
    assert c.post("/api/servers/sites/other/stop").status_code == 404


def test_wsl_services_stop_is_remembered(monkeypatch):
    import asyncio
    st = _fake_sites(monkeypatch)

    async def distros():
        return [{"name": "Ubuntu", "state": "Running"}]

    async def sh(script, distro=None, timeout=600, on_line=None):
        return 0, ""
    monkeypatch.setattr(wsl, "distros", distros)
    monkeypatch.setattr(wsl, "pick", lambda rows: "Ubuntu")
    monkeypatch.setattr(wsl, "sh", sh)
    monkeypatch.setattr(wsl, "keep_alive", lambda d: None)
    asyncio.run(wsl.services(False))
    assert st.get("stopped") is True
    asyncio.run(wsl.ensure())
    assert "stopped" not in st


def test_second_name_attribute_is_the_tools_own_argument():
    """<tool name="wsl_env" action="db" name="task_tracker">: the tool is wsl_env, not "task_tracker" (550B, live)."""
    from app.agents.stream_parser import parse_tool
    c = parse_tool('<tool name="wsl_env" action="db" name="task_tracker"></tool>')
    assert c.name == "wsl_env" and c.args == {"action": "db", "name": "task_tracker"}
    c = parse_tool('<tool name="wsl_env" action="sql" name="shop" query="SELECT 1; SELECT \'a\'"></tool>')
    assert c.name == "wsl_env" and c.args["name"] == "shop" and c.args["query"].startswith("SELECT 1")
    assert parse_tool('<tool name="read_file" path="a.txt"></tool>').args == {"path": "a.txt"}


@pytest.mark.skipif(os.name != "nt", reason="Windows path mapping")
def test_linux_paths_in_file_tools(monkeypatch, tmp_path):
    """/var/www/aiiq/<site>/x goes to the site's project folder; other Linux paths are refused with a hint."""
    proj = tmp_path / "shop"
    proj.mkdir()
    monkeypatch.setattr(wsl, "load", lambda: {"sites": {"shop": {"port": 8093, "copy": True, "windows_path": str(proj)}}})
    assert policy.resolve_in(tmp_path, "/var/www/aiiq/shop/test_db.php") == (proj / "test_db.php").resolve()
    with pytest.raises(PermissionError, match="Linux path"):
        policy.resolve_in(tmp_path, "/etc/apache2/sites-available/x.conf", allow_outside=True)


def test_copy_site_is_synced_before_a_visit(monkeypatch):
    import asyncio
    monkeypatch.setattr(wsl, "windows", lambda: True)
    monkeypatch.setattr(wsl, "load", lambda: {"db_password": "x", "sites": {
        "shop": {"port": 8093, "copy": True, "src": "/mnt/c/shop"}, "live": {"port": 8094, "src": "/mnt/c/live"}}})
    scripts = []

    async def ensure(distro=None):
        return "Ubuntu"

    async def sh(script, distro=None, timeout=600, on_line=None):
        scripts.append(script)
        return 0, ""
    monkeypatch.setattr(wsl, "ensure", ensure)
    monkeypatch.setattr(wsl, "sh", sh)
    assert asyncio.run(wsl.sync_copy(url="http://localhost:8093/login")) == "shop"
    assert "rsync -a --delete" in scripts[-1] and "/var/www/aiiq/shop" in scripts[-1]
    assert asyncio.run(wsl.sync_copy(url="http://localhost:8094/")) == ""  # served live: nothing to copy
    assert asyncio.run(wsl.sync_copy(url="http://localhost:5173/")) == ""
    assert len(scripts) == 1
