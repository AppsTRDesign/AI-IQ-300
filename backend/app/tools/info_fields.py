"""Shared field names, input schemas and plain-text output for inventory tools."""
from __future__ import annotations

import json

from ..hostinfo import CLI_PROBES

SYSTEM = ("now", "os", "computer", "cpu", "cores_threads", "ram", "gpu", "vram", "drives", "app", "board")
HARDWARE = ("cpu", "gpu", "ram", "board", "bios", "disks", "network", "monitors", "battery", "os",
            "system", "hostname", "vram", "volumes", "cores", "threads", "ram_total", "build", "driver")
SOFTWARE = (*CLI_PROBES, "app", "working_folder", "shells", "cli_tools_on_path", "app_toolchain", "tool_paths",
            "python_packages", "npm_global_packages", "mcp_servers", "android_kotlin_toolchain",
            "web_search", "media_services", "github", "skills", "agents", "commands", "models", "counts")
MOBILE = ("android_sdk", "platforms", "build_tools", "emulator", "system_images", "avds", "gradle",
          "jdk", "maestro", "kotlin", "flutter", "tool_paths")
HEALTH = ("app", "version", "access", "workspace", "disk", "providers", "pool", "mcp", "agents")
ALIASES = {"processor": "cpu", "memory": "ram", "motherboard": "board", "net": "network",
           "sdk": "android_sdk", "model_pool": "pool", "mcp_servers": "mcp", "coding_agents": "agents",
           "disk_space": "disk", "cli": "cli_tools_on_path", "packages": "python_packages"}


def description(valid):
    aliases = " Aliases: processor=cpu, memory=ram, motherboard=board." if "cpu" in valid else ""
    return " fields: " + ", ".join(valid) + "." + aliases + " compact=true returns one key: value per line."


def params(valid):
    return {"fields": {"type": "array", "items": {"type": "string"},
                       "description": "Collect only: " + ", ".join(valid)},
            "compact": {"type": "boolean", "description": "One key: value per line"}}


def options(args, valid):
    """The native bridge stringifies arrays and booleans. Also accept CSV in tag calls."""
    compact = str(args.get("compact", "")).strip().lower() in ("true", "1")
    names = args.get("fields")
    if names is None:
        return None, compact, False
    if isinstance(names, str):
        try:
            names = json.loads(names)
        except ValueError:
            pass
    if not isinstance(names, list):
        names = str(names).split(",")
    selected = set()
    unknown = False
    for name in names:
        key = str(name).strip().lower()
        if key not in valid:
            key = ALIASES.get(key, key)
        if key in valid:
            selected.add(key)
        else:
            unknown = True
    return selected, compact, unknown


def lines(data: dict) -> list[str]:
    """Flatten nested values into unambiguous keys, including multiple devices."""
    out = []

    def emit(key, value):
        if isinstance(value, dict) and value:
            for k, v in value.items():
                emit(f"{key}.{k}", v)
        elif isinstance(value, list) and any(isinstance(v, (dict, list)) for v in value):
            for i, v in enumerate(value):
                emit(f"{key}[{i}]", v)
        else:
            if isinstance(value, (list, tuple)):
                value = ", ".join(map(str, value))
            text = str(value) if value is not None and value != {} and value != "" else "-"
            out.append(f"{key}: {text}")

    for key, value in data.items():
        emit(key, value)
    return [" ".join(line.splitlines()) for line in out]


def render(data, compact, valid, unknown=False):
    if unknown:
        data["valid_fields"] = list(valid)
    if compact:
        return "\n".join(lines(data))
    return json.dumps(data, ensure_ascii=False, indent=1, default=str)
