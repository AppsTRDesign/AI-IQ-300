"""Per-command output contracts. File creation, compilation and execution are distinct events."""
import asyncio
import hashlib
import json
import re
import time
import zipfile
from pathlib import Path

from . import verify
from .registry import _path
from .test_proof import inspect_reports


def stamp(path):
    try:
        if path.is_symlink() or not path.is_file():
            return None
        st = path.stat()
        return [st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]
    except OSError:
        return None


def fingerprint(paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(str((str(path), stamp(path))).encode())
    return digest.hexdigest()


def inputs(module, stage):
    if stage not in ("build", "test_apk", "unit", "device", "launch", "install"):
        return []
    paths = []
    for base in (module, module.parent):
        paths += [base / f for f in ("build.gradle", "build.gradle.kts", "gradle.properties",
                                      "settings.gradle", "settings.gradle.kts", "gradle/libs.versions.toml")]
    for src in (module / "src").glob("*"):
        if src.name.startswith("androidTest") and stage not in ("device", "test_apk"):
            continue
        if src.name.startswith("test") and stage != "unit":
            continue
        paths.extend(p for p in src.rglob("*") if p.is_file())
    if stage == "device":  # an installation keeps its own package among its outputs: a release built after it says nothing about it
        paths.extend((module / "build/outputs/apk").rglob("*.apk"))
    return paths


def plan(ctx, args, command):
    expected = args.get("expected_outputs") or []
    if isinstance(expected, str):
        expected = json.loads(expected) if expected.lstrip().startswith("[") else [expected]
    if not isinstance(expected, list) or len(expected) > 64 or not all(isinstance(v, str) and v.strip() for v in expected):
        raise ValueError("expected_outputs must contain 1–64 file paths")
    match = re.search(r'(?i)(?:^|[;&|\n])\s*(?:&\s*)?(?:"[^"]*?gradlew?(?:\.bat)?"|'
                      r"'[^']*?gradlew?(?:\.bat)?'|[^\s;|]*\bgradlew?(?:\.bat)?)\s+([^;&|\n]+)", command)
    if not expected and not match:
        return []
    cwd = _path(ctx, args.get("cwd") or ctx.shell_cwd or ".")
    jobs = []

    def add(stage, root, names, pattern=""):
        paths = [_path(ctx, str(root / name)) for name in names]
        if any((root / name).is_symlink() for name in names):
            raise ValueError("Expected a regular output file, not a symlink")
        if any(not p.is_relative_to(root) for p in paths):
            raise ValueError("Expected output must be inside its working directory")
        if pattern:
            paths = list(root.glob(pattern))
        jobs.append((stage, root, paths, pattern, {p: stamp(p) for p in paths}))

    if expected:
        add("output", cwd, expected)
    if not match:
        return jobs
    flags = match[1]
    cd = re.search(r'(?i)(?:^|[;\n])\s*(?:cd|set-location)\s+("[^"]+"|[\x27][^\x27]+[\x27]|\S+?)\s*(?:;|&&|\n)', command[:match.start()+2])
    if cd:
        cwd = _path(ctx, str(cwd / cd[1].strip("\"'")))
    if opt := re.search(r"""(?:^|\s)(?:-p|--project-dir)[=\s]+("[^"]+"|'[^']+'|\S+)""", flags):
        cwd = _path(ctx, str(cwd / opt[1].strip("\"'")))
    for token in flags.split():
        parts = token.strip("\"':").split(":")
        task = parts[-1]
        if task == "wrapper":
            from .android_assets import WRAPPER
            add("wrapper", cwd, WRAPPER)
            continue
        if len(parts) > 1 and not all(re.fullmatch(r"[\w-]+", p) for p in parts[:-1]):
            continue
        module = cwd.joinpath(*parts[:-1]) if len(parts) > 1 else (cwd / "app" if (cwd / "app/src").is_dir() else cwd)
        if not (module / "src").is_dir() or not module.resolve().is_relative_to(cwd):
            continue
        if task in ("assembleDebug", "assembleRelease", "assembleDebugAndroidTest", "assembleReleaseAndroidTest"):
            test = task.endswith("AndroidTest")
            variant = task[8:].removesuffix("AndroidTest").lower()
            if (module / "src/main/AndroidManifest.xml").is_file():
                add("test_apk" if test else "build", module, [],
                    "build/outputs/apk/" + ("androidTest/" if test else "") + variant + "/*.apk")
        elif re.fullmatch(r"connected\w*AndroidTest", task):
            variant = task[9:-11].lower() or "*"
            add("device", module, [], f"build/outputs/androidTest-results/connected/{variant}/**/TEST-*.xml")
        elif re.fullmatch(r"test(?:\w*UnitTest)?", task):
            add("unit", module, [], "build/test-results/" + (task if task != "test" else "*") + "/TEST-*.xml")
    return jobs


def record(ctx, stage, module, outputs, state, **extra):
    rows = ctx.__dict__.setdefault("proofs", {})
    key = f"{module}|{stage}"
    if stage == "output":
        key += "|" + "|".join(map(str, outputs))
    row = {"stage": stage, "run_id": ctx.run_id, "at": time.time(), "state": state, "module": str(module),
           "outputs": {str(p): stamp(p) for p in outputs}, "version": fingerprint(inputs(module, stage)), **extra}
    rows[key] = row
    return row


def refresh(rows):
    for row in rows.values():
        if row["state"] != "PASSED":
            continue
        if any(stamp(Path(p)) != old for p, old in row["outputs"].items()) or (
                fingerprint(inputs(Path(row["module"]), row["stage"])) != row["version"]):
            row["state"] = "STALE"


async def finish(ctx, jobs, ok):
    errors, results = [], []
    for stage, module, paths, pattern, before in jobs:
        row_errors = []
        if pattern:
            paths = [p for p in module.glob(pattern) if stamp(p) != before.get(p)]
        if not paths:
            row_errors.append(f"No new {pattern}. Run the task with --rerun-tasks.")
        extra = {}
        if stage == "output" and paths and all((s := stamp(p)) and s[1] and s == before.get(p) for p in paths):
            # the command made none of them and they are all there from before (a listing - `dir out` - given
            # expected_outputs, 120B 2026-12-21): the model is told (the error below), but it proves nothing about the
            # task, so it is no "not finished" row. A real build command is still a check by its runner.
            extra["unchanged_only"] = True
        try:
            for path in paths:
                now = stamp(path)
                if not now or not now[1] or path.resolve() != path or now == before.get(path):
                    row_errors.append(f"Missing, empty or unchanged: {path}")
                    continue
                if path.suffix.lower() in (".jar", ".apk", ".zip"):
                    with zipfile.ZipFile(path) as archive:
                        if not archive.namelist() or (path.suffix == ".apk" and "AndroidManifest.xml" not in archive.namelist()):
                            row_errors.append(f"Invalid archive: {path}")
                elif why := await verify.problem(path):
                    row_errors.append(f"{path}: {why}")
            if stage == "build" and not row_errors:
                from .android_project import inspect_project
                root = module.parent if module.name == "app" else module
                report = await asyncio.to_thread(inspect_project, root)
                extra["wrapper"] = report["wrapper"]
                extra["pins"] = report["pins"]
                extra["version_notes"] = [s for s in report["issues"] if s.startswith("Check pinned")]
                row_errors.extend(s for s in report["issues"] if s not in extra["version_notes"])
            if stage == "wrapper" and not row_errors:
                from .android_assets import validate_wrapper
                validate_wrapper(module)
            if stage in ("unit", "device") and not row_errors:
                source = module / "src" / ("androidTest" if stage == "device" else "test")
                stats, proven, lost = inspect_reports(paths, list(source.rglob("*")))
                extra["tests"] = stats
                if stats["verified"] + stats["skipped"] != stats["discovered"] or not stats["verified"] or stats["failed"]:
                    row_errors.append(f"Unverified test cases: {stats}")
                rows = ctx.__dict__.setdefault("proofs", {})
                debt = rows.get(f"{module}|coverage", {})
                missing = set(debt.get("missing", [])) | lost
                if ok and not row_errors:
                    missing -= proven
                if missing or debt:
                    record(ctx, "coverage", module, paths, "PENDING" if missing else "PASSED", missing=sorted(missing))
                    if missing:
                        errors.append("Missing previous test behavior: " + ", ".join(sorted(missing)[:5]))
                        extra["missing"] = sorted(missing)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            row_errors.append(f"{stage}: {exc}")
        state = "PASSED" if ok and not row_errors else "FAILED"
        same = next((r for r in results if stage == "build" and r["stage"] == stage and r["module"] == str(module)), None)
        if same:  # "assembleDebug assembleRelease" is one build with two packages: only the second was kept, and the debug package
            # installed right after it counted as never installed ("not finished: install, launch", 2026-12-26)
            paths = [Path(p) for p in same["outputs"]] + list(paths)
            state = "FAILED" if "FAILED" in (state, same["state"]) else state
        row = record(ctx, stage, module, paths, state, **extra)
        results.append(row)
        errors.extend(row_errors)
        if stage == "test_apk" and f"{module}|device" not in ctx.proofs:
            record(ctx, "device", module, [], "PENDING", required=False)
    return errors, results


def unmatched(rows, todo):
    """A to-do item is open again when a check of this very work FAILED. What was only never tried, or is older than the last
    change, opens nothing; it was read out of the item's words, in two languages (2026-12-26)."""
    paths = todo.get("paths") or []
    for row in (rows or {}).values():
        if row["state"] != "FAILED" or row.get("unchanged_only"):
            continue
        near = not paths or any(Path(row["module"]).name in Path(p).parts or
                                any(Path(out).name == Path(p).name for out in row["outputs"]) for p in paths)
        if near and (row["stage"] == "output" and paths or row["stage"] in ("unit", "device") and todo.get("kind") == "test"):
            return True
    return False


# what the user reads instead of the app's own name of a check
NAMES = {"build": "App build", "unit": "Unit tests", "device": "Tests on the device", "test_apk": "Test package", "wrapper": "Gradle wrapper",
         "install": "Install on the device", "launch": "Start on the device", "output": "Expected file"}


def gaps(run):
    """What a finished task is told to have left open, each measured: a package without its files, a build or test that failed and did
    not pass since, a package older than the code. Never a check that simply was not made (2026-12-26: a finished app ended as "not
    finished: install, launch", a renamed unit test as "coverage")."""
    rows = getattr(run, "proofs", {})
    refresh(rows)
    ctx = getattr(run, "live_ctx", None)
    from ..agents.checks import ui_text
    lang = getattr(ctx, "lang", "") or "en"
    out = [ui_text(lang, "ai_gap_package", file=Path(p).name,
                   missing=", ".join(m)) for p, m in (getattr(ctx, "package_gaps", None) or {}).items() if Path(p).exists()]
    for row in rows.values():
        stage = row["stage"]
        failed = row["state"] == "FAILED"
        if stage not in NAMES or row.get("unchanged_only") or not (failed or row["state"] == "STALE" and stage == "build"):
            continue
        what = ui_text(lang, f"ai_proof_{stage}", NAMES[stage])
        where = Path(row["module"]).name
        out.append(ui_text(lang, "ai_proof_failed", what=what, where=where) if failed else
                   ui_text(lang, "ai_proof_old", what=what, where=where))
    return out[:10]


def observe(ctx, name, args, body, res, changes):
    """Keep creation separate from a successful use of that exact version."""
    rows = ctx.__dict__.setdefault("proofs", {})
    if rows and (changes or name in ("run", "mobile_env")):
        refresh(rows)
    if not res.ok:
        return
    action = args.get("action") or body
    if name == "mobile_env" and action == "wrapper":
        root = _path(ctx, args.get("path") or ".")
        from .android_assets import WRAPPER
        record(ctx, "wrapper", root, [root / f for f in WRAPPER], "PASSED")
    if name == "mobile_env" and action in ("install", "launch"):
        if action == "install":
            ctx.installed_apk = _path(ctx, args["path"])
            ctx.installed_version = stamp(ctx.installed_apk)
            ctx.installed_serial = (res.data or {}).get("serial")
        if getattr(ctx, "installed_serial", None) != (res.data or {}).get("serial"):
            return
        apk = getattr(ctx, "installed_apk", None)
        if apk and stamp(apk) == ctx.installed_version:
            if action == "launch":
                try:
                    metadata = json.loads(apk.with_name("output-metadata.json").read_text(encoding="utf-8"))
                    if not args.get("package") or metadata.get("applicationId") != args["package"]:
                        return
                except (OSError, ValueError, AttributeError):
                    return  # no link between the launched package and this build
            for row in list(rows.values()):
                if row["stage"] == "build" and row["state"] == "PASSED" and str(apk) in row["outputs"]:
                    record(ctx, action, Path(row["module"]), [apk], "PASSED", package=args.get("package", ""),
                           serial=(res.data or {}).get("serial"))
    outputs = [p for row in (res.data or {}).get("proofs", []) for p in row["outputs"]]
    for rel in [*changes, *outputs]:
        path = Path(ctx.root) / rel
        ext = path.suffix.lower()
        kind = ("web" if ext in (".html", ".htm") else "document" if ext in (".pdf", ".docx", ".xlsx", ".pptx")
                else "media" if verify.kind(path) in ("media", "image") else "")
        if not kind or not stamp(path):
            continue
        if kind == "media" and ("/src/main/res/" in path.as_posix() or name == "mobile_env"):
            continue
        record(ctx, kind + "_made", path, [path], "PASSED", required=False)
        verified = kind == "document" and (ctx.doc_results.get(rel) or {}).get("status") == "PASS"
        record(ctx, kind + "_check", path, [path], "PASSED" if verified else "PENDING", required=False)
    if name in ("inspect_media", "read_document", "browser_navigate", "browser_check", "browser_batch"):
        from urllib.parse import unquote, urlparse
        path = args.get("path") or args.get("url") or body
        if name == "browser_batch":
            steps = args.get("actions") if isinstance(args.get("actions"), list) else []
            path = next((s.get("url") for s in reversed(steps) if isinstance(s, dict) and s.get("url")), "")
        if not isinstance(path, str) or not path:
            return
        if path.startswith("file://"):
            path = unquote(urlparse(path).path)
            if re.match("^/[A-Za-z]:", path):
                path = path[1:]
        if "://" in path:
            from .browser import is_local
            if not is_local(path):
                return
            # The page came from a server of this task: its address names the file (/, /shop/ -> index.html), below the server's folder.
            page = unquote(urlparse(path).path).lstrip("/")
            page += "index.html" if not page or page.endswith("/") else ""
            made = {Path(p): Path(p).relative_to(Path(ctx.root).resolve()).as_posix() for r in rows.values() if r["stage"] == "web_check"
                    for p in r["outputs"] if Path(p).is_relative_to(Path(ctx.root).resolve())}
            same = [p for p, rel in made.items() if rel == page] or [p for p, rel in made.items() if rel.endswith("/" + page)]
            if len(same) != 1:
                return
            path = same[0]
        target = str((ctx.root / path).resolve())
        kind = {"inspect_media": "media", "read_document": "document"}.get(name, "web")
        row = rows.get(f"{target}|{kind}_check")
        if row and stamp(Path(target)) == row["outputs"].get(target) and res.output.strip():
            row.update(state="PASSED", run_id=ctx.run_id, at=time.time(), tool=name)
