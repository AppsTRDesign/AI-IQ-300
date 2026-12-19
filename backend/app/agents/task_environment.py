"""Short, request-local build facts shared by the chat loop and CLI bridge."""
import re
from pathlib import Path

from ..tools.registry import TOOLS
from ..tools.shell_tools import DEFAULT_SHELL

_ANDROID = re.compile(r"\b(?:android\w*|apk\w*|aab|adb|gradlew?|jetpack compose|sdkmanager|avdmanager|"
                      r"assembledebug\w*|connected\w*androidtest|mobil uygulama\w*)\b", re.IGNORECASE)
_BUILD = re.compile(r"\b(?:derle\w*|build|compile|run|test|çalıştır\w*|debug)\b", re.IGNORECASE)
_PROSE = re.compile(r"\b(?:makale\w*|şiir\w*|hik[aâ]ye\w*|yazı\w* yaz|metin yaz|tanıtım metni\w*|çevir\w*|"
                    r"article|essay|poem|story|translate|blog post)\b", re.IGNORECASE)
_PROGRAMS = {
    "python": r"python\d*|pytest|django|fastapi|flask|pip|py",
    "node": r"node(?:js)?|npm|pnpm|yarn|vite|react|next\.js|typescript|javascript|vue|express",
    "npm": r"npm|npx", "pnpm": "pnpm", "yarn": "yarn", "bun": "bun",
    "php": r"php|laravel|wordpress|composer", "composer": r"composer|laravel",
    "docker": r"docker|dockerfile", "git": r"git|github|commit", "gh": "gh",
    "java": r"java|javac|jdk|maven", "dotnet": r"dotnet|\.net|csharp",
    "rustc": r"rust|cargo|rustc", "go": r"golang|go (?:build|test|run|mod)",
    "ffmpeg": r"ffmpeg|ffprobe|video|mp[34]|wav|ses dönüştür\w*",
}


def scope(root, request):
    """Do not walk projects or inspect an SDK for a writing task."""
    if _PROSE.search(request) and not _BUILD.search(request):
        return False, (), ""
    fields = [key for key, words in _PROGRAMS.items() if re.search(r"(?<!\w)(?:" + words + r")\b", request, re.IGNORECASE)]
    android = bool(_ANDROID.search(request))
    folder = ""
    if android or _BUILD.search(request):
        def gradle(p):
            return any((p / f).is_file() for f in ("settings.gradle", "settings.gradle.kts",
                                                    "app/src/main/AndroidManifest.xml"))
        try:
            root = Path(root)
            resolved_root = root.resolve()
            if gradle(root):
                folder = "."
            else:
                candidates = [p for p in root.iterdir() if not p.name.startswith(".")
                              and p.name not in {"node_modules", "vendor", "build", "dist", "data"}
                              and p.is_dir() and p.resolve().parent == resolved_root and gradle(p)]
                named = [p for p in candidates if p.name.casefold() in request.casefold()]
                if len(named or candidates) == 1:
                    folder = (named or candidates)[0].name
            android = android or bool(folder)
            if not android and not fields:
                for file, program in (("package.json", "node"), ("pyproject.toml", "python"),
                                      ("composer.json", "php"), ("Cargo.toml", "rustc"), ("go.mod", "go")):
                    if (root / file).is_file():
                        fields.append(program)
        except (OSError, RuntimeError):
            pass
    if android and "java" in fields:
        fields.remove("java")  # the build JDK can differ from the PATH runtime
    return android, tuple(fields), folder


async def brief(ctx, selection, offered):
    android, fields, folder = selection
    names = set(TOOLS) if offered is None else set(offered)
    use_mobile = android and "mobile_env" in names
    shell = bool(names & {"run", "start"})
    use_software = fields and shell and "software_info" in names
    if not use_mobile and not use_software:
        return ""
    cache = ctx.__dict__.setdefault("environment_facts", {})

    async def facts(name, **args):
        key = (name, tuple(fields) if name == "software_info" else ())
        if key not in cache:
            result = await TOOLS[name].fn(ctx, {**args, "compact": True}, "")
            cache[key] = result.output if result.ok else f"{name} unavailable"
        return cache[key]

    relevant = ["run", "read_file", "write_file", "edit_file"]
    if use_mobile:
        relevant.append("mobile_env")
    if use_software:
        relevant.append("software_info")
    tools = [t for t in relevant if t in names]
    lines = ["# Task environment", "Available here: " + ", ".join(tools)]
    if shell:
        lines.append(f"App shell: {DEFAULT_SHELL}")
    if use_mobile:
        if folder:
            lines.append(f"Gradle project: {folder} (run cwd relative to the working directory)")
        lines.append("mobile_env action=status (build only; '-' means unknown or missing)")
        lines.append(await facts("mobile_env", action="status"))
        from ..tools.mobile import COMPAT
        matrix = COMPAT["36"]
        lines.append("New API 36: " + ", ".join(f"{k}={matrix[k]}" for k in ("agp", "gradle", "kotlin", "jdk"))
                     + ". mobile_env scaffold ui=xml|compose. Existing project: preflight first, preserve pins.")
    if use_software:
        lines.append(await facts("software_info", fields=list(fields)))
    return "\n".join(lines)
