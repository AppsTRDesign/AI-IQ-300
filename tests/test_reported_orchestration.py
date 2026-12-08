from types import SimpleNamespace

import pytest

from app.agents import checks, tooling
from app.agents.stream_parser import parse_tool
from app.tools import pw_bridge
from app.tools.agent_tools import loose_json
from app.tools.registry import ToolResult, tool_schemas


def test_translate_pasted_report_keeps_paths_in_source():
    source = "Generated report.pdf and app.js.\nStart the server."
    assert checks.translation_request(source + "\n\nbunu türkçeye çevirsene") == (
        "bunu türkçeye çevirsene", source, True)
    assert not checks.translation_request("Bunu çevir ve sonuç.docx dosyasına kaydet")[2]


@pytest.mark.parametrize("label", ["Tarayıcıda dene", "Check in the browser", "Im Browser prüfen"])
def test_explicit_command_method_overrides_the_todo_label(label):
    run = SimpleNamespace(todos=[{"content": label, "check": "command", "status": "pending"}])
    assert tooling.asks_test(run, label, tooling.TEST_ASK)
    assert not tooling.asks_test(run, label, tooling.TEST_ASK, methods=("browser",))


def test_single_file_command_stays_valid_after_unrelated_changes(tmp_path):
    from app.agents.evidence import Evidence

    path = tmp_path / "app.js"
    path.write_text("const value = 1;", encoding="utf-8")
    evidence = Evidence()
    check = evidence.record("node --check app.js", True, "", 1, cwd=str(tmp_path))
    assert check and evidence.state_of(check, 2) == "PASSED"
    path.write_text("const different = 22;", encoding="utf-8")
    assert evidence.state_of(check, 2) == "STALE"


def test_browser_text_on_another_page_does_not_verify_the_item(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *args, **kwargs: None)
    run = SimpleNamespace(auto_ticked=0, todos=[{
        "content": "Verify total", "check": "browser", "status": "pending",
        "browser_url": "https://example.test/cart", "expected_text": "50",
    }])
    for url in ("https://example.test/other", "https://example.test/cart"):
        result = ToolResult(True, "", {"assertions": [{"text": "50", "page_url": url}]})
        tooling._auto_todo(run, "browser_wait", {}, result)
        assert (run.todos[0]["status"] == "completed") == url.endswith("/cart")


def test_same_named_same_size_attachment_keeps_both_versions(tmp_path):
    from app.main import _save_attachment

    original = tmp_path / "first" / "report.txt"
    replacement = tmp_path / "second" / "report.txt"
    for path, content in ((original, "old"), (replacement, "new")):
        path.parent.mkdir()
        path.write_text(content, encoding="utf-8")
    folder = tmp_path / "attachments"
    first = _save_attachment(original, folder)
    second = _save_attachment(replacement, folder)
    assert first != second
    assert first.read_text(encoding="utf-8") == "old"
    assert second.read_text(encoding="utf-8") == "new"
    assert _save_attachment(replacement, folder) == second


def test_live_memory_panel_reads_the_last_sent_snapshot(monkeypatch):
    from app import main
    from app.agents import workmem
    from app.agents.runstate import RUNS, Run

    monkeypatch.setattr(main, "_ledger_sid", lambda sid: {"id": sid})
    run = Run(id="panel-test", session={"id": "panel-session"})
    run.sent_workmem = "Contents of the current request"
    monkeypatch.setitem(RUNS, run.id, run)
    monkeypatch.setattr(workmem, "view", lambda *args: "A newer disk view")
    assert main.get_workmem("panel-session") == {
        "text": "Contents of the current request", "running": True, "sent": True,
    }


def test_report_body_cannot_become_a_todo_list():
    with pytest.raises(ValueError):
        loose_json("Tüm işler tamamlandı:\n\n### Oluşturulan dosyalar\n- index.php — arayüz")
    assert loose_json("- [x] Write index.php")[0]["status"] == "completed"


