"""Regression coverage for provider-independent tool safeguards."""
import asyncio
import io
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from app import netwatch
from app.agents import tooling, trace
from app.tools import android_assets, android_project, command_checks, mobile, web_tools
from app.tools.registry import TOOLS, ToolContext, ToolResult, invalid_call


@pytest.fixture
def ctx(tmp_path):
    return ToolContext("p1", tmp_path.resolve(), "full", asyncio.Event())


def call(ctx, tool, body="", **kwargs):
    return asyncio.run(TOOLS[tool].fn(ctx, kwargs, body))


def test_trace_offers_and_outcomes(ctx, monkeypatch):
    async def invoke(*args):
        return ToolResult(False, "private")

    monkeypatch.setattr(tooling, "_exec", invoke)
    monkeypatch.setattr(tooling, "todo_line", lambda run: "")
    monkeypatch.setattr(tooling, "_auto_todo", lambda *args: None)
    monkeypatch.setattr(tooling, "reconcile_documents", lambda *args: False)
    audit = {"offered": ["run", "read_file"], "filtered": {"start": "scope"}, "calls": []}
    run = SimpleNamespace(tool_offer=audit)
    asyncio.run(tooling._run_jobs(run, ctx, [("run", {}, "private")], None, {}))
    event = trace.events([], {"turns": [{"tool_offer": audit}]})[0]
    assert "private" not in str(event)
    assert event["tool_offer"]["calls"] == [{"tool": "run", "offered": True, "ok": False, "cached": False}]


def test_misrouted_and_confused_commands(ctx):
    result = call(ctx, "run", "fetch_url url=https://example.org/test.zip save=x.zip")
    assert not result.ok and '"url"' in result.output and '"save"' in result.output
    assert invalid_call("fetch_url", {"url": "not a url"}, "")
    assert invalid_call("run", {"argv": "broken"}, "echo not permitted")
    assert not call(ctx, "run", "mkdir a copy b c").ok
    assert not (ctx.root / "a").exists()


@pytest.mark.asyncio
async def test_direct_arguments_and_failure_log(ctx):
    cwd = ctx.root / "Örnek İş"
    cwd.mkdir()
    code = ("import pathlib,sys; pathlib.Path(sys.argv[1]).write_text('ok');"
            "print('Main.kt:23: error: missing dependency');"
            "print('other output\\n'*1200);sys.exit(2)")
    result = await TOOLS["run"].fn(ctx, {"cwd": cwd.name, "argv": [sys.executable, "-c", code, "ç 1.txt"]}, "")
    assert not result.ok and "Main.kt:23" in result.output
    assert (cwd / "ç 1.txt").read_text() == "ok"
    log = Path(result.data["log_path"]).read_text(encoding="utf8")
    assert log.count("other output") == 1200 and "exit_code=2" in log
    empty = await TOOLS["run"].fn(ctx, {"cwd": cwd.name, "argv": [sys.executable, "-c", "raise SystemExit(4)"]}, "")
    assert not empty.ok and "cwd=" in empty.output and "shell=" in empty.output


@pytest.mark.asyncio
async def test_repeat_guard_until_gradle_change(ctx):
    script = ctx.root / "gradle"
    script.write_text("print(\"Plugin [id: 'x'] was not found\")\nraise SystemExit(1)\n")
    argv = [sys.executable, str(script), "assembleDebug"]
    first = (await TOOLS["run"].fn(ctx, {"argv": argv}, ""))
    assert not first.ok and "category: plugin" in first.output
    assert "Unchanged plugin" in (await TOOLS["run"].fn(ctx, {"argv": argv}, "")).output
    (ctx.root / "build.gradle").write_text("plugins {}")
    assert "category: plugin" in (await TOOLS["run"].fn(ctx, {"argv": argv}, "")).output


def test_build_errors(ctx):
    line = "gradlew.bat assembleDebug"
    key = command_checks.build_key(ctx, ctx.root, line)
    command_checks.failed(ctx, key, "Plugin [id: 'x'] was not found")
    assert ctx.build_failures[key] == "plugin"
    (ctx.root / "settings.gradle").write_text("pluginManagement {}")
    assert command_checks.build_key(ctx, ctx.root, line) not in ctx.build_failures
    for message, expected in [("UnknownHostException", "dns"), ("read timed out", "timeout"),
                              ("HTTP 404", "http 404"), ("Could not find org.foo:lib:1", "repository"),
                              ("requires Java 21", "version")]:
        assert command_checks.category(message) == expected
    assert not netwatch.looks_like_network("HTTP 404: connection reset")


