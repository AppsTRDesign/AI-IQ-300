"""P1 of docs/DENETIM_2026-12-09: error signatures, narrative MCP tools, test servers, refused unoffered tools,
whole-drive scans, count claims and families that think in English."""
import pytest

from app import mcp_client
from app.agents.ledger import error_sig
from app.agents.orchestrator import unoffered_tool
from app.agents.runstate import Run
from app.agents.tooling import is_bookkeeping, root_scan_note
from app.llm import families
from app.tools import sysinfo


def test_error_sig_ignores_header_and_stderr_prefix():
    a = error_sig("exit_code=1 state=failed\n[stderr]   File \"x.py\", line 3\n[stderr] SyntaxError: invalid syntax")
    b = error_sig("exit_code=1 state=failed\n[stderr] ModuleNotFoundError: No module named 'docx'")
    c = error_sig("exit_code=1 state=failed")
    assert len({a, b, c}) == 3
    assert "syntaxerror" in a and "modulenotfounderror" in b and c.startswith("no output")


def test_error_sig_same_kind_still_equal():
    assert error_sig("exit_code=1 state=failed\n[stderr] ModuleNotFoundError: No module named 'docx'") == \
        error_sig("exit_code=2 state=failed\nModuleNotFoundError: No module named 'fpdf'")


def test_narrative_mcp_is_bookkeeping():
    assert is_bookkeeping("todo")
    assert is_bookkeeping("mcp", {"server": "seq", "tool": "sequentialthinking"})
    assert is_bookkeeping("mcp", '{"server": "everything", "tool": "echo"}')
    assert not is_bookkeeping("mcp", {"server": "github", "tool": "list_repos"})
    assert not is_bookkeeping("run", {"command": "echo hi"})


class _Srv:
    def __init__(self, cfg, alive=True):
        self.cfg, self.alive, self.tools = cfg, alive, [{"name": "echo"}]


def test_every_enabled_server_reaches_the_model_with_its_purpose(monkeypatch):
    # user decision 2026-12-09: enabled servers are offered (test servers too); the prompt says what each is for
    monkeypatch.setattr(mcp_client, "_servers", {
        "everything": _Srv({"command": "npx", "args": "-y @modelcontextprotocol/server-everything"}),
        "demo": _Srv({"command": "npx", "args": ["-y", "@modelcontextprotocol/server-everything"]}),
        "github": _Srv({"url": "https://api.githubcopilot.com/mcp/"})})
    monkeypatch.setattr(mcp_client, "hidden_servers", lambda: set())
    section = mcp_client.prompt_section("bilgisayarı raporla")
    assert all(f"- {k}/echo" in section for k in ("everything", "demo", "github"))  # nothing hidden
    assert "everything" in mcp_client.named_servers("everything ve github")
    assert mcp_client.wanted("github depolarımı listele")
    assert not mcp_client.wanted("bu pcnin donanımını pdf ile raporla")
    assert mcp_client.wanted("mcp araçlarını göster")


@pytest.mark.parametrize("err,tool", [
    ("tool call validation failed: attempted to call tool 'make_doc' which was not in request.tools", "make_doc"),
    ("Tool make_doc not found", "make_doc"),
    ("unknown function: doc_template", "doc_template"),
    ("tools are not supported by this model", ""),
    ("Error: tool 'no_such_tool' not found", ""),
])
def test_unoffered_tool(err, tool):
    assert unoffered_tool(err) == tool


@pytest.mark.parametrize("cmd", [r"Get-ChildItem C:\ -Recurse -Filter make_doc*", r"gci -r D:\ -Include *.log",
                                 r"dir /s C:\make_doc.exe", r"where /r C:\ python.exe", "find / -name x"])
def test_root_scan_refused_once(cmd):
    run = Run(id="t", session={})
    assert "whole drive" in root_scan_note(run, cmd)
    assert root_scan_note(run, cmd) == ""  # the same command again runs


@pytest.mark.parametrize("cmd", [r"Get-ChildItem C:\project -Recurse", r"dir /s src", "find . -name '*.py'",
                                 r"where python", r"dir C:\Users"])
def test_normal_search_runs(cmd):
    assert root_scan_note(Run(id="t", session={}), cmd) == ""


def test_count_claims():
    c = {"skills": 30, "agents": 11, "mcp_servers": 13, "mcp_servers_running": 9, "mcp_tools": 280}
    wrong = sysinfo.count_claims("Sistemde 29 skill, 11 ajan, 13 MCP sunucusu ve 250 MCP aracı var.", c)
    assert any("29 skill" in w for w in wrong) and any("250 MCP" in w for w in wrong) and len(wrong) == 2
    assert sysinfo.count_claims("30 skills, 11 agents, 9 MCP servers", c) == []
    assert sysinfo.count_claims("bu iş 2 skill ve 3 ajan ile yapılır", c) == []


def test_thinks_in_english():
    assert families.thinks_in_english("nvidia:nvidia/nemotron-3-super-120b")
    assert families.thinks_in_english("ollama:deepseek-r1:8b")
    assert not families.thinks_in_english("anthropic:claude-opus-5-5")
