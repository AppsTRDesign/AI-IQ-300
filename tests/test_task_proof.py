import asyncio
import io
import json
import time
import zipfile

import pytest
from app.agents import task_record
from app.agents.evidence import Evidence
from app.agents.runstate import Run, _step
from app.agents.tooling import todo_states
from app.tools import android_assets, task_scratch
from app.tools import task_proof as proof
from app.tools.registry import TOOLS, ToolContext, ToolResult


@pytest.fixture
def ctx(tmp_path):
    return ToolContext("one", tmp_path.resolve(), "full", asyncio.Event())


def test_contract_shell(ctx):
    def call(body):
        ctx.cancel = asyncio.Event()
        return asyncio.run(TOOLS["run"].fn(ctx, {"shell": "python", "expected_outputs": ["a.txt"]}, body))
    file = ctx.root / "a.txt"
    file.write_bytes(b"old")
    for command in ("print('done')", "open('other.txt','wb').write(b'new')", "open('a.txt','wb').close()"):
        assert not call(command).ok
    assert call("open('a.txt','wb').write(b'new')").ok
    file.unlink()
    file.mkdir()
    assert not call("print('done')").ok


def test_assembly_is_not_execution(ctx):
    ctx.goal = "Build test APK and run on device"
    app = ctx.root / "app"
    (app / "src/main").mkdir(parents=True)
    (app / "src/main/AndroidManifest.xml").write_text("manifest")
    cmd = "./gradlew :app:assembleDebugAndroidTest"
    jobs = proof.plan(ctx, {}, cmd)
    apk = app / "build/outputs/apk/androidTest/debug/app-debug-androidTest.apk"
    apk.parent.mkdir(parents=True)
    with zipfile.ZipFile(apk, "w") as z:
        z.writestr("AndroidManifest.xml", "manifest")
    errors, results = asyncio.run(proof.finish(ctx, jobs, True))
    assert not errors and results[0]["stage"] == "test_apk"
    run = Run("one", {"id": "x"})
    run.proofs = ctx.proofs
    run.todos = [{"content": "Cihazda test et", "status": "completed"}]
    assert todo_states(run, 0)[0]["state"] == "completed"  # not tried yet is no fault; only a failed check opens the item again
    assert not proof.gaps(run)
    proof.record(ctx, "device", app, [], "FAILED")
    run.todos[0]["kind"] = "test"
    assert todo_states(run, 0)[0]["state"] == "pending" and proof.gaps(run)
    assert asyncio.run(proof.finish(ctx, proof.plan(ctx, {}, cmd), True))[0]


def report(ctx, text, *, fail=False, skip=False, device=False, cases=True, ok=True):
    module = ctx.root / "app"
    folder = module / "src" / ("androidTest" if device else "test")
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "Calc.kt").write_text("package p\nclass Calc { @Test fun checkIt() {" + text + "} }", encoding="utf-8")
    task = "connectedDebugAndroidTest" if device else "testDebugUnitTest"
    jobs = proof.plan(ctx, {}, f"gradle :app:{task}")
    dest = module / "build" / ("outputs/androidTest-results/connected/debug" if device else "test-results/" + task)
    dest.mkdir(exist_ok=True, parents=True)
    node = "<failure/>" if fail else "<skipped/>" if skip else ""
    case = f'<testcase classname="p.Calc" name="checkIt">{node}</testcase>' if cases else ""
    time.sleep(0.02)  # a report as long as the last one counts as new by its time, which Windows moves on every 16 ms
    (dest / "TEST-p.Calc.xml").write_text(f"<testsuite>{case}</testsuite>")
    return asyncio.run(proof.finish(ctx, jobs, ok))


@pytest.mark.parametrize("body,opts", [("", {}), ("// check(x)\n", {}), ('println("assertEquals(1,2)")', {}),
                                       ("check(true)", {}), ("check(x)", {"skip": True}),
                                       ("check(x)", {"cases": False}), ("check(x)", {"ok": False})])
def test_no_green_for_placeholder(ctx, body, opts):
    _, rows = report(ctx, body, **opts)
    assert rows[0]["state"] == "FAILED"


