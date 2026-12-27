"""Central Verification Engine (stabilization 2026-12-06): every tool's effect is checked after it ran, the same way
for every provider, with one result shape (PASS / PARTIAL / FAILED / UNVERIFIED, findings with code, severity,
expected, actual, message, repairable). One verifier per kind of work:

  file_check       write_file   the file on disk is exactly what was written; it parses (py / json / toml / xml / yaml)
  patch_check      edit_file    the replacement text is in the file, the replaced text is gone, the file parses
  execution_check  run / start  exit code, error text in a "successful" run, a run that never finished
  git_check        run git ...  a commit that made no commit, a branch switch that did not switch, secrets tracked
  image_check      pictures     the file opens as an image of its type, is not blank, has real dimensions
  media_check      audio/video  ffprobe (or the wave reader): streams and duration
  browser_verify   browser      console errors, failed requests, a page that did not load
  workflow_check   workflows    the definition and every run: a run called "ok" with a failed step is not ok
  doc_check        make_doc     (the Document Verification Engine; PDF tables and DOCX pages added here)

Real files, real git repositories and real images are used; nothing is mocked except a forced failure."""
import asyncio
import io
import json
import subprocess
import wave
import zipfile

import pytest

from app.verification import engine
from app.verification import file_check, patch_check, execution_check, git_check, image_check, media_check
from app.verification import browser_verify, workflow_check
from app.tools import doc_check as dc
from app.tools.registry import ToolContext, ToolResult


def codes(r):
    return {f.code for f in r.findings}


def _ctx(tmp_path):
    return ToolContext("t", tmp_path, "full", asyncio.Event())


# ---- one result shape for every verifier ---------------------------------------------------------------------------
def test_every_tool_kind_has_a_verifier():
    for tool in ("write_file", "edit_file", "run", "start", "make_doc", "generate_image", "stock_photo",
                 "edit_video", "generate_video", "animate_image", "text_to_speech", "browser_navigate",
                 "browser_batch", "browser_check"):
        assert engine.verifier_for(tool), tool


def test_the_result_shape_is_shared_with_documents():
    from app.verification.core import Finding, Result
    assert dc.Finding is Finding and issubclass(dc.Result, Result)
    r = Result("FAILED", "file", [Finding("X", "error", "a", "b", "m")])
    assert set(r.to_dict()) >= {"status", "kind", "findings", "checked", "not_checked", "codes"}


# ---- file_check ----------------------------------------------------------------------------------------------------
def test_file_check_compares_the_disk_with_what_was_written(tmp_path):
    p = tmp_path / "a.py"
    p.write_text("x = 1\n", encoding="utf-8")
    assert file_check.verify(p, "x = 1\n").status == "PASS"
    assert "FILE_MISMATCH" in codes(file_check.verify(p, "x = 2\n"))
    assert "FILE_MISSING" in codes(file_check.verify(tmp_path / "none.py", "x"))


@pytest.mark.parametrize("name,text,code", [
    ("b.py", "def f(:\n", "SYNTAX_ERROR"), ("c.json", '{"a": 1,}', "SYNTAX_ERROR"),
    ("d.toml", "a = [1,\n", "SYNTAX_ERROR"), ("e.xml", "<a><b></a>", "SYNTAX_ERROR")])
def test_file_check_parses_known_formats(tmp_path, name, text, code):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    r = file_check.verify(p, text)
    assert r.status == "FAILED" and code in codes(r)


# ---- patch_check ---------------------------------------------------------------------------------------------------
def test_patch_check_sees_the_new_text_and_the_old_text_gone(tmp_path):
    p = tmp_path / "m.py"
    p.write_text("def total(a, b):\n    return a + b\n", encoding="utf-8")
    ok = patch_check.verify(p, [("return a - b", "return a + b")])
    assert ok.status == "PASS"
    bad = patch_check.verify(p, [("return a + b", "return sum((a, b))")])  # the claimed new text is not there
    assert bad.status == "FAILED" and {"PATCH_NEW_MISSING", "PATCH_OLD_STILL_THERE"} <= codes(bad)
    p.write_text("def total(a, b:\n    return a + b\n", encoding="utf-8")
    assert "SYNTAX_ERROR" in codes(patch_check.verify(p, [("x", "return a + b")]))


# ---- execution_check -----------------------------------------------------------------------------------------------
def test_execution_check_reads_exit_code_and_error_text():
    assert execution_check.verify("python x.py", True, "exit_code=0\nhello").status == "PASS"
    assert execution_check.verify("python x.py", False, "exit_code=1\nboom").status == "FAILED"
    r = execution_check.verify("python x.py", True, "exit_code=0\nTraceback (most recent call last):\n  ValueError: x")
    assert r.status == "PARTIAL" and "RUN_ERROR_TEXT" in codes(r)
    r = execution_check.verify("python srv.py", True, "state=running process_id=12 (still running)")
    assert r.status == "UNVERIFIED" and "RUN_NOT_FINISHED" in codes(r)


