"""write_file: the file on disk is what the tool wrote, and a file of a known format parses.

Checks, in order: the file exists; its text matches what was written (exact text, or the sha the tool recorded -
line endings are not a difference); it parses: Python (compile), JSON, TOML, XML / SVG, YAML (when PyYAML is
installed), and the other languages the syntax checker knows (JavaScript by Node, tree-sitter grammars)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .core import Finding, Result

TEXT_LIMIT = 20_000_000  # bytes read back for the comparison / the parse; larger files are not parsed


def norm(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def text_sha(text: str) -> str:
    return hashlib.sha256(norm(text).encode("utf-8", "surrogatepass")).hexdigest()


def parse_errors(path: Path, text: str) -> tuple[list[str], list[str]]:
    """(errors, what was checked) of a text file of a known format."""
    s = path.suffix.lower()
    try:
        if s == ".json":
            json.loads(text.lstrip("﻿"))
            return [], ["JSON parses"]
        if s == ".toml":
            import tomllib
            tomllib.loads(text)
            return [], ["TOML parses"]
        if s in (".xml", ".svg", ".xsd", ".xsl", ".plist", ".csproj", ".resx"):
            import xml.etree.ElementTree as ET
            ET.fromstring(text.lstrip("﻿").encode("utf-8"))
            return [], ["XML parses"]
        if s in (".yaml", ".yml"):
            try:
                import yaml
            except ImportError:
                return [], []
            list(yaml.safe_load_all(text))
            return [], ["YAML parses"]
    except Exception as e:  # noqa: BLE001 - each parser has its own error type; any of them means "does not parse"
        return [f"{s[1:].upper()} does not parse: {str(e).splitlines()[0][:200] if str(e) else type(e).__name__}"], []
    try:
        from ..tools.syntax import LANG, check_syntax
        errs = check_syntax(path)
    except Exception:  # noqa: BLE001 - no grammar / no Node: not checked
        return [], []
    if errs:
        return [f"line {ln}: {txt}" for ln, txt in errs], []
    # None: nothing looked at it. It was reported as checked all the same, so a broken .php / .ts passed (2026-12-20).
    return [], ["syntax"] if errs is not None and (s in LANG or s in (".html", ".htm")) else []


def verify(path: Path, expected_text: str | None = None, expected_sha: str | None = None) -> Result:
    path = Path(path)
    target = path.name
    if not path.is_file():
        return Result.of("file", [Finding("FILE_MISSING", "error", "the file on disk", "no file",
                                          f"{target} is not on disk after the write")], target=target)
    findings, checked, not_checked = [], [], []
    try:
        if path.stat().st_size > TEXT_LIMIT:
            return Result.of("file", [], checked=["exists"], not_checked=["content (file too large)"], target=target)
        text = path.read_bytes().decode("utf-8", errors="replace")
    except OSError as e:
        return Result.of("file", [Finding("FILE_UNREADABLE", "error", "a readable file", str(e)[:120],
                                          f"{target} cannot be read back: {e}")], target=target)
    if expected_text is not None or expected_sha:
        want = expected_sha or text_sha(expected_text or "")
        if text_sha(text) != want:
            got, exp = norm(text), norm(expected_text) if expected_text is not None else None
            where = ""
            if exp is not None:
                i = next((k for k, (a, b) in enumerate(zip(got, exp)) if a != b), min(len(got), len(exp)))
                where = f" (first difference at character {i}; disk {len(got)} chars, written {len(exp)} chars)"
            findings.append(Finding("FILE_MISMATCH", "error", "the text that was written", "different text on disk",
                                    f"{target} on disk is not what was written{where}"))
        else:
            checked.append("content matches what was written")
    for msg in (errs := parse_errors(path, text))[0]:
        findings.append(Finding("SYNTAX_ERROR", "error", "a file that parses", msg[:200], f"{target}: {msg}"))
    checked += errs[1]
    return Result.of("file", findings, facts={"bytes": len(text.encode("utf-8"))}, checked=checked,
                     not_checked=not_checked, target=target)
