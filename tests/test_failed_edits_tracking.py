"""Failed edits that were never applied stay visible until the file really changes (night run 2026-12-08)."""
import asyncio
from types import SimpleNamespace

from backend.app.agents.tooling import track_failed_edit
from backend.app.tools import file_tools
from backend.app.tools.registry import ToolResult

SRC = '''def discounted(p, percent):
    return round(p.unit_price * (1 - percent / 100), 2)


def with_tax(p, rate=0.20):
    return round(p.price * (1 + rate), 2)
'''


def test_left_over_points_at_the_line_that_still_has_the_old_name():
    pairs = [("    return round(p.price * (1 - percent / 100), 2)",
              "    return round(p.unit_price * (1 - percent / 100), 2)")]
    note = file_tools._left_over(pairs, SRC)
    assert "price" in note and "6: return round(p.price * (1 + rate), 2)" in note
    assert "2:" not in note


def test_left_over_is_empty_when_nothing_old_remains():
    assert file_tools._left_over([("a.price", "a.unit_price")], "x = a.unit_price\n") == ""


def test_a_failed_edit_is_tracked_until_a_later_write_succeeds():
    run = SimpleNamespace(failed_edits={})
    track_failed_edit(run, "edit_file", {"path": "shop/pricing.py"},
                      ToolResult(False, "The snippet was not found in the file.\nmore"))
    assert run.failed_edits == {"shop/pricing.py": "The snippet was not found in the file."}
    track_failed_edit(run, "read_file", {"path": "shop/pricing.py"}, ToolResult(True, "x"))
    assert "shop/pricing.py" in run.failed_edits
    track_failed_edit(run, "write_file", {"path": "shop/pricing.py"}, ToolResult(True, "updated", {"path": "shop/pricing.py"}))
    assert run.failed_edits == {}


def test_a_stray_copy_under_another_folder_does_not_reopen_a_done_item(monkeypatch):
    from backend.app.agents import tooling
    monkeypatch.setattr(tooling, "_emit", lambda *a, **kw: None)
    run = SimpleNamespace(todos=[{"content": "index.html dosyasını oluştur", "status": "pending"}],
                          written_names={"todo/index.html"}, auto_ticked=0)
    tooling.reconcile_written(run, 3)
    assert run.todos[0]["status"] == "completed" and run.todos[0]["proof_paths"] == ["todo/index.html"]
    run.written_names.add("index.html")  # the same name written again at the root
    tooling.reconcile_written(run, 6)
    assert run.todos[0]["status"] == "completed" and run.todos[0]["verify"] == "verified"


def test_a_noop_with_old_names_left_counts_as_not_applied(tmp_path):
    (tmp_path / "pricing.py").write_text(SRC, encoding="utf-8")
    ctx = SimpleNamespace(root=tmp_path, files_changed=[], mode="full", read_seen={}, started=0)
    res = asyncio.run(file_tools._edit_file(ctx, {
        "path": "pricing.py", "old": "    return round(p.price * (1 - percent / 100), 2)",
        "new": "    return round(p.unit_price * (1 - percent / 100), 2)"}, ""))
    run = SimpleNamespace(failed_edits={})
    track_failed_edit(run, "edit_file", {"path": "pricing.py"}, res)
    assert res.data["noop"] and res.data["left_over"]
    assert "6: return round(p.price" in res.output and "pricing.py" in run.failed_edits
