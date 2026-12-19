"""Task-local build diagnostics. Never store command text or credentials in retry keys."""
import hashlib
import re
from pathlib import Path

from . import task_proof


def category(text):
    for kind, pattern in (
        ("http", r"\b(?:HTTP(?:/\d(?:\.\d)?)?|status code|response code)\D{0,8}([45]\d\d)\b"),
        ("dns", r"UnknownHostException|getaddrinfo failed|name resolution|no such host"),
        ("timeout", r"timed? ?out|timeout(?:exception)?"),
        ("network", r"connection (?:refused|reset)|network is unreachable|SSLHandshakeException"),
        ("version", r"minimum supported Gradle|requires (?:Java|Gradle)|incompatible version|unsupported class file"),
        ("plugin", r"plugin .+? was not found|error resolving plugin|plugin .*? not found"),
        ("repository", r"no repositories are defined|could not find [\w.-]+:|failed to resolve:"),
    ):
        if m := re.search(pattern, text, re.IGNORECASE):
            return f"http {m[1]}" if kind == "http" else kind
    return ""


def build_key(ctx, cwd, line):
    if not re.search(r"""(?i)\bgradlew?(?:\.bat)?['"]?\s+""", line):
        return None
    # Never suppress a compound command: it might contain the fix.
    if re.search(r"[;&|\n]", line.lstrip().removeprefix("&")):
        return None
    root = Path(cwd)
    if not root.is_relative_to(ctx.root.resolve()):
        return None
    if target := re.search(r"""(?:^|\s)(?:-p|--project-dir)[=\s]+("[^"]+"|'[^']+'|\S+)""", line):
        root = (root / target[1].strip("\"'")).resolve()
        if not root.is_relative_to(ctx.root.resolve()):
            return None
    stage = "unit" if "UnitTest" in line else "test_apk" if "AndroidTest" in line else "build"
    configs = [p for p in task_proof.inputs(root / "app", stage) if p.is_file()]
    configs += [root / "gradle/wrapper/gradle-wrapper.properties", root / "local.properties", root / "gradle/wrapper/gradle-wrapper.jar"]
    target = re.sub(r"(?:^|\s)(?:--(?:stacktrace|info|debug|no-daemon|console=\w+)|-q)(?=\s|$)", " ", line)
    identity = hashlib.sha256((" ".join(target.split()) + str(root)).encode()).hexdigest()
    return identity, task_proof.fingerprint(configs)


def failed(ctx, key, text):
    kind = category(text)
    if not kind:
        return ""
    note = f"\n[Failure category: {kind}]"
    if kind in ("version", "plugin", "repository", "http 404"):
        if key:
            ctx.__dict__.setdefault("build_failures", {})[key] = kind
        note += (" Check the requested version and repository in the project README, settings.gradle(.kts), "
                 "libs.versions.toml and wrapper properties. Check the plugin's official release notes if needed. "
                 "A missing artifact is not evidence of being offline.")
    return note


def converter_hint(ctx, command):
    """Smoke-test the bundled renderer before a speculative package install."""
    if not re.search(r"(?i)\b(?:pip3?|npm)\s+(?:install|i)\s+(?:-[-\w]+\s+)*(?:cairosvg|sharp)\b", command):
        return ""
    goal = getattr(ctx, "goal", "")
    if not re.search(r"(?i)svg|icon|ikon|simge", goal) or re.search(r"(?i)cairosvg|sharp", goal):
        return ""
    try:
        from .android_assets import icons
        icons(b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8"/></svg>',
              False, False)
    except (ImportError, RuntimeError, ValueError, OSError):
        return ""
    return ("The bundled PyMuPDF + Pillow renderer passed an SVG to PNG test. Use mobile_env "
            "action=generate_icons source=icon.svg project=... for launcher icons. "
            "For a required project dependency use the project's environment and normal installation permissions.")
