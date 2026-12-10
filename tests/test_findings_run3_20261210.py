"""Findings of benchmark run 3 (2026-12-10, after the FINDINGS fixes): items 31-35 of FINDINGS.md."""
import asyncio
import shutil
import subprocess
import sys

import pytest

from app.agents import checks
from app.tools.registry import ToolContext, TOOLS
import app.agents.orchestrator  # noqa: F401  (registers the tools)


def _ctx(root):
    return ToolContext("t", root, "full", asyncio.Event())


def _call(root, name, args, body=""):
    return asyncio.run(TOOLS[name].fn(_ctx(root), args, body))


# --- 31: a command in `code` names arguments, not files the answer made ------------------------------------------------

def test_31_usage_command_in_code_is_no_promised_file(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "users.csv").write_text("id\n", encoding="utf-8")
    (tmp_path / "export.py").write_text("print(1)\n", encoding="utf-8")
    req = ("Write export.py that converts data/users.json to CSV, and run it. Output out/users.csv. `python export.py` "
           "uses those default files, `python export.py <source.json> <target.csv>` works with other files.")
    ans = ("Done. `out/users.csv` exists on disk.\n\nUsage: `python export.py` (defaults: `data/users.json` -> "
           "`out/users.csv`) or `python export.py source.json target.csv`.")
    assert checks.missing_deliverables(req, ans, tmp_path, 0) == []
    # a file the answer itself says it wrote is still checked
    assert checks.missing_deliverables(req, ans + " Also wrote `out/report.csv`.", tmp_path, 0) == ["out/report.csv"]


# --- 32: the working-folder tree shows the root's files at the root -----------------------------------------------------

def test_32_tree_lists_root_files_first_and_shallow_entries_before_deep_ones(tmp_path):
    from app.workspace import summarize_tree
    for i in range(30):
        p = tmp_path / "erp" / f"m{i:02d}"
        p.mkdir(parents=True)
        (p / "a.py").write_text("", encoding="utf-8")
        (p / "b.py").write_text("", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_erp.py").write_text("", encoding="utf-8")
    for n in ("ISSUE.md", "pytest.ini"):
        (tmp_path / n).write_text("", encoding="utf-8")
    lines = summarize_tree(tmp_path, 40).splitlines()
    assert lines[:2] == ["   ISSUE.md", "   pytest.ini"]  # before any folder: never read as tests/ISSUE.md
    assert "   tests/test_erp.py" in lines and len(lines) <= 40  # the deep package did not use up the limit
    i = lines.index("📁 tests")
    assert lines[i + 1] == "   tests/test_erp.py"


# --- 33: read_file of a wrong folder reads the only file of that name ---------------------------------------------------

def test_33_read_file_resolves_the_only_file_of_that_name(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "ISSUE.md").write_text("the bug\n", encoding="utf-8")
    res = _call(tmp_path, "read_file", {"path": "tests/ISSUE.md"})
    assert res.ok and "the bug" in res.output and "this is ISSUE.md" in res.output
    (tmp_path / "tests" / "ISSUE.md").parent.joinpath("sub").mkdir()
    (tmp_path / "tests" / "sub" / "NOTES.md").write_text("a", encoding="utf-8")
    (tmp_path / "NOTES.md").write_text("b", encoding="utf-8")
    res = _call(tmp_path, "read_file", {"path": "docs/NOTES.md"})  # two candidates: no guess
    assert not res.ok and "It exists at" in res.output


def test_33_delete_of_a_missing_file_is_done_unless_one_exists_elsewhere(tmp_path):
    res = _call(tmp_path, "delete_file", {"path": "todos.json"})
    assert res.ok and "nothing to delete" in res.output
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "todos.json").write_text("[]", encoding="utf-8")
    res = _call(tmp_path, "delete_file", {"path": "todos.json"})
    assert not res.ok and "data/todos.json" in res.output and (tmp_path / "data" / "todos.json").exists()


# --- 34: bash habits in PowerShell: /dev/null, python -c "..." with \" over several lines ------------------------------

def test_34_powershell_script_text():
    from app.tools.shell_tools import ps_script
    s = ps_script("cd x 2>/dev/null; ls &>/dev/null; echo a >/dev/null", False)
    assert "/dev/null" not in s and "2>$null" in s and "*>$null" in s and ">$null" in s
    cmd = 'cd . && python -c "\nimport os\nprint(\\"a && b\\")\n"'
    s = ps_script(cmd, False)
    assert "$__py1 = @'\n" in s and 'import os\nprint("a && b")' in s and "$__py1 | python -X utf8 -" in s
    assert s.count("if ($__s)") == 1  # the && inside the code is no chain operator
    assert 'python -c "print(1+1)"' in ps_script('python -c "print(1+1)"', False)  # simple: as written


@pytest.mark.skipif(sys.platform != "win32" or not shutil.which("powershell"), reason="Windows PowerShell only")
def test_34_powershell_runs_them(tmp_path):
    from app.tools.shell_tools import ps_script
    cases = {
        'cd nowhere 2>/dev/null; mkdir -p e2e && cd e2e && echo inside': (0, "inside"),
        '$env:K = "s3"; python -c "\nimport os\nn = \\"<b>Öz</b>\\"\nprint(f\'{n} {os.environ[\\"K\\"]}\')\n"':
            (0, "<b>Öz</b> s3"),
        'python -c "\nimport sys\nsys.exit(3)\n"': (3, ""),
    }
    for i, (cmd, (code, out)) in enumerate(cases.items()):
        f = tmp_path / f"c{i}.ps1"
        f.write_text(ps_script(cmd, False), encoding="utf-8-sig")
        r = subprocess.run(["powershell", "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-File", str(f)], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60)
        assert r.returncode == code and out in r.stdout, (cmd, r.stdout, r.stderr)


# --- 35: checks write on a copy, never on the delivered data ------------------------------------------------------------

def test_35_work_rules_say_try_on_a_copy():
    from app.agents.prompts import WORK_RULES
    assert "never on the data you deliver" in WORK_RULES
