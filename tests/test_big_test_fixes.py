"""Fixes from the big test of 2026-12-08 (docs/BUYUK_TEST_2026-12-08.md, plan P1-P9).
Run: python -m pytest tests/test_big_test_fixes.py"""
import asyncio
from pathlib import Path
from types import SimpleNamespace

from app.tools import registry  # noqa: F401  (loads the tools in the app's order)
from app import mcp_client
from app.tools import agent_tools, pw_bridge
from app.tools.registry import ToolResult
from app.agents import trace


# ---------------------------------------------------------------- P1 Playwright MCP (B17, B2, B1)
def _bridge(monkeypatch, calls):
    monkeypatch.setitem(pw_bridge._state, "server", "playwright")
    monkeypatch.setattr(pw_bridge, "MCP_NAMES", {"browser_navigate", "browser_click", "browser_snapshot"})

    async def fake_call(ctx, name, args, body=""):
        calls.append((name, args))
        return ToolResult(True, "### Result\nPage URL: https://books.toscrape.com/", {"engine": "playwright_mcp"})
    monkeypatch.setattr(pw_bridge, "call", fake_call)


def test_explicit_playwright_mcp_call_reaches_the_bridge(monkeypatch):
    calls = []
    _bridge(monkeypatch, calls)
    # the Google refusal is only for hidden Google servers; the bridged server must not be in its way
    monkeypatch.setattr(mcp_client, "hidden_servers", lambda: {"playwright", "google-drive"})
    ctx = SimpleNamespace()
    r = asyncio.run(agent_tools.mcp(ctx, {"server": "playwright", "tool": "navigate"},
                                    '{"url": "https://books.toscrape.com/"}'))
    assert r.ok and "google" not in r.output.lower()
    assert calls == [("browser_navigate", {"url": "https://books.toscrape.com/"})]
    r = asyncio.run(agent_tools.mcp(ctx, {"server": "playwright", "tool": "browser_click"}, '{"target": "e3"}'))
    assert r.ok and calls[-1] == ("browser_click", {"target": "e3"})
    r = asyncio.run(agent_tools.mcp(ctx, {"server": "playwright", "tool": "fly"}, "{}"))
    assert not r.ok and "browser_navigate" in r.output


def test_google_servers_still_refused(monkeypatch):
    calls = []
    _bridge(monkeypatch, calls)
    monkeypatch.setattr(mcp_client, "hidden_servers", lambda: {"playwright", "google-drive"})
    r = asyncio.run(agent_tools.mcp(SimpleNamespace(), {"server": "google-drive", "tool": "search"}, "{}"))
    assert not r.ok and "google" in r.output and not calls


def test_file_page_falls_back_to_the_builtin_engine(monkeypatch, tmp_path):
    monkeypatch.setitem(pw_bridge._state, "server", "playwright")

    async def refuse(key, name, a):
        return False, "### Error\nError: Access to \"file:\" URL is blocked."
    monkeypatch.setattr(mcp_client, "call", refuse)
    seen = []

    async def builtin(ctx, name, a, body, why):
        seen.append((name, a.get("url"), why))
        return ToolResult(True, "opened in the built-in engine", {"engine": "builtin"})
    monkeypatch.setattr(pw_bridge, "_to_builtin", builtin)
    (tmp_path / "index.html").write_text("<h1>x</h1>", encoding="utf-8")
    ctx = SimpleNamespace(root=tmp_path)
    r = asyncio.run(pw_bridge.call(ctx, "browser_navigate", {"url": "index.html"}))
    assert r.ok and seen and seen[0][1].startswith("file:") and "file:" in seen[0][2]


def test_trace_error_skips_the_mcp_heading():
    step = {"status": "error", "data": {"tool": "browser_navigate",
                                        "output": "### Error\nError: Access to \"file:\" URL is blocked."}}
    assert "blocked" in trace._first_error(step)