def test_completed_write_before_todo_and_project_relative_delivery(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **kw: None)
    run = SimpleNamespace(todos=[], written_names=set(), auto_ticked=0)
    for path in ("mini-site/index.php", "mini-site/css/style.css"):
        tooling._auto_todo(run, "write_file", {}, ToolResult(True, "", {"path": path}), 1)
    run.todos = [{"content": "Kaynak dosyalarını oluştur (index.php, css/style.css)", "status": "pending"}]
    tooling.reconcile_written(run, 2)
    assert run.todos[0]["verify"] == "verified"
    run.todos = [{"content": "Other", "paths": ["other/css/style.css"], "kind": "build", "status": "pending"}]
    tooling.reconcile_written(run, 2)
    assert run.todos[0]["status"] == "pending"


def test_server_proof_requires_responsive_port(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **kw: None)
    run = SimpleNamespace(todos=[{"kind": "run", "content": "WSL", "status": "in_progress"}], auto_ticked=0)
    for listening in (False, True):
        tooling._auto_todo(run, "start", {}, ToolResult(True, "", {"process_id": "123", "listening": listening}), 4)
        assert (run.todos[0].get("verify") == "verified") == listening


def test_tag_preserves_nested_json_and_lean_todo_schema():
    call = parse_tool('<tool name="todo" arguments="{"done":[2]}"></tool>')
    assert call.arguments == {"done": [2]}
    params = tool_schemas({"todo"}, lean=True)[0]["parameters"]
    assert "paths" in params["properties"]["items"]["items"]["properties"]


def test_mcp_dialog_boolean_follows_advertised_schema(monkeypatch):
    spec = SimpleNamespace(params={"accept": {"type": "boolean"}})
    monkeypatch.setitem(pw_bridge.TOOLS, "browser_handle_dialog", spec)
    assert pw_bridge._args("browser_handle_dialog", {"accept": "False"}, "") == {"accept": False}
    assert pw_bridge._args("browser_handle_dialog", {}, '{"accept": true}') == {"accept": True}


def test_wrong_project_root_cannot_satisfy_explicit_path(tmp_path):
    (tmp_path / "app.js").write_text("ok", encoding="utf-8")
    assert checks.in_named_folder("shop/ içinde index.html, app.js ve style.css kullan.") == [
        "shop/index.html", "shop/app.js", "shop/style.css"]
    assert not checks._on_disk(tmp_path, "shop/app.js")


def test_deleting_delivery_invalidates_its_todo(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **kw: None)
    run = SimpleNamespace(todos=[{"content": "Write app.js", "paths": ["app.js"], "status": "pending"}],
                          written_names={"app.js"}, auto_ticked=0)
    tooling.reconcile_written(run, 1)
    tooling._auto_todo(run, "delete_file", {"path": "app.js"}, ToolResult(True, "deleted"), 2)
    assert tooling.todo_states(run, 2)[0]["state"] != "completed"
    assert run.todos[0]["status"] != "completed"


@pytest.mark.asyncio
async def test_finish_task_only_stops_owned_temporary_processes(monkeypatch):
    from app.process_manager import ProcessManager
    manager = ProcessManager()
    stopped = []
    async def stop(pid):
        stopped.append(pid)
    monkeypatch.setattr(manager, "stop", stop)
    for pid, owner, lifetime in (("server", "one", "task"), ("keep", "one", "session"), ("other", "two", "task")):
        manager.procs[pid] = SimpleNamespace(id=pid, state="running", owner=owner, background=True, lifetime=lifetime)
    await manager.stop_owner("one", keep_session=True)
    assert stopped == ["server"]


def test_browser_todo_requires_the_declared_result(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **kw: None)
    run = SimpleNamespace(todos=[{"content": "Test cart", "kind": "test", "check": "browser",
                                  "expected_text": "50", "status": "in_progress"}], auto_ticked=0)
    for name, data in (("browser_click", {}), ("browser_click", {}), ("browser_wait", {"assertions": [{"text": "0"}]})):
        tooling._auto_todo(run, name, {}, ToolResult(True, "", data), 2)
    assert run.todos[0]["status"] == "in_progress"
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(True, "", {"assertions": [{"text": "50"}]}), 2)
    assert run.todos[0]["verify"] == "verified"
