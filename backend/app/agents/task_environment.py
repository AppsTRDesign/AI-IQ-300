"""Short, request-local build facts shared by the chat loop and CLI bridge."""
from pathlib import Path

from ..tools.registry import TOOLS
from ..tools.shell_tools import DEFAULT_SHELL

def scope(root) -> tuple[bool, str]:
    """(an Android project is in the working folder, its folder). Read from the files, never from the message."""
    def gradle(p):
        return any((p / f).is_file() for f in ("settings.gradle", "settings.gradle.kts",
                                                "app/src/main/AndroidManifest.xml"))
    try:
        root = Path(root)
        if gradle(root):
            return True, "."
        found = [p.name for p in root.iterdir() if not p.name.startswith(".") and p.is_dir()
                 and p.name not in {"node_modules", "vendor", "build", "dist", "data"} and gradle(p)]
        if found:
            return True, found[0] if len(found) == 1 else ""
    except (OSError, RuntimeError, TypeError):
        pass
    return False, ""


async def brief(ctx, selection, offered):
    android, folder = selection
    names = set(TOOLS) if offered is None else set(offered)
    use_mobile = android and "mobile_env" in names
    shell = bool(names & {"run", "start"})
    if not use_mobile:
        return ""
    cache = ctx.__dict__.setdefault("environment_facts", {})

    async def facts(name, **args):
        key = name
        if key not in cache:
            result = await TOOLS[name].fn(ctx, {**args, "compact": True}, "")
            cache[key] = result.output if result.ok else f"{name} unavailable"
        return cache[key]

    relevant = ["run", "read_file", "write_file", "edit_file"]
    relevant.append("mobile_env")
    tools = [t for t in relevant if t in names]
    lines = ["# Task environment", "Available here: " + ", ".join(tools)]
    from .. import places
    if shell and not places.for_ctx(ctx):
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
    return "\n".join(lines)
