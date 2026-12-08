"""write_file / edit_file read the file text wherever a model puts it (any provider, local or cloud, native or text
calls) and never empty an existing file. Benchmark round 2026-12-05: a file was cut to 0 bytes and reported as
written, new files were refused 6 times as "empty", and 75 edits were refused although the model sent blocks."""
import asyncio

from app.agents.trace import events
from app.tools.registry import TOOLS, ToolContext, split_args, unwrap_content_tag

CODE = "def add(a, b):\n    return a + b\n"


def ctx(tmp_path):
    return ToolContext("t", tmp_path, "full", asyncio.Event())


def write(tmp_path, args, body="", c=None):
    return asyncio.run(TOOLS["write_file"].fn(c or ctx(tmp_path), args, body))


def edit(tmp_path, args, body="", c=None):
    f = tmp_path / "m.py"
    f.write_text(CODE, encoding="utf-8")
    res = asyncio.run(TOOLS["edit_file"].fn(c or ctx(tmp_path), {"path": "m.py", **args}, body))
    return res, f.read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------------------------ write_file
def test_empty_content_never_empties_an_existing_file(tmp_path):
    f = tmp_path / "storage.py"
    f.write_text(CODE, encoding="utf-8")
    res = write(tmp_path, {"path": "storage.py"}, "")
    assert not res.ok and "NOT changed" in res.output
    assert f.read_text(encoding="utf-8") == CODE


def test_empty_content_for_a_new_file_is_refused(tmp_path):
    res = write(tmp_path, {"path": "new.py"}, "   \n")
    assert not res.ok and not (tmp_path / "new.py").exists()


def test_content_under_other_argument_names(tmp_path):
    for i, key in enumerate(("file_content", "code", "text", "contents", "fileContent", "source")):
        name = f"f{i}.py"
        res = write(tmp_path, {"path": name, key: CODE})
        assert res.ok, (key, res.output)
        assert (tmp_path / name).read_text(encoding="utf-8") == CODE, key


def test_native_call_with_another_content_key(tmp_path):
    args, body = split_args("write_file", {"path": "n.py", "file_content": CODE})
    res = write(tmp_path, args, body)
    assert res.ok and (tmp_path / "n.py").read_text(encoding="utf-8") == CODE


def test_a_file_name_under_file_is_not_taken_as_content(tmp_path):
    res = write(tmp_path, {"path": "x.py", "file": "x.py"})
    assert not res.ok and not (tmp_path / "x.py").exists()


def test_argument_tag_wrappers_are_removed(tmp_path):
    for i, body in enumerate((f"<content>\n{CODE}</content>", f'<parameter name="content">{CODE}</parameter>',
                              f"<parameter=content>\n{CODE}</parameter>",
                              f'<argument key="content" type="string">{CODE}</argument>',
                              f"<content>\n{CODE}")):  # opened, never closed (the call was cut)
        name = f"w{i}.py"
        res = write(tmp_path, {"path": name}, body)
        assert res.ok, (body, res.output)
        assert (tmp_path / name).read_text(encoding="utf-8") == CODE, body


def test_real_markup_is_left_as_it_is():
    for text in ("<body>\n<p>hi</p>\n</body>\n", "<content>a</content>\n<content>b</content>\n",
                 "<code>x</code>\n"):
        assert unwrap_content_tag(text) == text


# ------------------------------------------------------------------------------------------------------- edit_file
BLOCK = "<<<<<<< SEARCH\n    return a + b\n=======\n    return a - b\n>>>>>>> REPLACE"


def test_blocks_under_another_argument_name(tmp_path):
    for key in ("content", "code", "diff", "patch", "text"):
        res, text = edit(tmp_path, {key: BLOCK})
        assert res.ok and "a - b" in text, (key, res.output)


def test_blocks_escaped_twice_on_one_line(tmp_path):
    res, text = edit(tmp_path, {}, BLOCK.replace("\n", "\\n"))
    assert res.ok and "a - b" in text, res.output
    res, text = edit(tmp_path, {"content": BLOCK.replace("\n", "\\n")})
    assert res.ok and "a - b" in text, res.output


def test_blocks_in_an_argument_tag(tmp_path):
    res, text = edit(tmp_path, {}, f"<content>\n{BLOCK}\n</content>")
    assert res.ok and "a - b" in text, res.output


def test_other_dividers_between_search_and_replace(tmp_path):
    for div in ("-------", "+++++++", "REPLACE:", "### REPLACE"):
        res, text = edit(tmp_path, {}, BLOCK.replace("=======", div))
        assert res.ok and "a - b" in text, (div, res.output)


def test_a_repeated_broken_edit_points_to_old_and_new(tmp_path):
    c = ctx(tmp_path)
    broken = "<<<<<<< SEARCH\n    return a + b\n    return a - b\n"
    # v1.0.0 (Y10): one block without its ======= line is split where the file's text ends
    first, text = edit(tmp_path, {}, broken, c)
    assert first.ok and "return a - b" in text and "return a + b" not in text
    broken = "<<<<<<< SEARCH\n    return x * y\n    return x / y\n"  # not in the file: still refused
    first, _ = edit(tmp_path, {}, broken, c)
    second, _ = edit(tmp_path, {}, broken, c)
    assert not first.ok and "same edit that failed before" not in first.output
    assert not second.ok and "same edit that failed before" in second.output


# ----------------------------------------------------------------------------------------------------------- trace
def test_trace_keeps_the_whole_file_tool_error_and_what_was_received():
    step = {"t0": 1.0, "kind": "file", "title": "m.py", "status": "error",
            "data": {"tool": "edit_file", "args": {"path": "m.py"}, "output": "No edit found.\nSecond line here",
                     "received": {"keys": ["path"], "chars": 12, "body": "<<<<<<< SEARCH"}}}
    ev = [e for e in events([step], None) if e["type"] == "step"][0]
    assert "Second line here" in ev["error"]
    assert ev["received"]["body"] == "<<<<<<< SEARCH"
