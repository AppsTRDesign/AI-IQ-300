"""Read local Gradle JUnit results and retain failed behavior across test rewrites."""
import hashlib
import re
from xml.etree import ElementTree

from .calculator_checks import LABELS


def methods(text):
    """Named Kotlin/Java test bodies. Comments and string literals cannot supply assertions."""
    text = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/',
                  lambda m: " " if m[0].startswith("/") else m[0], text)
    mask = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"', lambda m: " " * len(m[0]), text)
    for m in re.finditer(r"\b(?:fun|void)\s+(\w+)\s*\([^)]*\)[^{;=]*\{", mask):
        depth = 1
        for token in re.finditer("[{}]", mask[m.end():]):
            depth += 1 if token[0] == "{" else -1
            if depth == 0:
                end = m.end() + token.start()
                body = text[m.end():end]
                assertions = re.findall(r"\b(?:assert\w*|verify|check|expect|should\w*)\s*\(", mask[m.end():end])
                if not assertions or re.fullmatch(r"\s*(?:assert(?:True)?|check)\s*\(\s*true\s*\)\s*;?\s*",
                                                   body, re.IGNORECASE):
                    yield m[1], set()
                else:
                    yield m[1], behavior(body)
                break


def behavior(body):
    # A localized button id and the keyboard spelling describe the same operation.
    # Require inputs AND an observed result, not just a method name containing "add".
    events = re.finditer(
        r'\bbtn_(\w+)\b[^\n;]*?\.perform\s*\(\s*click\s*\('
        r'|(?:onDigit|onOperator|press|click|input)\s*\(\s*(?:[\w.]+,\s*)?["\x27]([^"\x27]+)["\x27]'
        r'|(?:assertEquals|matches\s*\(\s*withText|assertTextEquals)\s*\(\s*["\x27]?([\d.,-]+)', body)
    keys, scenarios = [], set()
    for event in events:
        button, key, result = event.groups()
        if result:
            if (len(keys) == 4 and keys[0].isdecimal() and keys[2].isdecimal() and keys[3] == "equals"
                    and keys[1] in {"add", "subtract", "multiply", "divide"}):
                scenarios.add(f"{keys[1]}({keys[0]},{keys[2]})={result.rstrip(',')}")
            keys.clear()
        elif LABELS.get(button or key) == "clear":
            keys.clear()
        else:
            keys.append(LABELS.get(button or key, "?"))
    if scenarios:
        return scenarios
    # Preserve the actual assertion/input sequence when no domain adapter applies.
    normalized = re.sub(r"\s+", "", body)
    return {"case:" + hashlib.sha256(normalized.encode()).hexdigest()[:20]}


def inspect_reports(paths, sources):
    cases, passed, lost = {}, set(), set()
    stats = {"discovered": 0, "skipped": 0, "verified": 0, "failed": 0}
    for path in sources:
        if path.suffix not in (".kt", ".java") or path.stat().st_size > 1_000_000:
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        package = re.search(r"(?m)^\s*package\s+([\w.]+)", text)
        owner = ((package[1] + ".") if package else "") + path.stem
        cases.update({(owner, key): value for key, value in methods(text)})
    for path in paths:
        if path.stat().st_size > 8_000_000:
            raise ValueError("oversized test report")
        raw = path.read_bytes()
        if b"<!DOCTYPE" in raw.upper():
            raise ValueError("unexpected XML doctype")
        try:
            tree = ElementTree.fromstring(raw)
        except ElementTree.ParseError as exc:
            raise ValueError("invalid test report") from exc
        failures_before = stats["failed"]
        declared = sum(int(tree.get(k, 0)) for k in ("errors", "failures"))
        if tree.get("tests") is not None and int(tree.get("tests")) != len(list(tree.iter("testcase"))):
            raise ValueError("JUnit discovery count does not match test cases")
        for case in tree.iter("testcase"):
            stats["discovered"] += 1
            if case.find("skipped") is not None or case.get("status") in ("skipped", "notrun"):
                stats["skipped"] += 1
                continue
            key = (case.get("classname", ""), case.get("name", "").split("[")[0].removesuffix("()"))
            checks = cases.get(key, set())
            if case.find("failure") is not None or case.find("error") is not None:
                lost.update(checks or {".".join(key)})
                stats["failed"] += 1
            elif checks:
                stats["verified"] += 1
                passed.update(checks)
        stats["failed"] = max(stats["failed"], failures_before + declared)
    return stats, passed, lost
