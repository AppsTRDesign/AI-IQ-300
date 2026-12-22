import asyncio
from types import SimpleNamespace

from app.agents import prompting
from app.agents import task_environment as env
from app.tools import mobile
from app.tools.registry import TOOLS, ToolContext


def test_android_context_before_first_request(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    app = root / "calculator"
    app.mkdir()
    (app / "settings.gradle.kts").touch()
    sdk = root / "sdk"
    (sdk / "platforms/android-36").mkdir(parents=True)
    (sdk / "build-tools/36.0.0").mkdir(parents=True)
    monkeypatch.setattr(mobile, "env", lambda: {"ANDROID_HOME": str(sdk), "JAVA_HOME": "jdk", "PATH": ""})
    monkeypatch.setattr(mobile, "gradle_bin", lambda: str(root / "gradle"))
    monkeypatch.setattr(mobile, "shutil", SimpleNamespace(which=lambda name, path: name))
    calls = []

    async def fake_run(exe, flag, timeout):
        calls.append((exe, flag))
        return 0, "javac 21.0.4" if exe == "javac" else "Gradle 8.12\n"

    monkeypatch.setattr(mobile, "_run", fake_run)
    ctx = ToolContext("a", root, "full", asyncio.Event())
    selection = env.scope(root)
    offered = {"run", "mobile_env"}
    note = asyncio.run(env.brief(ctx, selection, offered))
    assert note == asyncio.run(env.brief(ctx, selection, offered))
    assert len(calls) == 2
    text, _ = prompting._system_prompt("assistant", root, "abcdef123456", None, [], None, False, "m", "tr",
                                       tools=offered, environment_note=note)
    stable, task = prompting.split_prompt(text, True)
    assert "Default shell" in stable and "android-36" not in stable
    for item in (str(root), "calculator", "mobile_env action=status", "21.0.4", "8.12", "android-36", "36.0.0"):
        assert item in task
    assert "inspect_media" not in note and "software_info" not in note


def test_no_sdk_probe_for_prose_or_restricted_tools(tmp_path, monkeypatch):
    ctx = ToolContext("a", tmp_path, "full", asyncio.Event())

    async def never(*args, **kwargs):
        raise AssertionError("Unexpected inventory call")

    for name in ("software_info", "mobile_env"):
        monkeypatch.setattr(TOOLS[name], "fn", never)
    assert not asyncio.run(env.brief(ctx, env.scope(tmp_path), set(TOOLS)))  # no Android project in the folder
    (tmp_path / "settings.gradle").touch()
    assert not asyncio.run(env.brief(ctx, env.scope(tmp_path), {"read_file"}))


def test_unmodified_mobile_status(tmp_path, monkeypatch):
    async def original():
        return {"devices": ["example"], "avds": []}

    monkeypatch.setattr(mobile, "status", original)
    ctx = ToolContext("a", tmp_path, "full", asyncio.Event())
    result = asyncio.run(TOOLS["mobile_env"].fn(ctx, {}, "status"))
    assert result.ok and result.output == '{"devices": ["example"], "avds": []}'


def test_missing_build_tools_are_not_inferred_from_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr(mobile, "env", lambda: {"ANDROID_HOME": str(tmp_path / "missing"), "PATH": ""})
    monkeypatch.setattr(mobile, "gradle_bin", lambda: None)
    monkeypatch.setattr(mobile, "shutil", SimpleNamespace(which=lambda name, path: None))
    status = asyncio.run(mobile.build_status())
    assert status["jdk"] is None and status["gradle"] is None and status["ANDROID_HOME"] is None
    assert not status["platforms"] and not status["build_tools"]


def test_no_guess_between_android_projects(tmp_path):
    for name in ("one", "two"):
        project = tmp_path / name
        project.mkdir()
        (project / "settings.gradle").touch()
    assert env.scope(tmp_path) == (True, "")
