"""Round 2026-12-05: <|tool_call>call:NAME[...]<|tool_call|> calls (they reached the chat as text), loose argument
JSON, read_file ranges under other names, JavaScript compiled by Node after every write (x?.y = 1 slipped through the
grammar), stray closing tags in WSL commands, Apache ports of other instances."""
import asyncio
import shutil

import pytest

from app.agents.stream_parser import StreamSplitter, loose_args, parse_tool
from app.tools import registry  # noqa: F401 - loads the tool modules in their order (no circular import)
from app.tools import jscheck, wsl
from app.tools.file_tools import line_range

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")


def _split(raw, size):
    sp = StreamSplitter({"read_file", "todo", "list_dir"})
    out = []
    for i in range(0, len(raw), size):
        out += sp.feed(raw[i:i + size])
    return out + sp.flush()


@pytest.mark.parametrize("size", [1, 7, 10_000])
def test_gemma_style_calls_are_run_not_shown(size):
    raw = ('Bakıyorum.\n<|tool_call>call:read_file[{"path":"js/app.js", "count":60, "lines":1}]<|tool_call|>\n'
           '<|tool_call>call:read_file[{"path":"a.js", "lines":1030-1070}]<|tool_call|>\n'
           "<|tool_call>call:todo{items:[<escape>x<escape>]}<tool_call|>"
           '<|tool_call>call:list_dir{"path": "."}')
    out = _split(raw, size)
    calls = [parse_tool(v) for k, v in out if k == "tool"]
    assert [(c.name, c.arguments) for c in calls] == [
        ("read_file", {"path": "js/app.js", "count": 60, "lines": 1}), ("read_file", {"path": "a.js", "lines": "1030-1070"}),
        ("todo", {"items": ["x"]}), ("list_dir", {"path": "."})]
    assert "tool_call" not in "".join(v for k, v in out if k == "visible")


def test_loose_args():
    assert loose_args("") == {}
    assert loose_args("{'path': 'a.php'}") == {"path": "a.php"}
    assert loose_args('[{"name": "x", "arguments": {"q": 1}}]') == {"q": 1}
    assert loose_args("not json at all") is None


def test_read_file_line_ranges_under_other_names():
    assert line_range({"path": "a", "lines": 1, "count": 60})["lines"] == "1-60"
    assert line_range({"path": "a", "offset": 100, "limit": 20})["lines"] == "100-119"
    assert line_range({"path": "a", "start_line": 5, "end_line": 9})["lines"] == "5-9"
    assert line_range({"path": "a", "lines": [3, 8]})["lines"] == "3-8"
    assert line_range({"path": "a", "lines": "40-120"})["lines"] == "40-120"
    assert line_range({"path": "a", "lines": 1030})["lines"] == "1030"  # from there to the end
    assert "lines" not in line_range({"path": "a"})


@needs_node
def test_js_assignment_to_optional_chain_is_a_syntax_error(tmp_path):
    p = tmp_path / "app.js"
    p.write_text("class A {\n  up() {\n    this.el?.textContent = 1;\n  }\n}\n", encoding="utf-8")
    errs = jscheck.file_errors(p)
    assert errs and errs[0][0] == 3 and "Invalid left-hand side" in errs[0][1] and "if (x) x.prop" in errs[0][1]


@needs_node
def test_js_modules_and_clean_code_pass(tmp_path):
    p = tmp_path / "m.js"
    p.write_text("import { x } from './x.js';\nexport default function f() { return x?.y; }\nexport const z = 1;\n"
                 "await f();\n", encoding="utf-8")
    assert jscheck.file_errors(p) == []


