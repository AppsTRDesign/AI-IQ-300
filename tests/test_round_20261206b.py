"""Round 2026-12-06b: memory guard master switch and danger rule, retry words, document tasks, bare tool tags."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.agents.stream_parser import StreamSplitter  # noqa: E402
from app.agents.tooling import VERIFY_ASK, runnable_changed  # noqa: E402
from app.llm import memguard  # noqa: E402

GB = 1024 ** 3


def _feed(text: str, names=("hardware_info", "system_info", "write_file")) -> list:
    s = StreamSplitter(set(names))
    out = []
    for i in range(0, len(text), 4):
        out += s.feed(text[i:i + 4])
    return out + s.flush()


def test_bare_tool_tag_at_end_is_a_call():
    out = _feed("Donanım bilgilerini alıyorum.\n\n<hardware_info>")
    assert [k for k, _ in out if k == "tool"] == ["tool"]
    assert "<hardware_info>" not in "".join(v for k, v in out if k == "visible")


def test_tool_name_in_prose_stays_text():
    out = _feed("I use <hardware_info> tags often in text")
    assert not [k for k, _ in out if k == "tool"]


def test_retry_words_are_not_a_test_request():
    for text in ("tekrar dene", "yeniden dene", "bir daha dene", "tekrardan dene"):
        assert not VERIFY_ASK.search(text), text
    assert VERIFY_ASK.search("siteyi yap ve dene")
    assert VERIFY_ASK.search("test et")


def test_documents_are_not_runnable():
    assert not runnable_changed(["Donanim_Raporu.pdf", ".doc-sources/Donanim_Raporu.pdf.md", "a.docx", "b.png"])
    assert runnable_changed(["index.html"])
    assert runnable_changed(["app/main.py"])


def test_low_ram_with_big_model_is_not_danger():
    # 32 GB machine, 1.4 GB available (a 22 GB model loaded), 50 GB commit headroom: steady state, not critical
    assert not memguard.danger(32 * GB, int(1.4 * GB), 50 * GB)
    assert memguard.danger(32 * GB, int(1.4 * GB), int(0.5 * GB))  # commit limit almost reached
    assert memguard.danger(32 * GB, int(0.2 * GB), None)  # no commit info: almost no RAM at all
    assert not memguard.danger(32 * GB, int(1.4 * GB), None)


def test_guard_off_disables_everything(monkeypatch):
    monkeypatch.setattr(memguard, "guard_settings", lambda: {"enabled": False, "spare_core": True})
    memguard._CAPS["m"] = 8192
    memguard._PRESSURE["m"] = 1.0
    try:
        assert not memguard.active()
        assert memguard.cap("m") is None
        assert not memguard.pressure("m")
        assert memguard.num_thread() is None
        assert memguard.safe_window("http://127.0.0.1:9", "m", None) is None
    finally:
        memguard._CAPS.pop("m", None)
        memguard._PRESSURE.pop("m", None)


class _Run:
    def __init__(self, todos):
        self.todos = todos
        self.written_names = set()
        self.auto_ticked = 0


def _todos():
    return [{"content": "Bilgisayar donanım bilgilerini topla", "status": "in_progress"},
            {"content": "PDF donanım raporunu hazırla (make_doc)", "status": "pending"},
            {"content": "PDF dosyasını okuyup doğrula", "status": "pending"}]


def test_verified_pdf_closes_its_check_item(monkeypatch):
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run(_todos())
    tooling._auto_todo(run, "hardware_info", {}, ToolResult(True, "{}"), 0)
    assert run.todos[0]["status"] == "completed" and run.todos[0]["verify"] == "verified"
    # plan 1 (2026-12-09): the verdict is read from the verification data make_doc returns (PARTIAL counts as made);
    # the old "Verification: PASS" text is no longer in its output
    res = ToolResult(True, "generated donanim_raporu.pdf (48 KB)",
                     {"path": "donanim_raporu.pdf", "verification": {"status": "PARTIAL", "codes": ["HEADING_NOT_STYLED"]}})
    tooling._auto_todo(run, "make_doc", {"path": "donanim_raporu.pdf"}, res, 1)
    assert [t["status"] for t in run.todos] == ["completed", "completed", "completed"]
    assert all(t.get("verify") == "verified" for t in run.todos)
    assert {t["state"] for t in tooling.todo_states(run, 1)} == {"completed"}


def test_failed_pdf_verification_does_not_close_check_item(monkeypatch):
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run(_todos())
    res = ToolResult(True, "generated donanim_raporu.pdf. Verification: PARTIAL.", {"path": "donanim_raporu.pdf"})
    tooling._auto_todo(run, "make_doc", {"path": "donanim_raporu.pdf"}, res, 1)
    assert run.todos[2]["status"] == "pending"
    assert run.todos[1].get("verify") != "verified"


def test_clean_browser_actions_verify_the_browser_test_item(monkeypatch):
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run([{"content": "Uygulamayı localhost'ta çalıştır", "status": "completed"},
                {"content": "Tarayıcıda test et", "status": "in_progress"}])
    ok = "clicked e3 \"Ekle\" -> http://localhost:8000/\n\nTab t1 · Liste"
    tooling._auto_todo(run, "browser_click", {"ref": "e3"}, ToolResult(True, ok), 3)
    assert run.todos[1]["status"] == "in_progress"  # one click is not a test yet
    tooling._auto_todo(run, "browser_click", {"ref": "e4"}, ToolResult(True, ok), 3)
    assert run.todos[1]["status"] == "completed" and run.todos[1]["verify"] == "verified"


def test_browser_action_with_errors_proves_nothing(monkeypatch):
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run([{"content": "Tarayıcıda test et", "status": "in_progress"}])
    bad = "clicked e3 \"Ekle\"\n[1 new console error/warning: Uncaught TypeError: x is undefined]"
    for _ in range(3):
        tooling._auto_todo(run, "browser_click", {"ref": "e3"}, ToolResult(True, bad), 3)
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(False, "1. click: clicked \"Sil\"\nstopped: waited 15s"), 3)
    assert run.todos[0]["status"] == "in_progress" and "verify" not in run.todos[0]


def test_opening_a_page_is_not_an_interaction_test(monkeypatch):
    from app.agents import tooling
    from app.tools.registry import ToolResult
    run = _Run([])
    run.steps = [{"data": {"tool": "browser_navigate"}}]
    assert tooling.TEST_ASK.search("Localhost'ta çalıştır ve tarayıcıda test et")
    assert not tooling.TEST_ASK.search("tekrar dene")
    assert tooling.interactive_changed(["index.html", "script.js"])
    assert not tooling.interactive_changed(["index.html", "style.css"])
    assert not tooling.interacted(run)
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(True, "1. click: page content",
                       {"completed_actions": ["snapshot"]}), 3)
    assert not tooling.interacted(run)
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(True, "1. snapshot: ok\n2. wait: 1s"), 3)
    assert not tooling.interacted(run)  # only looking is no action
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(True, "1. type: typed \"Süt al\"\n2. click: clicked \"Ekle\""), 3)
    assert tooling.interacted(run)


def test_tested_app_closes_start_test_and_vague_build_items(monkeypatch):
    # EVREN's live list (2026-12-06): a vague "combine" item in progress blocked every proof; "test and fix" never closed
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run([{"content": "index.html dosyasını oluştur", "status": "completed"},
                {"content": "HTML, CSS ve JS dosyalarını birleştir", "status": "in_progress"},
                {"content": "Uygulamayı localhost'ta başlat", "status": "pending"},
                {"content": "Tarayıcıda test et ve hataları düzelt", "status": "pending"}])
    run.steps = []
    tooling._auto_todo(run, "start", {"command": "python -m http.server 8000"}, ToolResult(True, "started"), 3)
    assert run.todos[2]["status"] == "completed"
    assert run.todos[1]["status"] == "in_progress"  # a server start says nothing about it
    ok = "1. type: typed \"Süt al\"\n2. click: clicked \"Ekle\"\n3. click: clicked \"Sil\""
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(True, ok), 3)
    assert [t["status"] for t in run.todos] == ["completed", "in_progress", "completed", "completed"]
    assert run.todos[3]["verify"] == "verified" and run.todos[1].get("verify") != "verified"


def test_a_stale_ref_stop_does_not_wipe_clean_clicks(monkeypatch):
    # Nemotron 3.5 Super: type+click, then click+stop on a stale ref, then click: the item stayed "unverified"
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run([{"content": "Tarayıcıda test et (ekle, tamamla, sil)", "status": "completed"}])
    run.steps = []
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(True, "1. type: typed \"x\"\n2. click: clicked \"Ekle\""), 3)
    run.todos[0].pop("verify", None)
    tooling._auto_todo(run, "browser_batch", {}, ToolResult(
        False, "1. click: clicked \"Tamamla\"\nstopped: \"'x' sil\" is not on the page (it changed)"), 3)
    assert run.__dict__["browser_ok"] == 3
    tooling._auto_todo(run, "browser_click", {}, ToolResult(True, "clicked e7"), 3)
    assert run.todos[0]["verify"] == "verified"


def test_test_item_ticked_after_the_test_gets_the_browser_proof(monkeypatch):
    # Nemotron 550B: four clean batches with the list untouched, then all five items ticked together at the end
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run([{"content": "Dosyaları oluştur", "status": "in_progress"},
                {"content": "JavaScript işlevleri", "status": "pending"},
                {"content": "Localhost sunucusu başlat ve tarayıcıda test et", "status": "pending"}])
    run.steps = []
    for _ in range(2):
        tooling._auto_todo(run, "browser_batch", {}, ToolResult(True, "1. type: typed \"a\"\n2. click: clicked \"Ekle\""), 3)
    assert run.todos[2]["status"] == "pending"  # items 1-2 untouched: not ticked out of order
    for t in run.todos:
        t["status"] = "completed"  # the model's todo call
    tooling.browser_proof_on_tick(run)
    assert run.todos[2]["verify"] == "verified" and "verify" not in run.todos[0]


def test_files_tick_the_items_named_by_their_language(monkeypatch):
    # Nemotron 550B's list: none of these named a file, the model ticked nothing until the end
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run([{"content": "Proje klasörü ve dosyaları oluştur (index.html, style.css, app.js)", "status": "in_progress"},
                {"content": "HTML yapısı ve localStorage entegrasyonu", "status": "pending"},
                {"content": "CSS stilleri (modern, responsive)", "status": "pending"},
                {"content": "JavaScript işlevleri (ekle, tamamla, sil, kaydet)", "status": "pending"},
                {"content": "Localhost sunucusu başlat ve tarayıcıda test et", "status": "pending"}])
    run.steps = []
    for i, f in enumerate(("index.html", "style.css", "app.js")):
        tooling._auto_todo(run, "write_file", {"path": f}, ToolResult(True, f"wrote {f}", {"path": f}), i + 1)
    assert [t["status"] for t in run.todos] == ["completed"] * 4 + ["in_progress"]


def test_page_error_points_at_the_line_in_the_project(tmp_path):
    from app.agents.tooling import locate_page_error
    (tmp_path / "script.js").write_text("function del(text) {\n  const x = 1;\n"
                                        "  const li = document.querySelector(`li button:has(text(\"${text}\"))`);\n}\n",
                                        encoding="utf-8")
    (tmp_path / "other.js").write_text("document.querySelector('#a');\n", encoding="utf-8")
    out = ("clicked e4 \"Sil\"\n[1 new console error/warning: Uncaught SyntaxError: Failed to execute 'querySelector' "
           "on 'Document': 'li button:has(text(\"Test görevi 2\"))' is not a valid selector.]")
    note = locate_page_error(out, tmp_path)
    assert "script.js:3:" in note and "other.js" not in note
    assert locate_page_error("clicked e4 \"Sil\"", tmp_path) == ""


def test_a_plan_of_only_write_the_plan_is_refused():
    import asyncio
    from types import SimpleNamespace
    from app.tools.agent_tools import todo
    ctx = SimpleNamespace(lang="tr")
    r = asyncio.run(todo(ctx, {}, '[{"content": "Planı yaz", "status": "in_progress"}]'))
    assert not r.ok and "IS the plan" in r.output
    r = asyncio.run(todo(ctx, {}, '[{"content": "Planı yaz", "status": "completed"}, '
                                  '{"content": "index.html dosyasını yaz", "status": "in_progress"}]'))
    assert r.ok and [t["content"] for t in r.data["todos"]] == ["index.html dosyasını yaz"]
    r = asyncio.run(todo(ctx, {}, '[{"content": "Plan dosyasını oku", "status": "in_progress"}]'))
    assert r.ok  # a real step that mentions a plan stays


def test_item_six_is_not_ticked_while_four_and_five_are_untouched(monkeypatch):
    from app.agents import tooling
    from app.tools.registry import ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    run = _Run([{"content": "app.js yaz", "status": "in_progress"},
                {"content": "api.php yaz", "status": "pending"},
                {"content": "Sunucuyu başlat", "status": "pending"}])
    run.steps = []
    tooling._auto_todo(run, "start", {}, ToolResult(True, "started"), 1)
    assert run.todos[2]["status"] == "pending"


def test_threads_follow_server_default_unless_spare_core(monkeypatch):
    monkeypatch.setattr(memguard, "guard_settings", lambda: {"enabled": True})
    assert memguard.num_thread() is None  # the server's default (all physical cores), same runner as `ollama run`
    monkeypatch.setattr(memguard, "guard_settings", lambda: {"enabled": True, "spare_core": True})
    assert memguard.num_thread() == memguard.threads()