def test_behavior_survives_rewrite(ctx):
    report(ctx, 'onDigit("2"); onOperator("+"); onDigit("3"); onOperator("="); assertEquals("5", display)', fail=True)
    errors, _ = report(ctx, 'onDigit("2"); assertEquals("2",display)')
    assert "Missing previous" in str(errors)
    errors, rows = report(ctx, 'onView(btn_2).perform(click()); onView(btn_add).perform(click()); '
                          'onView(btn_3).perform(click()); onView(btn_equals).perform(click()); '
                          'onView(display).check(matches(withText("5")))', device=True)
    assert not errors and rows[0]["state"] == "PASSED"
    assert ctx.proofs[f"{ctx.root / 'app'}|coverage"]["state"] == "PASSED"


def test_changes_scoped_to_stage(ctx):
    report(ctx, "assertEquals(1, value)")
    report(ctx, "assertEquals(1, value)", device=True)
    module = ctx.root / "app"
    (module / "src/test/Calc.kt").write_text("changed")
    proof.refresh(ctx.proofs)
    assert ctx.proofs[f"{module}|unit"]["state"] == "STALE"
    assert ctx.proofs[f"{module}|device"]["state"] == "PASSED"
    evidence = Evidence()
    evidence.record("npm run build", False, "bad", 0)
    evidence.record("cat index.html", True, "ok", 0)
    assert evidence.open_failures()
    evidence.record("npm run build", True, "ok", 1)
    assert not evidence.open_failures()


@pytest.mark.parametrize("file,tool", [("item.docx", "read_document"), ("index.html", "browser_navigate"),
                                        ("sample.mp4", "inspect_media")])
def test_use_requires_observation(ctx, file, tool):
    path = ctx.root / file
    path.write_bytes(b"v1")
    ctx.goal = "test"
    proof.observe(ctx, "write_file", {}, "", ToolResult(True, "ok"), [file])
    assert {r["state"] for r in ctx.proofs.values()} == {"PENDING", "PASSED"}
    proof.observe(ctx, tool, {"path": file}, "", ToolResult(True, "ok"), [])
    assert all(r["state"] == "PASSED" for r in ctx.proofs.values())
    path.write_bytes(b"new version")
    proof.refresh(ctx.proofs)
    assert all(r["state"] == "STALE" for r in ctx.proofs.values())


def test_resume_receipts(ctx):
    run = Run("one", {"id": "x"})
    calls, saved = [], []
    run.save_progress = lambda: saved.append(json.dumps(run.receipts))
    async def perform(ctx, args, body):
        calls.append(body)
        return ToolResult(True, "ok")
    file = ctx.root / "item.txt"
    file.write_text("one")
    for name, args in [("write_file", {"path": file.name}), ("fetch_url", {"save": file.name}),
                       ("mcp", {"tool": "send_message"})]:
        asyncio.run(task_record.invoke(run, ctx, name, args, "payload", perform))
        resumed = Run("two", {"id": "x"})
        resumed.receipts = json.loads(saved[-1])
        resumed.resumed_keys = set(resumed.receipts)
        r = asyncio.run(task_record.invoke(resumed, ctx, name, args, "payload", perform))
        assert r.data["replayed"]
    assert len(calls) == 3 and "payload" not in saved[-1]
    file.write_text("another")
    assert not task_record.replay(resumed, ctx, task_record.receipt_key("write_file", {"path": file.name}, "payload"))


def test_budget_and_delivery(ctx):
    run = Run("one", {"id": "x"})
    run.token_cap = 1000
    run.prompt_est = 350
    run.perf["turns"] = [{"in_tokens": 200, "out_tokens": 100}]
    assert task_record.limit_request(run, [], {"max_tokens": 4000})["max_tokens"] <= 350
    run.prompt_est = 800
    with pytest.raises(task_record.TaskBudgetStop):
        task_record.limit_request(run, [], {})
    run.todos = [{"content": "test", "status": "pending"}]
    run.steps = [{"title": "bad", "status": "error", "kind": "run"}]
    ctx.files_changed = ["file.txt"]
    result = task_record.record(run, ctx, "tr")
    assert result["open"] == ["test"] and result["files"] == ["file.txt"] and result["failed"][0]["text"] == "bad"
    assert all(x in result["text"] for x in ("bad", "file.txt", "test"))
    run.steps.append({"title": "bad", "status": "done", "kind": "run"})
    assert not task_record.record(run, ctx, "tr")["failed"]  # it went well later


def test_user_event_distinct_from_model(ctx):
    run = Run("one", {"id": "x"})
    _step(run, "note", "agent", "done", "stop")
    _step(run, "note", "steer", "done", "stop")
    assert len(run.steps) == 2 and run.steps[-1]["data"]["role"] == "user"
    run.cancel_requested = 1
    _step(run, "download", "zip", "done")
    from types import SimpleNamespace
    task_record.end_activity(run, ctx, "cancelled", SimpleNamespace(procs={}))
    assert run.steps[-2]["status"] == "done"
    assert run.steps[-1]["data"]["result"] == "cancelled"