@needs_node
def test_inline_scripts_of_a_php_page_with_template_parts(tmp_path):
    p = tmp_path / "index.php"
    p.write_text("<html><body>\n<?php $x = 1; ?>\n<script>\nwindow.MSG = <?= json_encode($m) ?>;\n"
                 "const u = <?php echo json_encode($u); ?>;\n<?php if ($x): ?>\nconsole.log('x');\n<?php endif; ?>\n"
                 "let a = {;\n</script>\n<script src=\"a.js\"></script>\n</body></html>\n", encoding="utf-8")
    errs = jscheck.file_errors(p)
    assert [e[0] for e in errs] == [9] and "inline <script>" in errs[0][1]


@needs_node
def test_syntax_note_after_a_write_names_the_line(tmp_path):
    from app.tools.registry import _syntax_note
    p = tmp_path / "a.js"
    p.write_text("const a = 1;\na?.b = 2;\n", encoding="utf-8")
    note = asyncio.run(_syntax_note(p))
    assert "SYNTAX ERROR" in note and "line 2" in note


@pytest.mark.parametrize("body", ["[content redacted - see disk]", "(file body omitted, see disk)",
                                  "<rest of the file unchanged>", "[older step shortened: x]"])
def test_invented_placeholder_bodies_are_refused(tmp_path, body):
    from app.tools.file_tools import write_file
    from app.tools.registry import ToolContext
    ctx = ToolContext("r", tmp_path, "auto", asyncio.Event())
    r = asyncio.run(write_file(ctx, {"path": "public/admin/form.php"}, body))
    assert not r.ok and "does not exist yet" in r.output and not (tmp_path / "public/admin/form.php").exists()


def test_real_one_line_files_are_written(tmp_path):
    from app.tools.file_tools import write_file
    from app.tools.registry import ToolContext
    ctx = ToolContext("r", tmp_path, "auto", asyncio.Event())
    assert asyncio.run(write_file(ctx, {"path": "VERSION"}, "1.0.2\n")).ok
    assert asyncio.run(write_file(ctx, {"path": "robots.txt"}, "User-agent: *\nDisallow: /admin/\n")).ok


def test_edit_without_divider_says_what_is_missing(tmp_path):
    from app.tools.file_tools import edit_file
    from app.tools.registry import ToolContext
    (tmp_path / "a.php").write_text("<p>old</p>\n", encoding="utf-8")
    ctx = ToolContext("r", tmp_path, "auto", asyncio.Event())
    # v1.0.0 (Y10): a single missing divider is repaired where the file's text ends
    r = asyncio.run(edit_file(ctx, {"path": "a.php"}, "<<<<<<< SEARCH\n<p>old</p>\n<p>new</p>\n>>>>>>> REPLACE"))
    assert r.ok and "<p>new</p>" in (tmp_path / "a.php").read_text(encoding="utf-8")
    r = asyncio.run(edit_file(ctx, {"path": "a.php"}, "<<<<<<< SEARCH\n<p>gone</p>\n<p>x</p>\n>>>>>>> REPLACE"))
    assert not r.ok and "no '=======' line" in r.output


def test_wsl_run_drops_a_closing_tag_left_in_the_command(monkeypatch):
    from app.tools import registry
    seen = []

    async def run(cmd, cwd=None, **k):
        seen.append(cmd)
        return 0, "ok"

    async def gate(*a, **k):
        return None
    monkeypatch.setattr(wsl, "run", run, raising=False)
    monkeypatch.setattr("app.tools.wsl_tools.gate", gate)
    from app.tools.registry import ToolContext
    ctx = ToolContext("r", __import__("pathlib").Path("."), "auto", asyncio.Event())
    try:
        asyncio.run(registry.wsl_env(ctx, {"action": "run"}, "php init.php\n</tool>\n"))
    except Exception:  # noqa: BLE001 - only the command handed over matters here
        pass
    assert seen and seen[0].rstrip().endswith("php init.php") and "</tool>" not in seen[0]


