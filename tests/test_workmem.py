"""Round 2026-12-05: the working memory every turn gets (real files, links, missing files / tables / keys, the plan),
memory notes per chat and per project, live event notes, the refusal that carries the real file, the frame proxy
and pausing a WSL site."""
import asyncio
import http.server
import threading
import urllib.request
from types import SimpleNamespace

import pytest

from app import memory
from app.agents import workmem


def _run(*steps, todos=None):
    return SimpleNamespace(steps=list(steps), todos=todos or [])


def _write_step(i, path):
    return {"id": f"s{i}", "status": "done", "data": {"tool": "write_file", "path": path, "args": {"path": path}}}


def test_working_memory_maps_files_and_flags_what_is_missing(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ARCHITECTURE.md").write_text("# Task app\n\nTables: users, tasks\n", encoding="utf-8")
    (tmp_path / "config.php").write_text("<?php\nfunction db() { return 1; }\n", encoding="utf-8")
    (tmp_path / "index.php").write_text(
        "<?php\nrequire_once __DIR__ . '/config.php';\ninclude 'includes/footer.php';\n"
        "$q = 'SELECT * FROM tasks JOIN comments';\necho __('app_name'); echo __('login');\n?>\n"
        "<link href=\"css/style.css\" rel=\"stylesheet\">\n", encoding="utf-8")
    (tmp_path / "database").mkdir()
    (tmp_path / "database" / "schema.sql").write_text("CREATE TABLE IF NOT EXISTS `tasks` (id int);\n", encoding="utf-8")
    (tmp_path / "lang").mkdir()
    (tmp_path / "lang" / "tr.php").write_text("<?php return ['app_name' => 'Görev'];\n", encoding="utf-8")
    files = ["docs/ARCHITECTURE.md", "config.php", "index.php", "database/schema.sql", "lang/tr.php"]
    text = workmem.view(_run(*[_write_step(i, f) for i, f in enumerate(files)]), tmp_path, "nochat")
    assert text.startswith(workmem.WORKMEM_TAG)
    assert "index.php" in text and "uses config.php" in text and "db()" in text
    assert "includes/footer.php (in index.php)" in text and "css/style.css" in text  # not on disk
    assert "comments (in index.php)" in text and "tasks (in" not in text.split("created in none of")[1].split("\n")[0]
    assert "login" in text.split("Translation keys")[1].split("\n")[0]
    assert "Plan (docs/ARCHITECTURE.md" in text and "Tables: users, tasks" in text


def test_working_memory_empty_without_files(tmp_path):
    assert workmem.view(_run(), tmp_path, "nochat") == ""


def test_working_memory_rides_on_the_last_message_only():
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "Tool results: ok"}]
    out = workmem.attach(msgs, "NOTE")
    assert out[-1]["content"].endswith("NOTE") and msgs[-1]["content"] == "Tool results: ok"  # stored list untouched
    assert workmem.attach([{"role": "assistant", "content": "x"}], "NOTE")[-1]["content"] == "x"


def test_every_chat_has_its_own_memory():
    a = memory.save("Site of chat A", "http://localhost:8090", "", "project", "chat:aaaaaaaaaaaa")
    g = memory.save("Reply in Turkish", "always Turkish", "", "user", "chat:aaaaaaaaaaaa")
    try:
        mine = {n["name"] for n in memory.notes_for(None, "aaaaaaaaaaaa")}
        other = {n["name"] for n in memory.notes_for(None, "bbbbbbbbbbbb")}
        assert {"Site of chat A", "Reply in Turkish"} <= mine
        assert "Site of chat A" not in other and "Reply in Turkish" not in other
        assert "Site of chat A" not in memory.prompt_block(None, session_id="bbbbbbbbbbbb")
    finally:
        memory.delete(a["id"])
        memory.delete(g["id"])


def test_remember_keeps_work_facts_in_the_chat(monkeypatch):
    from app import environment
    from app.tools import registry
    remember = registry.remember
    monkeypatch.setattr(environment, "auto_memory", lambda: True)
    ctx = SimpleNamespace(owner="cccccccccccc:run1", project=None, proposals=None, agent="", model="")
    r = asyncio.run(remember(ctx, {"name": "DB name", "type": "project"}, "gorev_takip on WSL MariaDB"))
    assert r.ok and r.data["scope"] == "chat:cccccccccccc"
    r2 = asyncio.run(remember(ctx, {"name": "Short answers", "type": "feedback"}, "always short answers"))
    assert r2.data["scope"] == "chat:cccccccccccc"
    for n in memory.all_notes():
        if n["name"] in ("DB name", "Short answers"):
            memory.delete(n["id"])


def test_events_are_noted_while_the_task_runs(monkeypatch):
    from app import environment
    monkeypatch.setattr(environment, "auto_memory", lambda: True)
    site = {"id": "w1", "status": "done", "data": {"tool": "wsl_env", "args": {"action": "site", "path": "C:/p/app"},
                                                     "output": '{"url": "http://localhost:8091/"}'}}
    db = {"id": "w2", "status": "done", "data": {"tool": "wsl_env", "args": {"action": "db", "name": "task_app"}}}
    run = _run(site, db, todos=[{"content": "Architect", "status": "completed"}, {"content": "Backend", "status": "pending"},
                                {"content": "Frontend", "status": "pending"}])
    assert workmem.note_events(run, "eeeeeeeeeeee", None, "en") == 3
    assert workmem.note_events(run, "eeeeeeeeeeee", None, "en") == 0  # each event once
    note = next(n for n in memory.notes_for(None, "eeeeeeeeeeee") if n["scope"] == "chat:eeeeeeeeeeee")
    assert note["name"] == "Chat history"
    assert "http://localhost:8091/" in note["body"] and "task_app" in note["body"] and "Architect" in note["body"]
    memory.delete(note["id"])


