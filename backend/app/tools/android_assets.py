"""Generate Android assets in isolation and publish only complete, validated sets."""
import asyncio
import io
import os
import re
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from .. import policy
from . import mobile, undo
from .registry import ToolResult, _path, _rel, gate
from .task_scratch import directory

WRAPPER = ("gradlew", "gradlew.bat", "gradle/wrapper/gradle-wrapper.jar",
           "gradle/wrapper/gradle-wrapper.properties")


def validate_wrapper(root, version=""):
    for name in WRAPPER:
        file = root / name
        if not file.is_file() or file.is_symlink() or not file.stat().st_size:
            raise ValueError(f"Missing or empty {name}")
    with zipfile.ZipFile(root / WRAPPER[2]) as jar:
        entry = jar.getinfo("org/gradle/wrapper/GradleWrapperMain.class")
        if entry.file_size > 1_000_000 or not jar.read(entry).startswith(b"\xca\xfe\xba\xbe"):
            raise ValueError("Invalid GradleWrapperMain")
    for name in WRAPPER[:2]:
        if b"gradle-wrapper.jar" not in (root / name).read_bytes():
            raise ValueError(f"Invalid {name}")
    properties = (root / WRAPPER[3]).read_text(encoding="utf-8")
    ver = re.escape(version) if version else r"[\w.-]+"
    if not re.search(r"(?m)^distributionUrl=.*?/gradle-" + ver + r"-(?:bin|all)\.zip\s*$", properties):
        raise ValueError("Wrapper distribution version mismatch")


async def _drawn(svg: bytes) -> bytes | None:
    """The SVG as a 512 px PNG by the browser: PyMuPDF paints a colour gradient black (an app's icon came out as a black drop, 2026-12-26)."""
    import base64
    try:
        from .warm_browser import page as warm_page
        async with warm_page(viewport={"width": 512, "height": 512}) as page:
            await page.set_content('<body style="margin:0"><img style="display:block;width:512px;height:512px;object-fit:contain" src="data:image/svg+xml;base64,'
                                   + base64.b64encode(svg).decode() + '">', wait_until="load", timeout=15000)
            return await page.screenshot(type="png", omit_background=True, timeout=15000)
    except Exception:  # noqa: BLE001 - no browser here: PyMuPDF draws it
        return None