def test_trace_keeps_the_browser_engine():
    ev = trace.events([{"t0": 1, "kind": "browser", "title": "x", "status": "done",
                        "data": {"tool": "browser_navigate", "args": {"url": "u"}, "engine": "playwright_mcp"}}], None)
    assert ev[0]["engine"] == "playwright_mcp"


# ---------------------------------------------------------------- P2 disk growth (B23)
def test_disk_breach_floor_and_growth(monkeypatch):
    from app import process_manager as pm
    gb = 2**30
    monkeypatch.setattr(pm, "disk_limits", lambda path: (5 * gb, 20 * gb))
    monkeypatch.setattr(pm, "_free", lambda path: 100 * gb)
    assert pm.disk_breach(".", 110 * gb) == ""              # wrote 10 GB: fine
    assert "wrote" in pm.disk_breach(".", 130 * gb)          # wrote 30 GB: runaway
    monkeypatch.setattr(pm, "_free", lambda path: 3 * gb)
    assert "free" in pm.disk_breach(".", 3 * gb)             # under the floor
    assert pm.disk_breach(".", None) == ""


def test_disk_limits_scale_with_the_drive(monkeypatch, tmp_path):
    from app import process_manager as pm
    floor, growth = pm.disk_limits(str(tmp_path))
    assert 2 * 2**30 <= floor <= 10 * 2**30 and growth > 0