def test_scratch(ctx):
    other = ToolContext("two", ctx.root, "full", asyncio.Event())
    a, b = [task_scratch.script(c, "abc", ".py", "utf-8") for c in (ctx, other)]
    assert a.parent != b.parent
    user = a.with_name("user")
    user.write_text("mine")
    task_scratch.cleanup(ctx)
    assert not a.exists() and user.read_text() == "mine" and b.exists()
    assert task_scratch.unsafe_cleanup(r"Remove-Item C:\temp_wrap -Recurse -Force")


def test_assets(ctx):
    from PIL import Image
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30"><rect width="30" height="30"/></svg>'
    files = android_assets.icons(svg, True, True)
    assert len(files) == 17
    for d, size in zip(("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"), (48, 72, 96, 144, 192)):
        for key in ("ic_launcher", "ic_launcher_round"):
            with Image.open(io.BytesIO(files[f"mipmap-{d}/{key}.png"])) as image:
                assert image.size == (size, size)
    with pytest.raises(ValueError):
        android_assets.icons(b'<svg><image href="file:///xyz"/></svg>', True, True)
    for name in android_assets.WRAPPER:
        p = ctx.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"gradle-wrapper.jar")
    with pytest.raises(zipfile.BadZipFile):
        android_assets.validate_wrapper(ctx.root, "8.13")


def test_calculator_inputs_and_recovery():
    import operator

    from app.tools.calculator_checks import KEYS, exercise
    state = {"display": "0", "op": None}
    functions = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}
    keyboard = {"NUMPAD_MULTIPLY": "*", "NUMPAD_DIVIDE": "/", "NUMPAD_ADD": "+", "NUMPAD_SUBTRACT": "-",
                "CLEAR": "C", "ENTER": "=", "NUMPAD_DOT": ","}
    async def send(method, operation):
        label, code = KEYS[operation]
        key = ({"×": "*", "÷": "/"}.get(label, label) if method == "buttons" else keyboard.get(code, code))
        if key == "C":
            state.update(display="0", op=None)
        elif key in functions:
            state.update(left=float(state["display"].replace(",", ".")), op=functions[key], display="0")
        elif key == "=":
            try:
                state["display"] = format(state["op"](state["left"], float(state["display"])), "g")
            except ZeroDivisionError:
                state["display"] = "Sıfıra bölünemez"
            state["op"] = None
        else:
            state["display"] = state["display"] + key if "," in state["display"] or key == "," else key
    async def display():
        return state["display"]
    checks = asyncio.run(exercise(send, display))
    assert len(checks) == 16 and all(r["ok"] for r in checks)


def test_mcp_native_contract(ctx):
    from app.tools.registry import split_args
    args, cmd = split_args("run", {"command": "echo ok", "expected_outputs": ["a.txt", "b.txt"]})
    assert len(proof.plan(ctx, args, cmd)[0][2]) == 2
    args, action = split_args("mobile_env", {"action": "generate_icons", "adaptive": True, "round": True})
    assert action == "generate_icons" and args["round"] == "true"


def test_checkpoint_between_mutations(ctx, monkeypatch):
    from app.agents import continuity
    monkeypatch.setattr(continuity.sessions, "path", lambda *args, **kwargs: ctx.root)
    run = Run("one", {"id": "x"})
    run.user_msg_id = 31
    run.todos = [{"content": "launch", "status": "pending"}]
    run.save_progress = lambda: continuity._checkpoint(run, [], 0, "build and launch")
    async def save_file(ctx, args, body):
        (ctx.root / args["path"]).write_text(body)
        ctx.files_changed.append(args["path"])
        return ToolResult(True, "ok")
    asyncio.run(task_record.invoke(run, ctx, "write_file", {"path": "a.txt"}, "abc", save_file))
    state = continuity.resumable_checkpoint("x", 31)
    assert state["receipts"] and state["files"] == ["a.txt"] and state["todos"] == run.todos
    with monkeypatch.context() as m:  # a newer request of the user replaces it
        m.setattr(continuity.db, "query", lambda sql, args=(): [{"meta": "{}"}])
        assert not continuity.resumable_checkpoint("x")
    async def interrupted(*args):
        raise asyncio.CancelledError
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(task_record.invoke(run, ctx, "google", {"method": "POST"}, "secret", interrupted))
    state = continuity.resumable_checkpoint("x", 31)
    assert any(r.get("pending") for r in state["receipts"].values())
    assert "secret" not in json.dumps(state["receipts"])