def test_site_port_skips_ports_other_configs_listen_on(monkeypatch):
    st = {"sites": {}}
    monkeypatch.setattr(wsl, "load", lambda: st)
    monkeypatch.setattr(wsl, "save", lambda s: None)

    async def ensure():
        return "Ubuntu"

    async def sh(cmd, distro=None, **k):
        if "Listen" in cmd:
            return 0, "Listen 80\nListen 8090\n  Listen 8091\n"
        return 0, ""

    async def site_up(name, s, distro):
        return 0, "DOCROOT=/var/www/aiiq/shop\n"

    async def answers(port, timeout=1.5):
        return port == 8092  # some other program on 8092
    monkeypatch.setattr(wsl, "ensure", ensure)
    monkeypatch.setattr(wsl, "sh", sh)
    monkeypatch.setattr(wsl, "site_up", site_up)
    monkeypatch.setattr(wsl, "answers", answers)
    monkeypatch.setattr(wsl, "_changed", lambda *a: None)
    monkeypatch.setattr(wsl, "db_info", lambda s: {}, raising=False)
    r = asyncio.run(wsl.site("C:/projects/shop", name="shop"))
    assert r["port"] == 8093


@pytest.mark.parametrize("key", ["path", "body", "content", "query"])
def test_self_closed_calls_in_a_row_each_run(key):
    raw = (f'<tool name="wsl_env" action="sql" {key}="db/schema.sql" />\n'
           f'<tool name="wsl_env" action="sql" db="shop" {key}="db/seed.sql"/>\n')
    for size in (10_000, 3):
        sp = StreamSplitter({"wsl_env"})
        out = []
        for i in range(0, len(raw), size):
            out += sp.feed(raw[i:i + size])
        calls = [parse_tool(v, {"wsl_env"}) for k, v in out + sp.flush() if k == "tool"]
        assert [c.args.get(key) for c in calls] == ["db/schema.sql", "db/seed.sql"]
        assert all("<tool" not in (c.body or "") for c in calls)


def _wsl_sql_ctx(tmp_path, monkeypatch):
    from app.tools.registry import ToolContext
    seen = []

    async def sql(text="", db="", path=""):
        seen.append((text, db, path))
        return 0, "IMPORTED"
    monkeypatch.setattr(wsl, "sql", sql)
    return ToolContext("r", tmp_path, "auto", asyncio.Event()), seen


@pytest.mark.parametrize("args,body", [({"action": "sql", "sql": "db/schema.sql"}, ""),
                                       ({"action": "sql"}, "SOURCE /mnt/e/elsewhere/db/schema.sql;"),
                                       ({"action": "sql", "file": "db/schema.sql"}, "")])
def test_wsl_sql_takes_a_named_sql_file_as_an_import(tmp_path, monkeypatch, args, body):
    from app.tools import wsl_tools
    (tmp_path / "db").mkdir()
    (tmp_path / "db" / "schema.sql").write_text("CREATE TABLE t (id INT);\n", encoding="utf-8")
    ctx, seen = _wsl_sql_ctx(tmp_path, monkeypatch)
    r = asyncio.run(wsl_tools.wsl_env(ctx, args, body))
    assert r.ok and seen and seen[0][0] == "" and seen[0][2].replace("\\", "/").endswith("db/schema.sql")


def test_wsl_sql_missing_file_names_the_real_one(tmp_path, monkeypatch):
    from app.tools import wsl_tools
    for d in ("app", "old"):
        (tmp_path / d / "database").mkdir(parents=True)
        (tmp_path / d / "database" / "seed.sql").write_text("SELECT 1;\n", encoding="utf-8")
    ctx, seen = _wsl_sql_ctx(tmp_path, monkeypatch)
    r = asyncio.run(wsl_tools.wsl_env(ctx, {"action": "sql", "path": "database/seed.sql"}, ""))
    assert not r.ok and not seen and "app/database/seed.sql" in r.output and "old/database/seed.sql" in r.output
    r = asyncio.run(wsl_tools.wsl_env(ctx, {"action": "sql", "path": "/mnt/e/x/app/database/seed.sql"}, ""))
    assert r.ok and seen[0][2].replace("\\", "/").endswith("app/database/seed.sql")


