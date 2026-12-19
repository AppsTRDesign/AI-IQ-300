"""Android build preflight and non-destructive project starters."""
import asyncio
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from .. import policy
from . import android_assets, mobile
from .registry import ToolResult, _path, gate
from .task_scratch import directory


def starter(ui, package, api="36"):
    if api != "36" or ui not in ("xml", "compose"):
        raise ValueError("Supported starter: API 36 with ui=xml or compose")
    if not re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+", package):
        raise ValueError("Use a package id such as org.example.app")
    matrix = mobile.COMPAT[api]
    compose = ui == "compose"
    kt = matrix["kotlin"]
    compiler = 'id("org.jetbrains.kotlin.plugin.compose")' if compose else ""
    extra = f'{compiler} version "{kt}" apply false' if compose else ""
    feature = "buildFeatures { compose = true }" if compose else ""
    dependencies = '''dependencies {
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.compose.foundation:foundation:1.7.8")
}''' if compose else ""
    configs = {
        "settings.gradle.kts": '''pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { google(); mavenCentral() } }
rootProject.name = "Application"
include(":app")
''',
        "gradle.properties": "android.useAndroidX=true\norg.gradle.jvmargs=-Xmx1536m -Dfile.encoding=UTF-8\n",
        "build.gradle.kts": f'''plugins {{
    id("com.android.application") version "{matrix['agp']}" apply false
    id("org.jetbrains.kotlin.android") version "{kt}" apply false
    {extra}
}}
''',
        "app/build.gradle.kts": f'''plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    {compiler}
}}
android {{
    namespace = "{package}"
    compileSdk = {api}
    buildToolsVersion = "{matrix['build_tools'].split()[0]}"
    defaultConfig {{
        applicationId = "{package}"
        minSdk = 24
        targetSdk = {api}
        versionCode = 1
        versionName = "1.0"
    }}
    {feature}
    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}
    kotlinOptions {{ jvmTarget = "17" }}
}}
{dependencies}
'''}
    main = "app/src/main/"
    sources = {main + "AndroidManifest.xml": '''<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:label="Application" android:theme="@style/AppTheme">
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
''', main + "res/values/styles.xml": '''<resources>
    <style name="AppTheme" parent="android:style/Theme.Material.Light.NoActionBar" />
</resources>
'''}
    if compose:
        code = '''import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.text.BasicText

class MainActivity : ComponentActivity() {
    override fun onCreate(state: android.os.Bundle?) {
        super.onCreate(state)
        setContent { BasicText("Hello") }
    }
}
'''
    else:
        sources[main + "res/layout/main.xml"] = '''<TextView xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent" android:layout_height="match_parent"
    android:gravity="center" android:text="Hello" />
'''
        code = '''class MainActivity : android.app.Activity() {
    override fun onCreate(state: android.os.Bundle?) {
        super.onCreate(state)
        setContentView(R.layout.main)
    }
}
'''
    sources[main + "java/" + package.replace(".", "/") + "/MainActivity.kt"] = f"package {package}\n\n{code}"
    return configs, sources


def text(path):
    return path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""


def migration_files(root):
    groups = {"plugins_dependencies": [], "sources": [], "resources": [], "tests": [], "docs": []}
    for base in (root, root / "app", root / "gradle", root / "docs"):
        if base.is_dir():
            for p in base.iterdir():
                if p.is_file() and p.suffix in (".md", ".toml", ".gradle", ".kts", ".properties"):
                    groups["docs" if p.suffix == ".md" else "plugins_dependencies"].append(p.relative_to(root).as_posix())
    for p in (root / "app/src").rglob("*"):
        if p.is_file():
            section = p.relative_to(root / "app/src").parts[0].lower()
            group = "tests" if "test" in section else "sources" if p.suffix in (".java", ".kt") else "resources"
            groups[group].append(p.relative_to(root).as_posix())
    return {k: sorted(v) for k, v in groups.items()}


async def migration_guard(ctx, target, new):
    if target.name not in ("build.gradle.kts", "build.gradle", "libs.versions.toml") or not target.is_file():
        return ""
    pattern = r"(?i)\bcompose\s*=?\s*true|kotlin\.plugin\.compose|androidx\.compose\.|libs\.plugins\.compose"
    current = text(target)
    if len(re.findall(pattern, new)) >= len(re.findall(pattern, current)):
        return ""
    root = target.parent.parent if target.parent.name in ("app", "gradle") else target.parent
    report = await asyncio.to_thread(migration_files, root)
    ctx.__dict__["migration"] = report
    goal = getattr(ctx, "goal", "") or ""
    if re.search(r"(?i)\bcompose\b", goal) and not re.search(
            r"(?i)(?:remove|replace|drop|migrate from|without)\s+(?:jetpack )?compose|"
            r"compose.{0,20}(?:kaldır|çıkar|vazgeç|yerine|xml.e geç)", goal):
        message = "Compose was requested. Confirm removal. Affected files: " + json.dumps(report, ensure_ascii=False)[:1600]
        if getattr(ctx, "live", None):
            decision = policy.Decision("ask", "architecture", [message])
            denied = await gate(ctx, {"tool": "edit_file", "path": str(target)}, decision)
            if not denied and current != text(target):
                return "Configuration changed during approval. Read it again first."
            return denied
        return message
    return ""