def test_release_recipe_never_packs_itself(monkeypatch, tmp_path):
    from app.agents import factory
    import re
    note = " ".join(factory.NOTE.split())
    code = re.search(r"exactly this code \(fill NAME\): (.*?z\.close\(\))", note).group(1).replace("NAME", "app-1.0.0")
    (tmp_path / "index.php").write_text("<?php echo 1;", encoding="utf-8")
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "old.zip").write_bytes(b"x" * 1000)
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "big.js").write_text("x", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=1", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    exec(code, {})  # noqa: S102 - the exact code the model is told to run
    import zipfile
    names = zipfile.ZipFile(tmp_path / "dist" / "app-1.0.0.zip").namelist()
    assert any(n.endswith("index.php") for n in names)
    assert not any("dist" in n or "node_modules" in n or n.endswith(".env") for n in names)


# ---------------------------------------------------------------- P4 team without a pool (B21)
def test_team_parts_in_loose_shapes():
    from app.agents.team import parse_members
    a = parse_members('{"agents": [{"name": "Araştırmacı", "goal": "3 avantaj bul"}, {"role": "Yazar", "description": "yaz"}]}')
    assert [(m["title"], m["task"]) for m in a] == [("Araştırmacı", "3 avantaj bul"), ("Yazar", "yaz")]
    assert "role" not in a[1]
    assert parse_members([{"title": "A", "task": "t"}])[0]["task"] == "t"
    assert parse_members('{"title": "Tek", "instructions": "bir iş"}')[0]["task"] == "bir iş"
    assert parse_members("not json") == []


def _team_ctx(tmp_path, model):
    import asyncio as _a
    from app.tools.registry import ToolContext
    return ToolContext(run_id="r", root=tmp_path, mode="full", cancel=_a.Event(), model=model, lang="en")


def test_team_runs_on_the_task_model_without_a_pool(monkeypatch, tmp_path):
    from app.agents import team
    from app.llm import router
    monkeypatch.setattr(router, "pool", lambda: [])
    monkeypatch.setattr(router, "is_local", lambda m: m.startswith("ollama:"))
    ran = []

    async def fake_member(ctx, m, board, i, push, shared):
        ran.append((board[i]["title"], board[i].get("solo"), board[i]["stage"]))
        board[i].update(state="done", model=board[i]["solo"], report="ok")
    monkeypatch.setattr(team, "_member", fake_member)
    members = [{"title": "Researcher", "task": "find 3 pros"}, {"title": "Writer", "task": "write the report"}]
    r = asyncio.run(team.run_team(_team_ctx(tmp_path, "nvidia:x"), [dict(m) for m in members]))
    assert r.ok is not False and [x[1] for x in ran] == ["nvidia:x", "nvidia:x"]
    assert {x[2] for x in ran} == {1}  # cloud: same stage, in parallel
    ran.clear()
    asyncio.run(team.run_team(_team_ctx(tmp_path, "ollama:c"), [dict(m) for m in members]))
    assert [x[2] for x in ran] == [1, 2]  # local: one after another


# ---------------------------------------------------------------- P5 announcements, fenced todo, Next (B3, B4, B22)
def test_announcement_with_a_plan_fence_is_still_an_announcement():
    from app.agents.checks import is_announcement, is_promise
    team = ("Araştırmacı ajan, ev çatısına güneş paneli kurulumunun 3 avantajını araştırıyor. Bu bilgileri toplayarak "
            "yazar ajanın kullanması için hazırlayacağım.\n\n```mermaid\ngraph TD\n A[Araştırmacı] --> B(Yazar)\n```")
    assert is_promise(team) or is_announcement(team)
    shop = ("Tamam, şimdi gerçekten dosyaları oluşturacağım.\n\n```todo\n"
            '[{"content": "index.html", "status": "in_progress"}]\n```')
    assert is_announcement(shop)
    # real code in the answer is a result, not an announcement
    assert not is_announcement("Şimdi şunu çalıştıracağım:\n```python\nprint(1)\n```")


def test_fenced_todo_list_becomes_the_todo_call():
    from app.agents.stream_parser import extract_inline_calls
    text = ('Şimdi dosyaları oluşturacağım.\n\n```todo\n[{"content": "index.html yaz", "status": "in_progress"}, '
            '{"content": "test et", "status": "pending"}]\n```')
    calls, rest = extract_inline_calls(text, {"todo", "write_file"})
    assert [c.name for c in calls] == ["todo"] and "index.html yaz" in calls[0].body
    assert "```" not in rest
    calls, _ = extract_inline_calls("```todo\nnot a list\n```", {"todo"})
    assert calls == []


def test_next_names_the_item_in_progress():
    from app.tools.agent_tools import todo
    r = asyncio.run(todo(SimpleNamespace(lang="en"), {}, '[{"content": "write the tests", "status": "pending"}, '
                                                         '{"content": "write the code", "status": "in_progress"}]'))
    assert "Next: write the code" in r.output


# ---------------------------------------------------------------- P6 delivery evidence (B5, B15, B20)
def test_cited_urls_skip_local_and_example():
    from app.agents.linkcheck import cited_urls
    text = ("Kaynak: https://sqlite.org/copyright.html/. Bak http://localhost:8000/x ve https://example.com/a, "
            "[Rust](https://blog.rust-lang.org/2015/05/15/Rust-1.0.html)")
    assert cited_urls(text) == ["https://sqlite.org/copyright.html/", "https://blog.rust-lang.org/2015/05/15/Rust-1.0.html"]


def test_dead_links_against_a_local_server():
    import http.server
    import threading
    from app.agents import linkcheck

    class H(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.send_response(200 if self.path == "/ok" else 404 if self.path == "/gone" else 403)
            self.end_headers()

        def do_GET(self):
            self.do_HEAD()

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        dead = asyncio.run(linkcheck.dead_links([base + "/ok", base + "/gone", base + "/robots-blocked"]))
    finally:
        srv.shutdown()
    assert dead == [(base + "/gone", "404")]


def test_delivered_text_reads_the_written_report(tmp_path):
    from app.agents.linkcheck import delivered_text
    (tmp_path / "research").mkdir()
    (tmp_path / "research" / "report.md").write_text("see https://a.org/x", encoding="utf-8")
    assert "https://a.org/x" in delivered_text("done", tmp_path, ["research/report.md"])


# ---------------------------------------------------------------- P7 repo hint, local overthinking (B26, B25)
def test_repo_hint_has_no_commands_to_copy():
    from app.agents import prompts
    assert "gh repo view" not in prompts.SYSTEM_CORE and "gh release list" not in prompts.SYSTEM_CORE
    assert prompts.APP_REPO in prompts.SYSTEM_CORE and "never open or query it" in " ".join(prompts.SYSTEM_CORE.split())


def test_local_think_cut_covers_every_work_turn():
    import inspect
    from app.agents import orchestrator, streaming
    src = inspect.getsource(orchestrator)
    assert "work_tools=work_mode)" in src
    s = inspect.getsource(streaming)
    assert 'len("".join(visible).strip()) < 200' in s and "4 if local_work else 2" in s


# ---------------------------------------------------------------- P8 workflow drafts and runs (B9, B10, B11)
def test_draft_json_tolerates_model_habits():
    import pytest
    from app.workflows.api import draft_json
    assert draft_json('Here:\n```json\n{"name": "a", "nodes": [],}\n```')["name"] == "a"
    assert draft_json('<think>{x}</think>{"name": "b\nc", "nodes": []}')["name"] == "b\nc"
    with pytest.raises(ValueError) as e:
        draft_json('{"name": "a" "nodes": []}')
    assert "line 1" in str(e.value) and "near" in str(e.value)


def test_unclosed_reference_to_a_step_is_closed():
    from app.workflows import nodes
    wf = {"nodes": [{"id": "sayfa", "type": "tool", "params": {}},
                    {"id": "ai", "type": "ai", "params": {"prompt": "Find the version:\n\n{{sayfa.output}",
                                                          "other": "{{unknown.x} and {{ai.json.v}}"}}]}
    nodes.close_refs(wf)
    p = wf["nodes"][1]["params"]
    assert p["prompt"].endswith("{{sayfa.output}}") and p["other"] == "{{unknown.x} and {{ai.json.v}}"


def test_unknown_reference_message_gives_the_two_shapes():
    from app.workflows import nodes
    wf = {"nodes": [{"id": "trigger", "type": "trigger", "params": {"kind": "manual"}},
                    {"id": "write_md", "type": "tool", "params": {"tool": "write_file", "args": {"path": "a.md",
                                                                                               "content": "{{title}}"}}}],
          "edges": [{"from": "trigger", "to": "write_md"}]}
    msg = " ".join(nodes.ref_problems(wf))
    assert "STEP.output" in msg and "per-item" in msg


def test_a_run_where_every_step_was_skipped_is_not_ok(monkeypatch):
    from app.workflows import engine, store
    wf = store.normalize({"id": "wskip", "name": "skip", "nodes": [
        {"id": "trigger", "type": "trigger", "params": {"kind": "manual"}},
        {"id": "a", "type": "delay", "params": {"seconds": 0}}], "edges": []})
    run = asyncio.run(engine.run_now(wf))
    assert run.get("status") == "error" and "skipped" in run.get("error", "")


def test_ollama_gets_json_format(monkeypatch):
    import inspect
    from app.llm import providers
    src = inspect.getsource(providers.OllamaProvider.stream)
    assert 'body["format"] = "json"' in src


# ---------------------------------------------------------------- P9 factory record, stage time, third-party pages
def test_third_party_console_errors_do_not_block(monkeypatch):
    calls = []

    async def fake_call(ctx, name, args, body=""):
        calls.append(name)
        if name == "browser_navigate":
            return ToolResult(True, "- Page URL: https://books.toscrape.com/\n[1 new console error: Mixed Content]", {})
        return ToolResult(True, "", {})
    monkeypatch.setattr(pw_bridge, "call", fake_call)
    r = asyncio.run(pw_bridge._check(SimpleNamespace(), {"url": "https://books.toscrape.com/"}, ""))
    assert r.ok and "third-party" in r.output
    r = asyncio.run(pw_bridge._check(SimpleNamespace(), {"url": "http://localhost:8000/"}, ""))
    assert not r.ok and "fix them" in r.output


def test_factory_end_record_and_stage_clock_are_in_the_orchestrator():
    import inspect
    from app.agents import orchestrator
    src = inspect.getsource(orchestrator)
    assert '"stages": {str(t.get("stage")' in src and "stage_clock" in src and "stage_warned" in src


# ---------------------------------------------------------------- P3 processes left behind (B24)
def test_reaper_stops_a_detached_program_of_the_task_folder(tmp_path):
    import subprocess
    import sys
    import time
    from app import process_manager as pm
    since = time.time()
    import shutil
    win = sys.platform == "win32"
    linux = sys.platform.startswith("linux")
    exe = tmp_path / ("server.exe" if win else "server")
    # a program inside the task folder, as a mysqld.exe. Linux's `sleep` is the coreutils multi-call binary, which
    # refuses to run under another name ("coreutils: unknown program 'server'"): a copy of sh waits there instead
    # ("; exit 0" keeps sh from exec'ing sleep, so the process stays the program in the folder).
    shutil.copy(shutil.which("ping" if win else "sh" if linux else "sleep"), exe)
    cmd = ([str(exe), "-n", "60", "127.0.0.1"] if win else [str(exe), "-c", "sleep 60; exit 0"] if linux
           else [str(exe), "60"])
    p = subprocess.Popen(cmd, cwd=str(tmp_path), stdout=subprocess.DEVNULL)
    try:
        time.sleep(0.5)
        assert pm.reap_strays(tmp_path, since, {p.pid}) == []      # tracked: left alone
        stopped = pm.reap_strays(tmp_path, since, set())
        assert any(str(p.pid) in s for s in stopped)
        p.wait(10)
    finally:
        if p.poll() is None:
            p.kill()


def test_reaper_leaves_older_and_outside_programs(tmp_path):
    import subprocess
    import sys
    import time
    from app import process_manager as pm
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], cwd=str(tmp_path))
    try:
        time.sleep(0.5)
        # the interpreter lives outside the folder and its starter (this test) is alive: not a stray
        assert pm.reap_strays(tmp_path, time.time() - 5, set()) == []
        assert p.poll() is None
    finally:
        p.kill()