def test_run_with_a_missing_cwd_says_so(tmp_path):
    from app.tools.registry import ToolContext
    from app.tools.shell_tools import run
    ctx = ToolContext("r", tmp_path, "full", asyncio.Event())
    r = asyncio.run(run(ctx, {"shell": "bash", "cwd": str(tmp_path / "nope")}, "ls"))
    assert not r.ok and "cwd does not exist" in r.output


def test_glm_arg_pairs_inside_a_tool_body_become_arguments():
    raw = ('<tool name="wsl_env" action="sql"><arg_key>db</arg_key><arg_value>catalog</arg_key>'
           "<arg_key>body</arg_key><arg_value>CREATE TABLE t (id INT);</arg_value></tool>")
    c = parse_tool(raw, {"wsl_env"})
    assert c.args == {"action": "sql", "db": "catalog"} and c.body == "CREATE TABLE t (id INT);"


def test_shortened_variant_of_the_app_note_is_refused():
    from app.tools.registry import app_placeholder
    assert app_placeholder("[older step: file body (3177 characters) is on disk, not repeated here - read_file it]",
                           "db/schema.sql", whole=False)
    assert not app_placeholder("-- the older step of the migration\nCREATE TABLE a (id INT);", "a.sql", whole=False)


def test_wsl_sql_wrapped_in_its_own_tag(tmp_path, monkeypatch):
    from app.tools import wsl_tools
    ctx, seen = _wsl_sql_ctx(tmp_path, monkeypatch)
    assert asyncio.run(wsl_tools.wsl_env(ctx, {"action": "sql", "db": "x"}, "<sql>\nCREATE TABLE t (id INT);\n</sql>")).ok
    assert seen[0][0] == "CREATE TABLE t (id INT);"


def test_plain_wsl_calls_go_to_the_servers_distro(monkeypatch):
    from app.tools import shell_tools
    monkeypatch.setattr(shell_tools.sys, "platform", "win32")
    monkeypatch.setattr(wsl, "load", lambda: {"distro": "Ubuntu-24.04"})
    body, via = shell_tools.wsl_distro("wsl bash -c 'mysql -e \"SHOW DATABASES\"'\nwsl -l -v\nwsl.exe ls /var/www")
    assert via and body.splitlines() == ["wsl -d Ubuntu-24.04 bash -c 'mysql -e \"SHOW DATABASES\"'", "wsl -l -v",
                                         "wsl.exe -d Ubuntu-24.04 ls /var/www"]
    assert shell_tools.wsl_distro("wsl -d Debian ls") == ("wsl -d Debian ls", False)


def test_a_server_started_with_a_trailing_ampersand_stays_tracked(monkeypatch, tmp_path):
    from app.tools import shell_tools
    from app.tools.registry import ToolContext, ToolResult
    seen = []

    async def spawn(ctx, args, body, background=False):
        seen.append(body)
        return None, ToolResult(False, "stop here")
    monkeypatch.setattr(shell_tools, "_spawn", spawn)
    monkeypatch.setattr(shell_tools, "_port_busy", lambda port: False)  # a live app on 8000 must not stop this test
    ctx = ToolContext("r", tmp_path, "full", asyncio.Event())
    for cmd in ("php -S localhost:8000 -t . &", "nohup php -S localhost:8000 -t public > s.log 2>&1 &"):
        try:
            asyncio.run(shell_tools.start(ctx, {"shell": "bash"}, cmd))
        except Exception:  # noqa: BLE001 - only the command handed over matters here
            pass
    assert seen and not any(s.rstrip().endswith("&") and not s.rstrip().endswith("&&") for s in seen)
    assert seen[-1] == "php -S localhost:8000 -t public"  # the app keeps the output itself; "> s.log 2>&1" is taken off and noted
