"""Stabilization 2026-12-06 (user: plan the reads, do not read part by part): a small file comes whole whatever
range is asked (lines 50-100, then "the rest: 101-300" was one model round trip per part), and several ranges of a
big file come in ONE call (lines="1-80,200-260")."""
import asyncio

from app.tools.registry import TOOLS, ToolContext


def _ctx(tmp_path, limit=20000):
    c = ToolContext("t", tmp_path, "full", asyncio.Event())
    c.read_limit = limit
    return c


def _read(c, **args):
    return asyncio.run(TOOLS["read_file"].fn(c, args, ""))


def test_a_small_file_comes_whole_when_a_range_is_asked(tmp_path):
    (tmp_path / "s.py").write_text("\n".join(f"line {i}" for i in range(1, 301)), encoding="utf-8")
    res = _read(_ctx(tmp_path), path="s.py", lines="50-100")
    assert res.ok and "the whole file (300 lines)" in res.output
    assert "line 1\n" in res.output and "line 300" in res.output and "the rest:" not in res.output


def test_a_big_file_keeps_the_range_and_names_the_rest(tmp_path):
    (tmp_path / "b.py").write_text("\n".join(f"line {i} " + "x" * 90 for i in range(1, 2001)), encoding="utf-8")
    res = _read(_ctx(tmp_path), path="b.py", lines="50-100")
    assert res.ok and "lines 50-100 of 2000" in res.output and "the whole file" not in res.output


def test_several_ranges_in_one_call(tmp_path):
    (tmp_path / "b.py").write_text("\n".join(f"line {i} " + "x" * 90 for i in range(1, 2001)), encoding="utf-8")
    res = _read(_ctx(tmp_path), path="b.py", lines="10-12, 1500-1502")
    assert res.ok
    assert "lines 10-12 of 2000" in res.output and "lines 1500-1502 of 2000" in res.output
    assert "line 11 " in res.output and "line 1501 " in res.output and "line 13 " not in res.output


def test_several_ranges_of_a_small_file_give_it_once(tmp_path):
    (tmp_path / "s.py").write_text("\n".join(f"line {i}" for i in range(1, 101)), encoding="utf-8")
    res = _read(_ctx(tmp_path), path="s.py", lines="1-10,50-60")
    assert res.ok and res.output.count("line 55\n") == 1 and "the whole file (100 lines)" in res.output


def test_a_range_of_a_file_already_read_whole_stays_a_range(tmp_path):
    (tmp_path / "s.py").write_text("\n".join(f"line {i}" for i in range(1, 101)), encoding="utf-8")
    c = _ctx(tmp_path)
    assert _read(c, path="s.py").ok
    res = _read(c, path="s.py", lines="40-42")
    assert res.ok and "lines 40-42 of 100" in res.output and "the whole file" not in res.output


def test_a_comma_between_two_numbers_is_still_one_range(tmp_path):
    (tmp_path / "b.py").write_text("\n".join(f"line {i} " + "x" * 90 for i in range(1, 2001)), encoding="utf-8")
    res = _read(_ctx(tmp_path), path="b.py", lines="40,42")
    assert res.ok and "lines 40-42 of 2000" in res.output
