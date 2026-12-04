"""Environment panel: memory list (edit / delete / dates), per-project variables (masked secrets, given to run and to
WSL), auto-memory switch, the draft prompt."""
import asyncio

import pytest
from fastapi.testclient import TestClient

from app import config, environment, workspace
from app.main import app
from app.tools.registry import TOOLS, ToolContext


def get_tool(name):
    return TOOLS[name]


@pytest.fixture()
def proj(tmp_path):
    p = workspace.create_project("EnvTest", str(tmp_path))
    yield p
    config.save_settings({"rules": "", "agent": {"auto_memory": True}})


def _remember(proj, rule, scope="project"):
    ctx = ToolContext("t", __import__("pathlib").Path(proj["path"]), "full", asyncio.Event())
    ctx.project = proj
    return asyncio.run(get_tool("remember").fn(ctx, {"rule": rule, "scope": scope}, ""))


def test_memory_list_dates_edit_delete(proj):
    assert _remember(proj, "Always use Tailwind").ok
    assert _remember(proj, "Answer in English", "global").ok
    items = environment.memory_items(proj)
    by = {i["text"]: i for i in items}
    assert by["Always use Tailwind"]["scope"] == "project" and by["Always use Tailwind"]["ts"]
    assert by["Answer in English"]["scope"] == "global" and by["Answer in English"]["auto"]
    environment.edit_memory(proj, "project", "Always use Tailwind", "Always use Tailwind 4")
    text = workspace.read_rules(proj)
    assert "- Always use Tailwind 4" in text and text.startswith("#")  # heading kept
    assert environment.memory_items(proj)[0]["ts"]  # the date follows the edit
    environment.edit_memory(proj, "global", "Answer in English", None)
    assert "English" not in (config.load_settings().get("rules") or "")
    with pytest.raises(KeyError):
        environment.edit_memory(proj, "project", "not there", None)


def test_auto_memory_off_saves_nothing(proj):
    config.save_settings({"agent": {"auto_memory": False}})
    r = _remember(proj, "Use tabs")
    assert not r.ok and "off" in r.output
    assert "tabs" not in workspace.read_rules(proj)


def test_env_vars_masked_and_kept(proj):
    key = environment.owner_key(proj, None)
    environment.set_env(key, [{"key": "DATABASE_URL", "value": "mysql://x"}, {"key": "API_KEY", "value": "s3cret"}])
    view = {v["key"]: v for v in environment.masked(environment.get_env(key))}
    assert view["API_KEY"]["value"] == "" and view["API_KEY"]["secret"] and view["API_KEY"]["set"]
    assert view["DATABASE_URL"]["value"] == "mysql://x"
    # a masked secret sent back as None keeps its value
    environment.set_env(key, [{"key": "DATABASE_URL", "value": "mysql://y"}, {"key": "API_KEY", "value": None}])
    assert environment.get_env(key) == {"DATABASE_URL": "mysql://y", "API_KEY": "s3cret"}
    for bad in ("1X", "PATH", "A-B"):
        with pytest.raises(ValueError):
            environment.set_env(key, [{"key": bad, "value": "v"}])
    assert "export API_KEY='s3cret'" in environment.wsl_exports({"API_KEY": "s3cret"})
    assert environment.wsl_exports({"A": "it's"}) == "export A='it'\\''s'\n"


def test_run_tool_gets_project_env(proj):
    environment.set_env(environment.owner_key(proj, None), [{"key": "AIIQ_ENV_PROBE", "value": "hello42"}])
    ctx = ToolContext("t", __import__("pathlib").Path(proj["path"]), "full", asyncio.Event())
    ctx.project = proj
    cmd = "python -c \"import os; print(os.environ['AIIQ_ENV_PROBE'])\""
    r = asyncio.run(get_tool("run").fn(ctx, {}, cmd))
    assert "hello42" in r.output


def test_api_roundtrip(proj):
    c = TestClient(app)
    r = c.get("/api/environment", params={"project_id": proj["id"]}).json()
    assert r["project"]["id"] == proj["id"] and r["env_scope"] == "project" and r["rules"] is not None
    assert c.put("/api/environment/env", json={"project_id": proj["id"], "items": [{"key": "bad-name", "value": "1"}]}).status_code == 400
    assert c.put("/api/environment/auto_memory", json={"on": False}).json() == {"auto_memory": False}
    assert c.get("/api/environment").json()["auto_memory"] is False
    c.put("/api/environment/global_rules", json={"text": "- Be brief"})
    mem = c.post("/api/environment/memory", json={"project_id": proj["id"], "scope": "global", "old": "Be brief",
                                                 "new": "Be very brief"}).json()["memory"]
    assert any(m["text"] == "Be very brief" for m in mem)
    assert c.post("/api/environment/memory", json={"scope": "global", "old": "nope"}).status_code == 404


def test_draft_prompt_uses_folder_facts(tmp_path):
    (tmp_path / "package.json").write_text('{"scripts": {"dev": "vite"}}', encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.jsx").write_text("x", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    msgs = environment.draft_messages(tmp_path, "tr", "- keep this")
    assert "Turkish" in msgs[0]["content"] and "Proje kuralları" in msgs[0]["content"]
    u = msgs[1]["content"]
    assert '"dev": "vite"' in u and "src/  main.jsx" in u and "node_modules" not in u and "keep this" in u
    assert environment.clean_draft("<think>x</think>```markdown\n# T\n- a\n```") == "# T\n- a"
