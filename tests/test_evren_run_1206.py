"""Bugs the real EVREN run of 2026-12-06 (after the Verification Engine) showed, fixed for every provider:

- skill_git: shell="git" with command="init" started "init" as a program ("not installed"), dozens of times;
  a quoted program path in PowerShell ("D:\\Program Files\\Git\\cmd\\git.exe" init) is a parse error there.
- fix_python: "run the tests and show they pass" was answered after running the test file as a plain script (no test
  ran); the status block said so, but the model was never sent back to run them."""
import asyncio
import shutil
import sys
from pathlib import Path

import pytest

from app.tools.registry import TOOLS, ToolContext  # first: registry loads the tool modules
from app.tools import shell_tools


def _ctx(root: Path) -> ToolContext:
    return ToolContext("t", root, "full", asyncio.Event())


@pytest.mark.skipif(not shutil.which("git"), reason="git not installed")
def test_a_program_named_as_the_shell_runs_with_its_arguments(tmp_path):
    res = asyncio.run(TOOLS["run"].fn(_ctx(tmp_path), {"shell": "git"}, "init -b main"))
    assert res.ok, res.output
    assert (tmp_path / ".git").is_dir()
    res = asyncio.run(TOOLS["run"].fn(_ctx(tmp_path), {"shell": "git"}, "git status"))  # already starting with it
    assert res.ok, res.output


@pytest.mark.skipif(sys.platform != "win32", reason="PowerShell call operator")
def test_a_quoted_program_path_in_powershell_gets_the_call_operator(tmp_path):
    argv = shell_tools.build_argv(_ctx(tmp_path), "powershell", '"C:\\Program Files\\Git\\cmd\\git.exe" init')
    script = Path(argv[-1]).read_text(encoding="utf-8-sig")
    assert '& "C:\\Program Files\\Git\\cmd\\git.exe" init' in script
    argv = shell_tools.build_argv(_ctx(tmp_path), "powershell", '& "C:\\x\\a.exe" b\n"just a string"')
    script = Path(argv[-1]).read_text(encoding="utf-8-sig")
    assert '& & ' not in script and '\n"just a string"' in script  # a plain string line is left alone


@pytest.mark.skipif(not shutil.which("git") or sys.platform != "win32", reason="git on Windows")
def test_the_quoted_git_path_really_runs(tmp_path):
    exe = shutil.which("git")
    res = asyncio.run(TOOLS["run"].fn(_ctx(tmp_path), {"shell": "powershell"}, f'"{exe}" --version'))
    assert res.ok and "git version" in res.output, res.output


def test_the_tests_not_run_note_guessed_from_the_request_words_is_gone():
    # Sorun 12 (2026-12-09): "run the tests" read out of the request's words sent finished work back; only measured
    # facts send an answer back now (a failing command stays open through the test evidence and the status block).
    src = (Path(__file__).parent.parent / "backend/app/agents/orchestrator.py").read_text(encoding="utf-8")
    assert "tests_nudged = True" not in src and "ai_note_tests_not_run" not in src
