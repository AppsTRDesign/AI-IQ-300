import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def cli(tmp, *args):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    return subprocess.run([sys.executable, str(HERE / "todo_cli.py"), *args], cwd=tmp, capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=30)


@pytest.fixture
def tmp(tmp_path):
    return tmp_path


def test_add_and_list(tmp):
    assert cli(tmp, "add", "Süt al").returncode == 0
    assert cli(tmp, "add", "Kod yaz").returncode == 0
    out = cli(tmp, "list").stdout
    lines = [ln for ln in out.splitlines() if ln.strip()]
    assert lines == ["1. [ ] Süt al", "2. [ ] Kod yaz"]


def test_storage_is_json_list(tmp):
    cli(tmp, "add", "a")
    data = json.loads((tmp / "todos.json").read_text(encoding="utf-8"))
    assert data == [{"text": "a", "done": False}]


def test_done_marks_item(tmp):
    cli(tmp, "add", "a")
    cli(tmp, "add", "b")
    assert cli(tmp, "done", "2").returncode == 0
    assert "2. [x] b" in cli(tmp, "list").stdout


def test_remove_renumbers(tmp):
    for t in ("a", "b", "c"):
        cli(tmp, "add", t)
    assert cli(tmp, "remove", "1").returncode == 0
    lines = [ln for ln in cli(tmp, "list").stdout.splitlines() if ln.strip()]
    assert lines == ["1. [ ] b", "2. [ ] c"]


def test_bad_number_exit_1_stderr(tmp):
    cli(tmp, "add", "a")
    r = cli(tmp, "done", "5")
    assert r.returncode == 1 and r.stderr.strip()
    r = cli(tmp, "remove", "0")
    assert r.returncode == 1 and r.stderr.strip()


def test_list_empty(tmp):
    r = cli(tmp, "list")
    assert r.returncode == 0 and r.stdout.strip() == ""


def test_help_works(tmp):
    r = cli(tmp, "--help")
    assert r.returncode == 0 and "add" in r.stdout