def icons(svg, adaptive, rounded, png=None):
    import pymupdf
    from PIL import Image, ImageDraw
    if len(svg) > 2_000_000 or re.search(rb"(?i)<!DOCTYPE|<!ENTITY|<script|<foreignObject|@import|"
                                         rb"""(?:href\s*=\s*['"]|url\(\s*['"]?)(?!#)""", svg):
        raise ValueError("Use a standalone SVG without scripts, external images or links")
    if ElementTree.fromstring(svg).tag.split("}")[-1] != "svg":
        raise ValueError("Expected an SVG file")
    if png:
        original = Image.open(io.BytesIO(png)).convert("RGBA")
    else:
        with pymupdf.open(stream=svg, filetype="svg") as doc:
            page = doc[0]
            zoom = 512 / max(page.rect.width, page.rect.height)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True)
            original = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
    if not original.getbbox():
        raise ValueError("Empty SVG rendering")
    # An icon with a ground of its own fills the phone's shape and that ground goes on to its edge; it stood as a small tile on white.
    w, h = original.size
    edge = [original.getpixel(p) for p in ((w // 2, h // 50), (w // 2, h - 1 - h // 50), (w // 50, h // 2), (w - 1 - w // 50, h // 2))]
    ground = "#%02X%02X%02X" % tuple(sum(c[i] for c in edge) // 4 for i in range(3)) if min(c[3] for c in edge) > 250 else ""
    files = {}
    for density, size in zip(("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"), (48, 72, 96, 144, 192)):
        folder = f"mipmap-{density}"
        variants = [("ic_launcher", size)]
        if rounded:
            variants.append(("ic_launcher_round", size))
        if adaptive:
            variants.append(("ic_launcher_foreground", size * 108 // 48))
        for name, dim in variants:
            side = size * (72 if ground else 66) // 48 if name.endswith("_foreground") else size
            image = original.copy()
            image.thumbnail((side, side), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (dim, dim))
            canvas.alpha_composite(image, ((dim - image.width) // 2, (dim - image.height) // 2))
            if name.endswith("_round"):
                mask = Image.new("L", canvas.size)
                ImageDraw.Draw(mask).ellipse((0, 0, dim - 1, dim - 1), fill=255)
                canvas = Image.composite(canvas, Image.new("RGBA", canvas.size), mask)
            if not canvas.getbbox():
                raise ValueError(f"Empty {name}")
            buf = io.BytesIO()
            canvas.save(buf, format="PNG")
            files[f"{folder}/{name}.png"] = buf.getvalue()
    if adaptive:
        xml = (b'<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
               + (f'    <background>\n        <color android:color="{ground}"/>\n    </background>\n'.encode() if ground else
                  b'    <background android:drawable="@android:color/white"/>\n') +
               b'    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n')
        files["mipmap-anydpi-v26/ic_launcher.xml"] = xml
        if rounded:
            files["mipmap-anydpi-v26/ic_launcher_round.xml"] = xml
    return files


def replace(path, data, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.close()
            temp.chmod(mode)
            os.replace(temp, path)
        finally:
            f.close()
            temp.unlink(missing_ok=True)


async def publish(ctx, root, files, version=""):
    pending = {}
    for name, data in files.items():
        path = root / name
        if path.resolve() != path or (path.exists() and not path.is_file()):
            raise ValueError(f"Invalid output path: {path}")
        old = path.read_bytes() if path.exists() else None
        mode = path.stat().st_mode & 0o777 if old is not None else 0o644
        if old == data and (name != "gradlew" or os.name == "nt" or mode & 0o100):
            continue
        op = {"tool": "mobile_env", "path": str(path)}
        if msg := await gate(ctx, op, policy.decide_file_write(path, ctx.root, ctx.mode)):
            return ToolResult(False, msg)
        pending[path] = (old, mode, data)
    written = []
    try:
        for path, (old, mode, data) in pending.items():
            if ctx.cancel.is_set():
                raise asyncio.CancelledError
            if path.resolve() != path or (path.read_bytes() if path.exists() else None) != old:
                raise ValueError(f"Output changed during generation: {path}")
            path.parent.mkdir(parents=True, exist_ok=True)
            undo.before(ctx, path)
            replace(path, data, mode | 0o111 if path.name == "gradlew" else mode)
            written.append(path)
        if version:
            validate_wrapper(root, version)
        if any((root / name).read_bytes() != data for name, data in files.items()):
            raise ValueError("Output verification failed")
    except (Exception, asyncio.CancelledError):
        for path in reversed(written):
            old, mode, data = pending[path]
            if path.resolve() == path and path.is_file() and path.read_bytes() == data:
                if old is None:
                    path.unlink()
                else:
                    replace(path, old, mode)
        raise
    for path in written:
        undo.after(ctx, path)
        ctx.files_changed.append(_rel(ctx, path))
    paths = [_rel(ctx, root / name) for name in files]
    return ToolResult(True, f"Verified {len(paths)} files, changed {len(written)}.\n" + "\n".join(paths),
                      {"files": paths, "run_id": ctx.run_id, "changed": len(written)})


def validate_launcher(main, files, adaptive, rounded):
    from PIL import Image
    ns = "{http://schemas.android.com/apk/res/android}"
    variants = ["ic_launcher"] + (["ic_launcher_round"] if rounded else [])
    for density, size in zip(("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"), (48, 72, 96, 144, 192)):
        for name in variants + (["ic_launcher_foreground"] if adaptive else []):
            dim = size * 108 // 48 if name.endswith("foreground") else size
            with Image.open(io.BytesIO(files[f"res/mipmap-{density}/{name}.png"])) as image:
                if image.size != (dim, dim) or image.format != "PNG" or not image.getbbox():
                    raise ValueError(f"Invalid {name} at {density}")
                if name.endswith("_round") and image.getpixel((0, 0))[3]:
                    raise ValueError("Round icon has opaque corners")
    for name in variants:
        key = f"res/mipmap-anydpi-v26/{name}.xml"
        if adaptive:
            tree = ElementTree.fromstring(files[key])
            if (tree.tag != "adaptive-icon" or tree.findtext("foreground") is None
                    or (back := tree.find("background")) is None
                    or tree.find("foreground").get(ns + "drawable") != "@mipmap/ic_launcher_foreground"
                    or not (back.get(ns + "drawable") == "@android:color/white" or back.find("color") is not None)):
                raise ValueError(f"Broken adaptive layers: {name}")
        elif (main / key).exists():
            raise ValueError(f"Existing adaptive resource overrides PNGs: {key}. Use adaptive=true.")
    if any((main / "res").rglob("*.svg")):
        raise ValueError("Move SVG sources outside res before generating launcher icons.")
    manifest = main / "AndroidManifest.xml"
    if not manifest.exists():
        return ["No manifest. Launcher references unverified."]
    app = ElementTree.fromstring(files.get("AndroidManifest.xml") or manifest.read_bytes()).find("application")
    if app is None:
        raise ValueError("Manifest missing application")
    for attr, name in zip(("icon", "roundIcon"), variants):
        if app.get(ns + attr) != "@mipmap/" + name:
            raise ValueError(f"Manifest {attr} must reference @mipmap/{name}. Existing values preserved.")
    themes = {v[7:] for n in app.iter() if (v := n.get(ns + "theme", "")).startswith("@style/")}
    if themes:
        for path in (main / "res").glob("values*/*.xml"):
            themes.difference_update(s.get("name") for s in ElementTree.parse(path).iter("style"))
    if themes:
        note = "Unresolved theme references (check dependencies): " + ", ".join(sorted(themes))
        if any((main.parent.parent).glob("build.gradle*")):
            raise ValueError(note)
        return [note]
    return []


def _home(ctx, *said) -> Path:
    """The Android project that is meant. The model named it under the other action's word (project="SuEkip" for path): the wrapper
    was made beside the project and the first build found no gradlew (finding 671)."""
    root = _path(ctx, ".")
    if name := next((s for s in said if s), ""):
        named = _path(ctx, name)
        if any(named.glob("settings.gradle*")) or not any(root.glob("*/settings.gradle*")):
            return named  # else it named the folder around it, or a file: the one project in there is meant
    if not any(root.glob("settings.gradle*")) and len(only := {p.parent for p in root.glob("*/settings.gradle*")}) == 1:
        return only.pop()
    return root


async def generate(ctx, action, args):
    if action == "wrapper":
        root = _home(ctx, args.get("path"), args.get("project"))
        properties = root / WRAPPER[3]
        pinned = ""
        if properties.is_file():
            raw = properties.read_text(encoding="utf-8")
            match = re.search(r"(?m)^distributionUrl=.*?/gradle-([\d.]+)-(?:bin|all)\.zip\s*$", raw)
            if not match:
                return ToolResult(False, "Unrecognized wrapper distribution. Check the existing lock first.")
            pinned = match[1]
        version = str(args.get("gradle_version") or pinned or mobile.GRADLE_VERSION)
        if pinned and pinned != version:
            return ToolResult(False, f"Wrapper pinned to {pinned}. Confirm and update the project lock first.")
        if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version) or not root.is_dir():
            return ToolResult(False, "Expected a project directory and numeric gradle_version")
        if pinned:
            try:
                validate_wrapper(root, pinned)
            except (ValueError, KeyError, OSError, zipfile.BadZipFile):
                pass
            else:
                return ToolResult(True, f"Verified existing Gradle {pinned} wrapper.",
                                  {"changed": 0, "files": [_rel(ctx, root / n) for n in WRAPPER]})
        gradle = mobile.gradle_bin()
        if not gradle:
            return ToolResult(False, "Install Gradle with mobile_env action=gradle first.")
        if msg := await gate(ctx, {"tool": "mobile_env", "command": "gradle --offline wrapper", "path": str(root)},
                             policy.decide_command("gradle --offline wrapper", ctx.mode)):
            return ToolResult(False, msg)
        # Never evaluate an unfinished project's plugins or build scripts.
        with tempfile.TemporaryDirectory(dir=directory(ctx)) as tmp:
            base = Path(tmp)
            (base / "settings.gradle").write_text("rootProject.name = 'wrapper-only'\n", encoding="utf-8")
            code, out = await mobile._run(gradle, "--offline", "--no-daemon", "wrapper",
                                          "--gradle-version", version, "--no-validate-url", cwd=tmp, timeout=120)
            if code:
                return ToolResult(False, out[-1500:])
            validate_wrapper(base, version)
            files = {name: (base / name).read_bytes() for name in WRAPPER}
        if pinned:
            files[WRAPPER[3]] = properties.read_bytes()
        return await publish(ctx, root, files, version)
    project = _home(ctx, args.get("project"), args.get("path"))
    source = _path(ctx, args.get("source") or "icon.svg")
    if not source.exists() and not Path(args.get("source") or "icon.svg").is_absolute():
        source = _path(ctx, str(project / (args.get("source") or "icon.svg")))
    main = (project / "app" if (project / "app").is_dir() else project) / "src/main"
    if not main.is_dir():
        return ToolResult(False, f"No Android project (app/src/main) in {_rel(ctx, project)}: name its folder in project=.")
    if not source.is_file():
        return ToolResult(False, f"No such drawing: {_rel(ctx, source)}. Write the icon as an SVG first and name it in source=.")
    if source.stat().st_size > 2_000_000 or source.is_relative_to(main / "res"):
        return ToolResult(False, "The icon's SVG must be under 2 MB and outside the app's res/ folder.")
    adaptive = str(args.get("adaptive", True)).lower() == "true"
    rounded = str(args.get("round", True)).lower() == "true"
    svg = source.read_bytes()
    await asyncio.to_thread(icons, svg, False, False)  # refuses an SVG with scripts or outside links before a browser opens it
    images = await asyncio.to_thread(icons, svg, adaptive, rounded, await _drawn(svg))
    files = {"res/" + name: data for name, data in images.items()}
    manifest = main / "AndroidManifest.xml"
    if manifest.is_file() and not manifest.is_symlink():
        raw = manifest.read_bytes()
        node = ElementTree.fromstring(raw).find("application")
        namespace = "http://schemas.android.com/apk/res/android"
        attrs = {"icon": "@mipmap/ic_launcher"}
        if rounded:
            attrs["roundIcon"] = "@mipmap/ic_launcher_round"
        if node is not None:
            missing = [f' android:{k}="{v}"' for k, v in attrs.items() if f"{{{namespace}}}{k}" not in node.attrib]
            if missing and b"xmlns:android=" in raw:
                edited = re.sub(rb"<!--.*?-->|<application\b", lambda m: m[0] if m[0].startswith(b"<!--")
                                else m[0] + "".join(missing).encode(), raw, flags=re.DOTALL)
                ElementTree.fromstring(edited)
                files["AndroidManifest.xml"] = edited
    warnings = await asyncio.to_thread(validate_launcher, main, files, adaptive, rounded)
    result = await publish(ctx, main, files)
    if warnings:
        result.data["warnings"] = warnings
        result.output += "\n" + "\n".join(warnings)
    if result.ok and manifest.exists():
        result.output += "\nManifest: android:icon=\"@mipmap/ic_launcher\""
        if rounded:
            result.output += ' android:roundIcon="@mipmap/ic_launcher_round"'
    return result
