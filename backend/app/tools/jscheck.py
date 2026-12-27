"""JavaScript syntax check with a real engine: Node compiles the code (vm.Script, nothing runs) and says the exact
line of a syntax error. Used after every write / edit of a .js file and of a page with inline <script> blocks (HTML,
PHP, templates), and to locate the "Uncaught SyntaxError" a browser reports without a place.

Why: tree-sitter's grammar is lenient - `this.el?.textContent = total` ("Invalid left-hand side in assignment") parsed
fine, the page stopped working and the model searched a 1,200-line file from the console message alone (live
2026-12-05). Without Node the old check (tree-sitter) stays."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

CHECKER = r"""
const vm = require('vm');
let data = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => data += d);
process.stdin.on('end', () => {
  const out = [];
  for (const it of JSON.parse(data)) {
    let code = it.code, pre = 0;
    if (it.module) {
      code = code.replace(/^[ \t]*import\s+(?:[\s\S]*?\sfrom\s*)?['"][^'"\n]+['"][ \t]*;?/gm, m => m.replace(/[^\n]/g, ' '))
                 .replace(/^([ \t]*)export\s+default\s+/gm, '$1void ')
                 .replace(/^([ \t]*)export\s+(?=(?:async\s+)?(?:const|let|var|function|class)\b)/gm, '$1')
                 .replace(/^[ \t]*export\s*(?:\*|\{[^}]*\})(?:\s*from\s*['"][^'"\n]+['"])?[ \t]*;?/gm, m => m.replace(/[^\n]/g, ' '));
      code = "(async function(){'use strict';\n" + code + "\n})";
      pre = 1;
    }
    try {
      new vm.Script(code, {filename: 'chk.js'});
      out.push(null);
    } catch (e) {
      if (!(e instanceof SyntaxError)) { out.push(null); continue; }
      const m = /chk\.js:(\d+)/.exec(String(e.stack || ''));
      out.push({line: m ? Math.max(1, +m[1] - pre) : 0, message: e.message});
    }
  }
  process.stdout.write(JSON.stringify(out));
});
"""

# Node's own TypeScript parser (22.13+). "Unsupported" (enum, namespace) is valid code it only cannot strip.
TS_CHECKER = r"""
const strip = require('module').stripTypeScriptTypes;
let data = '';
process.removeAllListeners('warning');
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => data += d);
process.stdin.on('end', () => {
  if (!strip) return process.stdout.write('?');
  try { strip(data); process.stdout.write('ok'); } catch (e) {
    process.stdout.write(e.code === 'ERR_INVALID_TYPESCRIPT_SYNTAX' ? 'bad' : e.code === 'ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX' ? 'ok' : '?');
  }
});
"""

JS_EXT = {".js", ".mjs", ".cjs"}
PAGE_EXT = {".html", ".htm", ".php", ".phtml", ".twig", ".tpl", ".ejs", ".hbs", ".vue", ".svelte"}
_SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.S | re.I)
_PHP = re.compile(r"<\?(?:php\b|=)?(.*?)(?:\?>|$)", re.S)
# What ends PHP code: a ?> that is not inside a string, a comment or a heredoc.
_PHP_TOKEN = re.compile(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|/\*.*?\*/|(?://|\#(?!\[))(?:(?!\?>)[^\n])*"""
                        r"""|<<<[ \t]*(['"]?)(\w+)\1\r?\n.*?\n[ \t]*\2\b|\?>""", re.S)
_TPL = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|@\{.*?\}", re.S)
_MODULE = re.compile(r"(?m)^[ \t]*(?:import\s+(?:[\w*{]|['\"])|export\s+(?:default|const|let|var|function|class|async|\{|\*))")
_JS_TYPES = ("", "text/javascript", "application/javascript", "module")

HINTS = [
    (re.compile(r"Invalid left-hand side in assignment"), r"\?\.[\w$]+(?:\[[^\]]*\])?\s*[-+*/]?=(?!=)",
     "optional chaining (?.) cannot be assigned to - write `if (x) x.prop = value;` instead of `x?.prop = value`"),
    (re.compile(r"Unexpected token '?<'?"), r"<\?|<%",
     "server template code (<?php ... ?>) inside the script printed something that is not JavaScript - use "
     "json_encode for values"),
    (re.compile(r"Unexpected (?:identifier|string)"), r"'[^']*\w'\w",
     "an unescaped quote inside a string ('6'li') ends it early - use \" or \\'"),
]

_NODE: list = []


def node() -> str | None:
    if not _NODE:
        _NODE.append(shutil.which("node"))
    return _NODE[0]