# ---- git_check -----------------------------------------------------------------------------------------------------
def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-b", "main")
    _git(tmp_path, "config", "user.email", "t@example.com")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "init")
    return tmp_path


def test_git_check_a_commit_that_made_no_commit(repo):
    before = git_check.prepare(repo, "git commit -m again")
    r = git_check.verify(repo, "git commit -m again", True, before)  # exit 0 claimed, nothing new
    assert r.status == "FAILED" and "GIT_NO_NEW_COMMIT" in codes(r)
    (repo / "b.txt").write_text("b", encoding="utf-8")
    _git(repo, "add", ".")
    before = git_check.prepare(repo, "git commit -m b")
    _git(repo, "commit", "-m", "b")
    assert git_check.verify(repo, "git commit -m b", True, before).status == "PASS"


def test_git_check_a_branch_switch_that_did_not_switch(repo):
    _git(repo, "branch", "feature/login")
    before = git_check.prepare(repo, "git checkout -b feature/login")
    r = git_check.verify(repo, "git checkout -b feature/login", False, before)  # "already exists"
    assert r.status == "FAILED" and "GIT_WRONG_BRANCH" in codes(r)
    assert "main" in next(f for f in r.findings if f.code == "GIT_WRONG_BRANCH").actual


def test_git_check_flags_a_tracked_secret(repo):
    (repo / ".env").write_text("KEY=1", encoding="utf-8")
    before = git_check.prepare(repo, "git add .")
    _git(repo, "add", ".")
    r = git_check.verify(repo, "git add .", True, before)
    assert "GIT_SECRET_TRACKED" in codes(r) and r.status in ("PARTIAL", "FAILED")


# ---- image_check ---------------------------------------------------------------------------------------------------
def test_image_check(tmp_path):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (64, 48), "white")
    ImageDraw.Draw(img).rectangle([5, 5, 40, 30], fill="blue")
    img.save(tmp_path / "ok.png")
    assert image_check.verify(tmp_path / "ok.png").status == "PASS"
    Image.new("RGB", (64, 48), "black").save(tmp_path / "blank.png")
    assert "IMAGE_BLANK" in codes(image_check.verify(tmp_path / "blank.png"))
    (tmp_path / "cut.png").write_bytes((tmp_path / "ok.png").read_bytes()[:60])
    assert image_check.verify(tmp_path / "cut.png").status == "FAILED"
    (tmp_path / "fake.jpg").write_bytes((tmp_path / "ok.png").read_bytes())  # a PNG under a .jpg name
    assert "IMAGE_WRONG_TYPE" in codes(image_check.verify(tmp_path / "fake.jpg"))