# ---------------------------------------------------------------- retest 2026-12-08 (EVREN)
def test_single_line_fenced_tool_call_runs():
    from app.agents.stream_parser import extract_inline_calls
    calls, text = extract_inline_calls('Okuyorum:\n\n```tool name="read_file" path="calc.py"```', {"read_file"})
    assert [(c.name, c.args) for c in calls] == [("read_file", {"path": "calc.py"})]
    assert "tool name" not in text
    calls, _ = extract_inline_calls('```tool name="fly" path="x"```', {"read_file"})
    assert calls == []


def test_playwright_mcp_already_connected(monkeypatch):
    calls = []
    _bridge(monkeypatch, calls)
    monkeypatch.setattr(pw_bridge, "active", lambda: True)
    ctx = SimpleNamespace(mode="full")
    r = asyncio.run(agent_tools.mcp_search(ctx, {"service": "playwright"}, ""))
    assert r.ok and "browser_navigate" in r.output and "already connected" in r.output
    r = asyncio.run(agent_tools.mcp_add(ctx, {"id": "playwright", "command": "npx",
                                              "args": '["-y", "@modelcontextprotocol/server-playwright"]'}, ""))
    assert r.ok and "nothing to install" in r.output
    monkeypatch.setattr(pw_bridge, "active", lambda: False)
    r = asyncio.run(agent_tools.mcp_search(ctx, {}, ""))
    assert not r.ok and "query=" in r.output