def _node_run(args: list[str], text: str, timeout: float) -> str:
    """Node's output, or "" after the timeout. subprocess.run waits for the pipes without a limit once it has killed a
    program on Windows: when something else held one open, the write of a file never came back (2026-12-23)."""
    p = subprocess.Popen([node(), *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         text=True, encoding="utf-8", errors="replace",
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        return p.communicate(text, timeout=timeout)[0] or ""
    except subprocess.TimeoutExpired:
        p.kill()
        try:
            p.communicate(timeout=2)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            pass
        return ""


def check(items: list[dict], timeout: float = 10) -> list[dict | None] | None:
    """[{"code", "module"}] -> per item None (it compiles) or {"line", "message"}; None when Node is not there."""
    exe = node()
    if not exe or not items:
        return None if not exe else []
    try:
        out = json.loads(_node_run(["-e", CHECKER], json.dumps(items), timeout) or "null")
        return out if isinstance(out, list) and len(out) == len(items) else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def ts_parses(text: str, timeout: float = 10) -> bool | None:
    """Does this TypeScript parse? None when Node is missing or too old to say."""
    exe = node()
    if not exe:
        return None
    try:
        out = _node_run(["--no-warnings", "-e", TS_CHECKER], text, timeout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return {"ok": True, "bad": False}.get(out.strip())


def _blank(m: re.Match, value: str = "") -> str:
    """Server template code inside a script: an echoed value becomes null, a statement nothing; lines are kept."""
    return value + "\n" * m.group(0).count("\n")


def _php_part(m: re.Match) -> str:
    head = m.group(0)[:12].lower()
    echo = head.startswith("<?=") or re.match(r"<\?php\s+(echo|print)\b", m.group(0), re.I)
    return _blank(m, "null" if echo else "")


def _php_spans(text: str) -> list[tuple[int, int]]:
    spans, at = [], 0
    while m := re.compile(r"<\?(?:php\b|=)", re.I).search(text, at):
        end = next((t.end() for t in _PHP_TOKEN.finditer(text, m.end()) if t.group(0) == "?>"), len(text))
        spans.append((m.start(), end))
        at = end
    return spans


def inline_scripts(text: str) -> list[dict]:
    """The page's inline scripts: code (template parts neutralised), first line in the file, module or not."""
    out = []
    # A "<script" inside PHP code is a string or a regex of the program ('#<script\\b[^>]*>#'), not a script of the page:
    # four sound files of a WordPress plugin were called broken for it (2026-12-20).
    php = _php_spans(text)
    for m in _SCRIPT.finditer(text):
        if any(a <= m.start() < b for a, b in php):
            continue
        attrs, body = m.group(1), m.group(2)
        kind = (re.search(r"\btype\s*=\s*[\"']?([\w/+.-]+)", attrs, re.I) or [None, ""])[1].lower()
        if kind not in _JS_TYPES or not body.strip() or re.search(r"\bsrc\s*=", attrs, re.I):
            continue
        code = _TPL.sub(lambda x: _blank(x, "null"), _PHP.sub(_php_part, body))
        out.append({"code": code, "module": kind == "module" or bool(_MODULE.search(code)),
                    "line": text.count("\n", 0, m.start(2)) + 1})
    return out


def hint(message: str, line_text: str) -> str:
    for msg_rx, code_rx, text in HINTS:
        if msg_rx.search(message) and re.search(code_rx, line_text):
            return text
    return ""


def file_errors(path: Path, text: str | None = None) -> list[tuple[int, str]] | None:
    """[(line, "message: code of that line (hint)")] for a .js file or a page's inline scripts; [] when it compiles,
    None when this check cannot run (no Node, other file type)."""
    ext = path.suffix.lower()
    if ext not in JS_EXT and ext not in PAGE_EXT:
        return None
    if text is None:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
    if ext in JS_EXT:
        items = [{"code": text.lstrip("﻿"), "module": ext == ".mjs" or (ext == ".js" and bool(_MODULE.search(text))),
                  "line": 1}]
        if text.startswith("#!"):
            items[0]["code"] = "//" + items[0]["code"]
    else:
        items = inline_scripts(text)
        if not items:
            return []
    res = check([{"code": i["code"], "module": i["module"]} for i in items])
    if res is None:
        return None
    lines = text.split("\n")
    out = []
    for item, err in zip(items, res):
        if not err:
            continue
        ln = item["line"] + max(0, int(err.get("line") or 1) - 1)
        if ln > len(lines) or not "".join(lines[ln - 1:]).strip():  # the closing bracket of the frame around the code
            ln = max((i for i, x in enumerate(lines, 1) if x.strip()), default=1)
            err = {**err, "message": "the code ends here while a {, (, [ or ` opened further up is still open"}
        code = lines[ln - 1].strip()[:160] if 0 < ln <= len(lines) else ""
        tip = hint(err.get("message", ""), code)
        out.append((ln, f"{err.get('message', 'syntax error')}: {code}" + (f"  (fix: {tip})" if tip else "")
                    + ("" if ext in JS_EXT else "  [inline <script>]")))
    return out