# ---- media_check ---------------------------------------------------------------------------------------------------
def test_media_check(tmp_path):
    with wave.open(str(tmp_path / "a.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x01\x00" * 8000)
    r = asyncio.run(media_check.verify(tmp_path / "a.wav"))
    assert r.status == "PASS" and abs(r.facts["duration"] - 1.0) < 0.05
    (tmp_path / "v.mp4").write_bytes(b"not a video at all" * 10)
    # without ffprobe (a bare CI runner: the app adds static-ffmpeg's build at start) a video is never called good
    import shutil
    expected = "FAILED" if shutil.which("ffprobe") else "UNVERIFIED"
    assert asyncio.run(media_check.verify(tmp_path / "v.mp4")).status == expected


# ---- browser_verify ------------------------------------------------------------------------------------------------
def test_browser_verify_reads_the_page_report():
    clean = browser_verify.verify("browser_navigate", True, "Opened http://localhost:5173 (200)\n- heading \"Todo\"")
    assert clean.status == "PASS"
    r = browser_verify.verify("browser_navigate", True, "Opened x\n[2 new console error/warning: TypeError: a is null | x]"
                                                         "\n[1 failed request(s): GET /api/items 500]")
    assert r.status == "PARTIAL" and {"BROWSER_CONSOLE_ERROR", "BROWSER_REQUEST_FAILED"} <= codes(r)
    assert browser_verify.verify("browser_navigate", False, "net::ERR_CONNECTION_REFUSED").status == "FAILED"


# ---- workflow_check ------------------------------------------------------------------------------------------------
def test_workflow_check_definition_and_run():
    wf = {"nodes": [{"id": "t", "type": "trigger", "params": {"kind": "manual"}},
                    {"id": "a", "type": "notify", "params": {}}, {"id": "b", "type": "notify", "params": {}}],
          "edges": [{"from": "t", "to": "a", "cond": ""}]}
    d = workflow_check.verify_definition(wf)
    assert "WORKFLOW_NODE_UNREACHABLE" in codes(d)  # b has no way in
    run = {"status": "ok", "nodes": {"t": {"status": "done"}, "a": {"status": "error", "error": "boom"},
                                     "b": {"status": "skipped"}}}
    r = workflow_check.verify_run(wf, run)
    assert r.status == "FAILED" and "WORKFLOW_STEP_FAILED" in codes(r)


# ---- documents: PDF tables, DOCX pages -----------------------------------------------------------------------------
PARA = "Python is a general purpose language with a clear syntax that many teams use for web services and data. "


def _gen(tmp_path, kind, content, name=None):
    from app.tools.docs_gen import generate
    t = tmp_path / (name or f"d.{kind}")
    asyncio.run(generate(kind, content, t, base_dir=tmp_path))
    return t


def test_pdf_tables_are_counted(tmp_path):
    table = "<table><tr><th>Name</th><th>Year</th></tr><tr><td>Python</td><td>1991</td></tr></table>"
    path = _gen(tmp_path, "pdf", f"<h1>T</h1><p>{PARA}</p>{table}<p>{PARA}</p>{table}")
    assert dc.inspect(path, "pdf").tables == 2
    r = dc.verify(path, "pdf", request="A report with at least 3 tables.")
    assert "COUNT_TABLES" in codes(r)


def _app_xml(path, pages, words):
    import re as _re
    buf = io.BytesIO()
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "docProps/app.xml":
                data = _re.sub(rb"<Pages>\d+</Pages>", b"<Pages>%d</Pages>" % pages, data)
                data = _re.sub(rb"<Words>\d+</Words>", b"<Words>%d</Words>" % words, data)
            zout.writestr(item, data)
    path.write_bytes(buf.getvalue())


def test_docx_pages_from_the_file_record(tmp_path):
    # Word / LibreOffice store the laid-out page count in docProps/app.xml together with the word count
    path = _gen(tmp_path, "docx", f"<h1>T</h1><p>{PARA * 3}</p>")
    _app_xml(path, 3, dc.inspect(path, "docx").words)
    f = dc.inspect(path, "docx")
    assert f.pages == 3 and f.pages_source == "file"


def test_a_stale_file_record_is_not_trusted(tmp_path):
    # python-docx's own template says <Pages>1</Pages> <Words>0</Words> for any document
    path = _gen(tmp_path, "docx", f"<h1>T</h1><p>{PARA * 3}</p>")
    _app_xml(path, 1, 0)
    assert dc.inspect(path, "docx").pages_source == "estimate"


def test_docx_pages_estimated_are_never_a_pass(tmp_path):
    import docx
    d = docx.Document()
    for i in range(4):
        d.add_paragraph(PARA * 3)
        if i < 3:
            d.add_page_break()
    d.save(tmp_path / "x.docx")
    f = dc.inspect(tmp_path / "x.docx", "docx")
    assert f.pages_source == "estimate" and 4 <= f.pages <= 5
    far = dc.verify(tmp_path / "x.docx", "docx", request="A one-page note, exactly 1 page.")
    # Sorun 1 (2026-12-09): a count read out of the request is still found, but as a warning (never a FAILED)
    assert far.status == "PARTIAL" and "COUNT_PAGES" in codes(far)  # clearly outside even for an estimate
    near = dc.verify(tmp_path / "x.docx", "docx", request=f"A note of exactly {f.pages} pages.")
    assert near.status == "PARTIAL" and "PAGES_ESTIMATED" in codes(near)  # still never a PASS


# ---- wired into the tool loop --------------------------------------------------------------------------------------
@pytest.fixture
def quiet(monkeypatch):
    from app.agents import tooling
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    return tooling


def test_every_tool_result_carries_its_verification(tmp_path, quiet):
    from app.agents.runstate import Run
    run, ctx = Run(id="r", session={"id": "s"}), _ctx(tmp_path)
    res = asyncio.run(quiet._exec(run, ctx, "write_file", {"path": "a.json"}, '{"a": 1}'))
    assert res.ok and res.data["verification"]["status"] == "PASS"
    res = asyncio.run(quiet._exec(run, ctx, "write_file", {"path": "b.json"}, '{"a": 1,}'))
    assert res.data["verification"]["status"] == "FAILED" and "Verification FAILED" in res.output
    assert ctx.verifications["b.json"]["status"] == "FAILED"


def test_a_git_commit_that_made_nothing_is_not_ok(repo, quiet, monkeypatch):
    from app.agents.runstate import Run
    run, ctx = Run(id="r", session={"id": "s"}), _ctx(repo)

    async def fake_run_tool(*a, **k):  # the shell said "done" without committing anything
        return ToolResult(True, "exit_code=0 state=done\nnothing added", {})
    monkeypatch.setattr(quiet, "_run_tool", fake_run_tool)
    res = asyncio.run(quiet._exec(run, ctx, "run", {"command": "git commit -m x"}, ""))
    assert not res.ok and "GIT_NO_NEW_COMMIT" in json.dumps(res.data["verification"])


# ---- what is not confirmed reaches the status block, the ledger and the workflow run record ------------------------
def test_open_checks_lists_what_is_not_confirmed(tmp_path):
    ctx = _ctx(tmp_path)
    ctx.verifications = {"a.py": {"status": "FAILED", "kind": "patch", "codes": ["PATCH_NEW_MISSING"], "problems": ["x"]},
                         "b.py": {"status": "FAILED", "kind": "file", "codes": ["SYNTAX_ERROR"], "problems": ["y"]},
                         "git commit": {"status": "FAILED", "kind": "execution", "codes": ["GIT_NO_NEW_COMMIT"]},
                         "c.png": {"status": "PASS", "kind": "image", "codes": []},
                         "d.mp4": {"status": "UNVERIFIED", "kind": "media", "codes": ["MEDIA_NOT_CHECKED"]}}
    # syntax rows and commands are counted elsewhere; UNVERIFIED (the app could not look) is not "not done" since
    # FINDINGS3 (it kept models looping over a check they could not change)
    assert set(engine.open_checks(ctx)) == {"a.py"}


def test_a_later_pass_clears_an_earlier_failure(tmp_path, quiet):
    from app.agents.runstate import Run
    run, ctx = Run(id="r", session={"id": "s"}), _ctx(tmp_path)
    asyncio.run(quiet._exec(run, ctx, "write_file", {"path": "b.json"}, '{"a": 1,}'))
    asyncio.run(quiet._exec(run, ctx, "write_file", {"path": "b.json"}, '{"a": 1}'))
    assert ctx.verifications["b.json"]["status"] == "PASS"


def test_the_ledger_keeps_what_verification_did_not_confirm(tmp_path):
    import uuid
    from app.agents import ledger
    sid = uuid.uuid4().hex[:16]
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    bad = {"kind": "tool", "title": "edit", "status": "done", "detail": "",
           "data": {"tool": "edit_file", "path": "m.py", "output": "x",
                    "verification": {"status": "FAILED", "codes": ["PATCH_NEW_MISSING"]}}}
    ledger.record(sid, tmp_path, request="r", answer="a", status="ok", steps=[bad], files=[], commands=[], todos=[])
    assert ledger.load(sid)["verifications"]["m.py"]["status"] == "FAILED"
    assert "Not confirmed by verification" in ledger.view(sid)
    good = {**bad, "data": {**bad["data"], "verification": {"status": "PASS", "codes": []}}}
    ledger.record(sid, tmp_path, request="r", answer="a", status="ok", steps=[good], files=[], commands=[], todos=[])
    assert "m.py" not in ledger.load(sid)["verifications"]


def test_a_workflow_run_with_a_failed_step_is_recorded_as_failed(monkeypatch):
    from app.workflows import engine as wf_engine
    saved = {}
    monkeypatch.setattr(wf_engine.store, "save_run", lambda r: saved.update(r))
    monkeypatch.setattr(wf_engine.store, "patch_state", lambda *a, **k: None)
    monkeypatch.setattr(wf_engine.store, "files_dir", lambda wid: None)
    monkeypatch.setattr(wf_engine.bus, "publish", lambda *a, **k: None)
    monkeypatch.setattr(wf_engine, "_publish_node", lambda *a, **k: None)
    wf = {"id": "w", "name": "w", "nodes": [{"id": "t", "type": "trigger", "params": {"kind": "manual"}},
                                            {"id": "a", "type": "notify", "params": {}}],
          "edges": [{"from": "t", "to": "a", "cond": ""}]}

    async def boom(wf, node, *a):
        if node["type"] != "trigger":
            raise RuntimeError("boom")
        return {"output": ""}
    monkeypatch.setattr(wf_engine, "_exec", boom)
    run = {"id": "r1", "workflow_id": "w", "trigger": {}, "status": "running",
           "nodes": {n["id"]: {"status": "waiting"} for n in wf["nodes"]}}
    asyncio.run(wf_engine._run(wf, run, asyncio.Event()))
    assert saved["status"] == "error" and saved["verification"]["status"] == "FAILED"
    assert "WORKFLOW_STEP_FAILED" in saved["verification"]["codes"]