def test_download_progress_archive_and_cancellation(ctx, monkeypatch):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("file.txt", "x" * 90000)
    events = []
    ctx.live = lambda *a: events.append(a)
    monkeypatch.setattr(web_tools, "DOWNLOAD_STEP", web_tools.ContextVar("probe", default="one"))
    raw = buf.getvalue()

    def response(request):
        return httpx.Response(200, stream=httpx.ByteStream(raw))

    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(response)))
    url = "https://example.org/file.zip"

    def download(entry):
        return asyncio.run(web_tools._download(ctx, url, "archive.zip", entry))

    assert download("file.txt").ok
    assert events[-1][3]["bytes"] == len(raw) and events[-1][3]["total"] is None
    assert download("file.txt").data["reused"]
    assert not download("missing").ok
    ctx.cancel.set()
    assert download("missing").data["cancelled"]
    assert not list(ctx.root.glob("*.part")) and (ctx.root / "archive.zip").read_bytes() == raw


def test_gradle_local_and_converter(ctx, monkeypatch):
    async def status():
        return {"gradle": "8.13", "gradle_path": "/gradle"}

    monkeypatch.setattr(mobile, "build_status", status)
    res = call(ctx, "fetch_url", url="https://services.gradle.org/distributions/gradle-8.13-bin.zip")
    assert res.ok and res.data["local_tool"]
    ctx.goal = "Android launcher icon"
    assert command_checks.converter_hint(ctx, "pip install cairosvg")
    ctx.goal = "install cairosvg for SVG"
    assert not command_checks.converter_hint(ctx, "pip install cairosvg")


def test_reads_and_stale_edit(ctx):
    p = ctx.root / "source.txt"
    p.write_text("before\n" + "sample line\n" * 150)
    first = call(ctx, "read_file", path=p.name)
    again = call(ctx, "read_file", path=p.name)
    assert again.data["cached_read"] and len(again.output) < len(first.output)
    assert "sample line" in call(ctx, "read_file", path=p.name, full=True).output
    p.write_text("external\n" + "sample line\n" * 150)
    assert not call(ctx, "edit_file", path=p.name, old="before", new="after").ok
    assert p.read_text().startswith("external")
    assert call(ctx, "read_file", path=p.name).data["delta"]
    assert not call(ctx, "delete_file", path=".").ok


def test_project_checks_and_migration(ctx):
    configs, sources = android_project.starter("compose", "org.example.demo")
    for k, value in (configs | sources).items():
        p = ctx.root / k
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(value)
    assert "8.11.1" in configs["build.gradle.kts"]
    assert not android_project.inspect_project(ctx.root)["issues"]
    ctx.goal = "Build an app with Jetpack Compose"
    gradle = ctx.root / "app/build.gradle.kts"
    assert asyncio.run(android_project.migration_guard(ctx, gradle, ""))
    gradle.write_text("android { compileSdk = 36 }")
    (ctx.root / "gradle.properties").write_text("android.suppressUnsupportedCompileSdk=36")
    issues = android_project.inspect_project(ctx.root)["issues"]
    assert any("Compose import" in issue for issue in issues) and any("suppressed" in issue for issue in issues)
    assert not call(ctx, "mobile_env", "scaffold", project=".").ok
    assert "setContentView" in str(android_project.starter("xml", "org.example.demo")[1])


def test_launcher_rejects_broken_theme_or_layer(ctx):
    base = ctx.root / "app/src/main"
    base.mkdir(parents=True)
    (ctx.root / "app/build.gradle").touch()
    xml = ('<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
           '<application android:theme="@style/Missing" /></manifest>')
    (base / "AndroidManifest.xml").write_text(xml)
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30"><rect width="30" height="30"/></svg>'
    (ctx.root / "icon.svg").write_bytes(svg)
    assert "theme" in call(ctx, "mobile_env", "generate_icons").output
    assert not (base / "res").exists()
    files = {"res/" + k: v for k, v in android_assets.icons(svg, True, True).items()}
    files["res/mipmap-anydpi-v26/ic_launcher.xml"] = b"<adaptive-icon/>"
    with pytest.raises(ValueError, match="layers"):
        android_assets.validate_launcher(base, files, True, True)


def test_pin_device_and_deadline(ctx, monkeypatch):
    calls = []

    async def adb(*args, **kw):
        calls.append(args)
        if args == ("devices",):
            return 0, "emulator-5554\tdevice\nemulator-5556\tdevice"
        if "emu" in args:
            return 0, "test\nOK" if args[1] == "emulator-5556" else "other\nOK"
        return 1, "still starting"

    monkeypatch.setattr(mobile, "adb", adb)
    with pytest.raises(ValueError):
        asyncio.run(mobile.select_device())
    assert asyncio.run(mobile.select_device(avd="test")) == "emulator-5556"
    with pytest.raises(RuntimeError, match="still starting"):
        asyncio.run(mobile.ready("emulator-5556", "test", 0.05))
    assert calls[-1][:2] == ("-s", "emulator-5556")
    assert not call(ctx, "mobile_env", "launch", serial="emulator-5554", avd="test", package="foo").ok
    ctx.mobile_target = ("emulator-5556", "test")
    call(ctx, "mobile_env", "launch", package="org.example.app")
    assert calls[-1][:2] == ("-s", "emulator-5556")