def test_placeholder_refusal_carries_the_real_file(tmp_path):
    from app.tools.file_tools import write_file
    from app.tools.registry import ToolContext
    (tmp_path / "main.php").write_text("<?php\necho 'real';\n", encoding="utf-8")
    ctx = ToolContext("r", tmp_path, "auto", asyncio.Event())
    stub = "[older step shortened: file body (1200 characters) is on disk, not repeated here - read_file it if needed]"
    # only the note for a file that exists: left as it is, not a failure (the 30B looped on the refusal)
    r = asyncio.run(write_file(ctx, {"path": "main.php"}, stub))
    assert r.ok and "left unchanged" in r.output and "echo 'real';" in (tmp_path / "main.php").read_text("utf-8")
    # real text with the note copied in: refused, with the real file and the matched line
    r = asyncio.run(write_file(ctx, {"path": "main.php"}, "<?php\n" + stub + "\necho 'x';\n"))
    assert not r.ok and "echo 'real';" in r.output and "older step shortened" in r.output.split(")")[0]
    r = asyncio.run(write_file(ctx, {"path": "new.php"}, stub))
    assert not r.ok and "does not exist yet" in r.output


@pytest.mark.parametrize("text", ['<input type="search" placeholder="Ürün ara">', "{unchanged}x",
                                  "<p>Bu alan değişmeden kalır (unchanged)</p>"])
def test_one_line_files_that_mention_note_words_are_written(tmp_path, text):
    from app.tools.file_tools import write_file
    from app.tools.registry import ToolContext
    ctx = ToolContext("r", tmp_path, "auto", asyncio.Event())
    assert asyncio.run(write_file(ctx, {"path": "partial.html"}, text)).ok


def test_edit_with_note_words_in_its_text_is_applied(tmp_path):
    from app.tools.file_tools import edit_file
    from app.tools.registry import ToolContext
    (tmp_path / "tr.php").write_text("<?php\nreturn [\n    'search' => 'Ara',\n];\n", encoding="utf-8")
    ctx = ToolContext("r", tmp_path, "auto", asyncio.Event())
    r = asyncio.run(edit_file(ctx, {"path": "tr.php", "old": "    'search' => 'Ara',",
                                    "new": "    'search' => 'Ara',\n    'placeholder' => 'Ürün ara (unchanged)',"}, ""))
    assert r.ok, r.output


def test_large_file_outline():
    from app.tools.registry import file_outline
    text = "\n".join(["x = 1"] * 50 + ["function save_task($t) {", "}"] + ["y"] * 10 + ["class Repo {"])
    out = file_outline(text, "a.php")
    assert "51: function save_task($t) {" in out and "63: class Repo {" in out


def test_frame_proxy_drops_frame_blocking_headers():
    from app import frame_proxy

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            if self.path == "/":
                self.send_response(302)
                self.send_header("Location", f"http://localhost:{self.server.server_port}/login")
                self.end_headers()
                return
            body = b"login page"
            self.send_response(200)
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("Content-Security-Policy", "frame-ancestors 'self'; default-src 'self'")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        port = srv.server_port
        url = frame_proxy.frame_url(f"http://localhost:{port}/login", set())
        assert url.startswith("http://localhost:") and f":{port}/" not in url
        with urllib.request.urlopen(url, timeout=5) as r:
            assert r.read() == b"login page"
            assert r.headers.get("X-Frame-Options") is None
            assert "frame-ancestors" not in (r.headers.get("Content-Security-Policy") or "")
        base = url.rsplit("/login", 1)[0]
        with urllib.request.urlopen(base + "/", timeout=5) as r:  # the redirect stays on the proxy
            assert r.geturl().startswith(base) and r.read() == b"login page"
    finally:
        srv.shutdown()
        frame_proxy.shutdown()


def test_site_stop_is_a_pause(monkeypatch):
    from app.tools import wsl
    state = {"sites": {"shop": {"port": 8095, "windows_path": "C:/x"}}}
    calls = []
    monkeypatch.setattr(wsl, "load", lambda: state)
    monkeypatch.setattr(wsl, "save", lambda st: calls.append("save"))

    async def ensure():
        return "Ubuntu"

    async def sh(cmd, distro=None, **k):
        calls.append(cmd)
        return 0, ""

    async def site_up(name, s, distro):
        calls.append(f"up {name}")
        return 0, ""
    monkeypatch.setattr(wsl, "ensure", ensure)
    monkeypatch.setattr(wsl, "sh", sh)
    monkeypatch.setattr(wsl, "site_up", site_up)
    asyncio.run(wsl.site_stop("shop"))
    assert state["sites"]["shop"]["stopped"] is True and "shop" in state["sites"]  # the record stays
    assert any("a2dissite aiiq-shop" in c for c in calls if isinstance(c, str))
    r = asyncio.run(wsl.site_start("shop"))
    assert "stopped" not in state["sites"]["shop"] and "up shop" in calls and r["started"] == "shop"
    with pytest.raises(wsl.WslError):
        asyncio.run(wsl.site_stop("nope"))