def inspect_project(root):
    configs = [root / n for n in ("settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts",
                                  "app/build.gradle", "app/build.gradle.kts", "gradle/libs.versions.toml",
                                  "gradle.properties", "gradle/wrapper/gradle-wrapper.properties")]
    source = "\n".join(text(p) for p in configs)
    rules = {
        "sdk": r"\bcompileSdk(?:Version)?\s*[=( ]*\s*(\d+)",
        "agp": r'''(?:com\.android\.application["']\s*\)?\s*version\s*|com\.android\.tools\.build:gradle:|\bagp\s*=\s*)["']?([\d.]+)''',
        "kotlin": r'''(?:org\.jetbrains\.kotlin\.android["']\s*\)?\s*version\s*|\bkotlin\s*=\s*)["']?([\d.]+)''',
        "gradle": r"gradle-([\d.]+)-(?:bin|all)\.zip",
    }
    pins = {key: m[1] for key, pattern in rules.items() if (m := re.search(pattern, source))}
    recommended = mobile.COMPAT.get(pins.get("sdk"), {})
    issues = []
    if re.search(r"(?m)^\s*android\.suppressUnsupportedCompileSdk\s*=", source):
        issues.append("Unsupported compile SDK warning suppressed. Resolve compatibility before delivery.")
    for k in ("agp", "kotlin", "gradle"):
        if k in pins and k in recommended and re.fullmatch(r"[\d.]+", recommended[k]) and pins[k] != recommended[k]:
            issues.append(f"Check pinned {k} {pins[k]} against the verified set {recommended[k]}. Preserve the lock.")
    if not re.search(r"compose\s*=?\s*true", source):
        for p in (root / "app/src").rglob("*"):
            if p.suffix in (".kt", ".java") and re.search(r"(?m)^\s*import\s+androidx\.(?:compose\.|(?:activity|lifecycle|navigation)\.compose\.)", text(p)):
                issues.append("Compose import with Compose disabled: " + p.relative_to(root).as_posix())
    try:
        android_assets.validate_wrapper(root, pins.get("gradle", ""))
        wrapper = "complete"
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as exc:
        wrapper = f"Local build only. Wrapper incomplete: {exc}"
    return {"migration": migration_files(root), "pins": pins, "issues": issues, "wrapper": wrapper,
            "files": [str(p.relative_to(root)) for p in configs if p.is_file()]}


async def prepare(ctx, args, action):
    root = _path(ctx, args.get("project") or args.get("path") or ".")
    if action == "preflight":
        if not root.is_dir():
            return ToolResult(False, "Project directory missing")
        report = await asyncio.to_thread(inspect_project, root)
        report["environment"] = await mobile.build_status()
        return ToolResult(bool(report["files"]) and not report["issues"], json.dumps(report, ensure_ascii=False), report)
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        return ToolResult(False, "Starter needs an empty folder. Preserve existing version locks and use action=preflight.")
    if sys.platform == "win32" and not str(root).isascii():
        return ToolResult(False, "Android Gradle Plugin rejects non-ASCII project paths on Windows. "
                          "Choose an ASCII build folder without disabling the check.")
    api = str(args.get("api") or "36")
    configs, sources = starter(args.get("ui") or "xml", args.get("package") or "org.example.app", api)
    if msg := await gate(ctx, {"tool": "mobile_env", "path": str(root)}, policy.decide_file_write(root, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    st = await mobile.build_status()
    versions = mobile.COMPAT[api]
    if (not st["gradle_path"] or st["gradle"] != versions["gradle"] or
            str(st["jdk"]).split(".")[0] not in ("17", "21") or f"android-{api}" not in st["platforms"]
            or not set(st["build_tools"]).intersection(versions["build_tools"].split())):
        return ToolResult(False, f"Need Gradle {versions['gradle']}, JDK 17/21 and Android {api} tools. Found {st}")
    installed = next(v for v in versions["build_tools"].split() if v in st["build_tools"])
    configs["app/build.gradle.kts"] = configs["app/build.gradle.kts"].replace(
        versions["build_tools"].split()[0], installed)
    if msg := await gate(ctx, {"tool": "mobile_env", "command": "gradle help", "path": str(root)},
                         policy.decide_command("gradle help", ctx.mode)):
        return ToolResult(False, msg)
    with tempfile.TemporaryDirectory(dir=directory(ctx)) as tmp:
        for name, value in configs.items():
            path = Path(tmp) / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(value, encoding="utf-8")
        code, out = await mobile._run(st["gradle_path"], "--console=plain", "help", timeout=180, cwd=tmp)
        if code or "BUILD SUCCESSFUL" not in out:
            return ToolResult(False, "Gradle configuration failed. No sources published.\n" + out[-1800:])
    if root.exists() and any(root.iterdir()):
        return ToolResult(False, "Destination changed during configuration")
    return await android_assets.publish(ctx, root, {k: v.encode() for k, v in (configs | sources).items()})