def test_input_guard_runs_before_provider(monkeypatch):
    from app.agents import streaming
    run = Run("one", {"id": "x"})
    run.token_cap = 600
    monkeypatch.setattr(streaming.router, "stream_chat", lambda *a, **kw: pytest.fail("oversized call sent"))
    with pytest.raises(task_record.TaskBudgetStop):
        asyncio.run(streaming._stream_turn(run, "mock", [{"role": "user", "content": "word " * 900}], [], {}))


def test_rollback_preserves_user_file(ctx, monkeypatch):
    path = ctx.root / "a"
    path.write_bytes(b"before")
    original = android_assets.replace
    def fail_second(path, data, mode):
        if path.name == "b":
            raise OSError("busy")
        original(path, data, mode)
    monkeypatch.setattr(android_assets, "replace", fail_second)
    with pytest.raises(OSError):
        asyncio.run(android_assets.publish(ctx, ctx.root, {"a": b"after", "b": b"second"}))
    assert path.read_bytes() == b"before" and not ctx.files_changed


def test_unchanged_report_cannot_pass(ctx):
    report(ctx, "assertEquals(42, result)")
    jobs = proof.plan(ctx, {}, "gradle testDebugUnitTest")
    errors, results = asyncio.run(proof.finish(ctx, jobs, True))
    assert errors and results[0]["state"] == "FAILED"


def test_deleted_assertion_is_pending_even_if_count_is_unchanged(ctx):
    report(ctx, 'assertEquals(42, actual)', fail=True)
    errors, _ = report(ctx, 'assertNotNull(actual)')
    assert "Missing previous test behavior" in str(errors)
    assert not report(ctx, 'assertEquals(42, actual)')[0]


def test_wrong_version_detected(ctx):
    for name in android_assets.WRAPPER:
        path = ctx.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("gradle-wrapper.jar")
    with zipfile.ZipFile(ctx.root / android_assets.WRAPPER[2], "w") as archive:
        archive.writestr("org/gradle/wrapper/GradleWrapperMain.class", b"\xca\xfe\xba\xbe")
    (ctx.root / android_assets.WRAPPER[3]).write_text("distributionUrl=https://example.org/gradle-8.8-bin.zip")
    with pytest.raises(ValueError, match="version"):
        android_assets.validate_wrapper(ctx.root, "8.13")


def test_launcher_manifest_and_repeat(ctx):
    module = ctx.root / "app/src/main"
    module.mkdir(parents=True)
    manifest = module / "AndroidManifest.xml"
    manifest.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
                        '<application android:theme="@style/AppTheme" /></manifest>')
    (ctx.root / "icon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30">'
                                       '<rect width="30" height="30"/></svg>')
    result = asyncio.run(android_assets.generate(ctx, "generate_icons", {"project": "."}))
    assert result.ok and len(result.data["files"]) == 18
    assert 'android:roundIcon="@mipmap/ic_launcher_round"' in manifest.read_text()
    assert 'android:theme="@style/AppTheme"' in manifest.read_text()
    repeated = asyncio.run(android_assets.generate(ctx, "generate_icons", {"project": "."}))
    assert repeated.ok and not repeated.data["changed"]


def test_launch_matches_installed_build(ctx):
    module = ctx.root / "app"
    module.mkdir()
    apk = module / "debug.apk"
    apk.write_bytes(b"version 1")
    (module / "output-metadata.json").write_text('{"applicationId":"org.example.calc"}')
    proof.record(ctx, "build", module, [apk], "PASSED")
    proof.record(ctx, "launch", module, [], "PENDING")
    result = ToolResult(True, "ok")
    proof.observe(ctx, "mobile_env", {"path": "app/debug.apk"}, "install", result, [])
    proof.observe(ctx, "mobile_env", {"package": "org.other"}, "launch", result, [])
    assert ctx.proofs[f"{module}|launch"]["state"] == "PENDING"
    proof.observe(ctx, "mobile_env", {"package": "org.example.calc"}, "launch", result, [])
    assert ctx.proofs[f"{module}|launch"]["state"] == "PASSED"
    apk.write_bytes(b"version 2 changed")
    proof.refresh(ctx.proofs)
    assert ctx.proofs[f"{module}|launch"]["state"] == "STALE"