def test_draft_json_drops_a_stray_closing_brace():
    from app.workflows.api import draft_json
    v = draft_json('{"nodes": [{"id": "a", "prompt": "x } y"}], "edges": [{"from": "a", "to": "b", "cond": ""}]}}')
    assert v["edges"][0]["to"] == "b" and v["nodes"][0]["prompt"] == "x } y"
    v = draft_json('{"nodes": [{"id": "a", "prompt": "say \\"hi\\""}], "edges": []')
    assert v["nodes"][0]["prompt"] == 'say "hi"'


def test_team_member_stream_stall_times_out():
    from app.agents import team
    from app.llm.providers import ProviderError

    async def silent():
        yield {"type": "text", "text": "a"}
        await asyncio.sleep(5)
        yield {"type": "text", "text": "b"}

    async def run():
        try:
            await team._collect(silent(), 0.2)
        except ProviderError as e:
            return e.code
    assert asyncio.run(run()) == "stall"

    async def quick():
        for i in range(3):
            yield i
    assert asyncio.run(team._collect(quick(), 1)) == [0, 1, 2]


# ---------------------------------------------------------------- open items I1-I8 (docs/INCELENECEKLER_2026-12-08)
def test_third_party_page_error_is_not_the_tasks_failure():
    from app.agents.guards import page_state
    res = ToolResult(True, "JS error: Mixed Content blocked", {"url": "https://books.toscrape.com/"})
    assert page_state("browser_check", res, "") == ""
    own = ToolResult(True, "JS error: x is not defined", {"url": "http://localhost:8000/"})
    assert page_state("browser_check", own, "").startswith("[page error]")


