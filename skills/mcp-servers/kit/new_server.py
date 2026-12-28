"""A small MCP server of one's own, ready to run and to fill: Python or Node, one file, with a sample tool, checked inputs and errors a model can use.
Usage: <new folder> --name weather --tools "today:city,days?|search:query" [--lang python|node]

Tools: "name:argument,optional?" separated by |. Python has no packages to install (plain JSON over stdin / stdout); Node uses the official SDK. Then try it with
mcp-servers/probe and connect it with mcp_add. Fewer, bigger tools are better than one per address of an API.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

PY = '''"""%(name)s: MCP server over stdin / stdout. Logs go to stderr, never to stdout."""
import json
import sys


class Wrong(Exception):
    """Something the model can put right: say what was wrong and what would work."""

%(fns)s

TOOLS = %(tools)s
RUN = {%(run)s}


def answer(m):
    method, p = m.get("method"), m.get("params") or {}
    if method == "initialize":
        return {"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "%(name)s", "version": "0.1.0"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        t = next((t for t in TOOLS if t["name"] == p.get("name")), None)
        if not t:
            raise KeyError(p.get("name"))
        args = p.get("arguments") or {}
        try:
            if gone := [k for k in t["inputSchema"]["required"] if k not in args]:
                raise Wrong("missing: " + ", ".join(gone))
            if more := [k for k in args if k not in t["inputSchema"]["properties"]]:
                raise Wrong("unknown: " + ", ".join(more) + "; there are " + ", ".join(t["inputSchema"]["properties"]))
            out = RUN[t["name"]](**args)
            return {"content": [{"type": "text", "text": out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)}]}
        except Exception as e:  # the model reads it and tries again
            print(f"{t['name']}: {e!r}", file=sys.stderr)
            return {"content": [{"type": "text", "text": str(e) if isinstance(e, Wrong) else f"{type(e).__name__}: {e}"}], "isError": True}
    raise KeyError(method)


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\\n")
    for line in sys.stdin:
        if not line.strip():
            continue
        m = json.loads(line)
        if "id" not in m:
            continue
        r = {"jsonrpc": "2.0", "id": m["id"]}
        try:
            r["result"] = answer(m)
        except KeyError as e:
            r["error"] = {"code": -32601, "message": f"not known: {e}"}
        print(json.dumps(r, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
'''
JS = '''// %(name)s: MCP server over stdin / stdout. Logs go to stderr (console.error), never to stdout.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new McpServer({ name: "%(name)s", version: "0.1.0" });
const say = x => ({ content: [{ type: "text", text: typeof x === "string" ? x : JSON.stringify(x) }] });

%(fns)s
await server.connect(new StdioServerTransport());
'''


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not o.get("name") or not o.get("tools"):
        print(__doc__)
        raise SystemExit(2)
    d, name = Path(plain[0]), re.sub(r"[^\w-]+", "-", o["name"])
    tools = []
    for t in o["tools"].split("|"):
        n, _, a = t.strip().partition(":")
        if not re.fullmatch(r"[A-Za-z]\w*", n):
            raise SystemExit(f'"{n}" is no tool name (letters, digits, _)')
        tools.append((n, [(x.strip().rstrip("?"), x.strip().endswith("?")) for x in a.split(",") if x.strip()]))
    if d.exists() and any(d.iterdir()):
        raise SystemExit(f"{d} is not empty")
    d.mkdir(parents=True, exist_ok=True)
    if o.get("lang", "python") == "python":
        fns = "".join(f'\n\ndef {n}({", ".join(k + ("=None" if q else "") for k, q in a)}):\n    raise Wrong("[[{n} is not written yet]]")' for n, a in tools)
        spec = [{"name": n, "description": f"[[what {n} gives and when to use it, in one sentence; units and forms of the arguments]]", "inputSchema": {"type": "object", "properties": {k: {"type": "string", "description": "[[what, with an example]]"} for k, _ in a}, "required": [k for k, q in a if not q]}} for n, a in tools]
        (d / "server.py").write_text(PY % {"name": name, "fns": fns, "tools": json.dumps(spec, indent=4, ensure_ascii=False), "run": ", ".join(f'"{n}": {n}' for n, _ in tools)}, encoding="utf-8")
        run = ["python", str((d / "server.py").resolve())]
    else:
        fns = "".join(f'server.registerTool("{n}", {{ description: "[[what {n} gives and when to use it]]", inputSchema: {{ ' + ", ".join(f'{k}: z.string(){".optional()" if q else ""}.describe("[[what, with an example]]")' for k, q in a) + f' }} }}, async ({{ {", ".join(k for k, _ in a)} }}) => {{\n  throw new Error("[[{n} is not written yet]]");\n}});\n\n' for n, a in tools)
        (d / "server.mjs").write_text(JS % {"name": name, "fns": fns}, encoding="utf-8")
        (d / "package.json").write_text(json.dumps({"name": name, "version": "0.1.0", "private": True, "type": "module", "dependencies": {"@modelcontextprotocol/sdk": "^1.20.0", "zod": "^3.25.0"}}, indent=2), encoding="utf-8")
        run = ["node", str((d / "server.mjs").resolve())]
        print(f"first: npm install (in {d})")
    print(f"{d}: {len(tools)} tools. Write their bodies and texts ([[...]]), then\n  mcp-servers/probe {run[0]} \"{run[1]}\" --call {tools[0][0]} " + json.dumps({k: "..." for k, q in tools[0][1] if not q}) + f"\n  mcp_add id={name} command={run[0]} args={json.dumps(run[1:])}")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