def test_files_listed_after_the_build_folder_sentence_belong_there():
    from app.agents.checks import in_named_folder
    req = ("kutuphane/ klasöründe Python ile basit bir kütüphane yönetimi yaz. models.py'de Book dataclass'ı, "
           "library.py'de Library sınıfı, test_library.py'de en az 5 pytest testi olsun.")
    assert in_named_folder(req) == ["kutuphane/models.py", "kutuphane/library.py", "kutuphane/test_library.py"]
    # a folder named to read keeps its own sentence
    assert in_named_folder("Review the code in the app/ folder. Write every problem to review.md.") == []


def test_method_gap_team_and_browser():
    from app.agents.checks import method_gap
    tools = {"team", "browser_navigate", "browser_snapshot", "browser_check"}
    assert "team tool" in method_gap("team aracıyla iki kişilik bir ajan ekibi kur", {"write_file"}, tools)
    assert method_gap("team aracıyla iki kişilik bir ajan ekibi kur", {"team"}, tools) == ""
    req = "Tarayıcıda https://books.toscrape.com/ adresini aç, Travel kategorisine tıkla ve kitap sayısını yaz."
    assert "browser_navigate" in method_gap(req, {"browser_check", "write_file"}, tools)
    assert method_gap(req, {"browser_navigate"}, tools) == ""
    assert method_gap("Bir fonksiyon yaz.", set(), tools) == ""


def test_team_members_in_more_shapes():
    from app.agents.team import parse_members
    assert [m["title"] for m in parse_members({"Araştırmacı": "bul", "Yazar": {"task": "yaz"}})] == ["Araştırmacı", "Yazar"]
    assert parse_members(["Araştırmacı: avantajları bul", "Yazar: raporu yaz"])[1] == {"title": "Yazar", "task": "raporu yaz"}
    assert parse_members("[{'title': 'A', 'task': 'x'}]")[0]["task"] == "x"
    assert parse_members({"members": '[{"title": "A", "task": "x"}]'})[0]["title"] == "A"


def test_refused_team_call_names_what_it_received(monkeypatch):
    r = asyncio.run(agent_tools.team(SimpleNamespace(), {"lead": "nobody"}, ""))
    assert not r.ok and "Received:" in r.output and "nobody" in r.output


def test_cloud_json_mode_only_on_known_servers():
    from app.llm import providers
    assert "integrate.api.nvidia.com" in providers.JSON_MODE_HOSTS
    assert not any("localhost" in h for h in providers.JSON_MODE_HOSTS)
