"""The one result shape of every verifier (documents, files, edits, commands, git, pictures, media, browser,
workflows): a status and findings, deterministic, no AI call.

  PASS        everything that applies was checked and holds
  PARTIAL     only warnings (the work is there, something is worth fixing)
  FAILED      an error finding: the tool's effect is not what it claims
  UNVERIFIED  something could not be checked and nothing failed - never reported as passing"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

STATUSES = ("PASS", "PARTIAL", "FAILED", "UNVERIFIED")


def made(status) -> bool:
    """The tool's work is there: anything but a measured failure (plan 1/29, 2026-12-09). PARTIAL (warnings only) and
    UNVERIFIED (could not be checked) documents and files are made; reading them as "not done" froze the to-do list
    and sent models to build finished documents again. The one rule for the list, the status block and the engine."""
    return bool(status) and str(status).upper() not in ("FAILED", "")


@dataclass
class Finding:
    code: str
    severity: str  # "error" | "warning" | "unverified"
    expected: str
    actual: str
    message: str
    repairable: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


def status_of(findings: list) -> str:
    sev = {f.severity for f in findings}
    if "error" in sev:
        return "FAILED"
    if "unverified" in sev:
        return "UNVERIFIED"
    if "warning" in sev:
        return "PARTIAL"
    return "PASS"


@dataclass
class Result:
    status: str
    kind: str
    findings: list = field(default_factory=list)
    facts: Any = None
    checked: list = field(default_factory=list)
    not_checked: list = field(default_factory=list)
    target: str = ""  # the file / command / page the result is about

    @classmethod
    def of(cls, kind: str, findings: list, facts: Any = None, checked: list | None = None,
           not_checked: list | None = None, target: str = "") -> "Result":
        return cls(status_of(findings), kind, list(findings), facts, list(checked or []), list(not_checked or []),
                   target)

    def errors(self) -> list:
        return [f for f in self.findings if f.severity == "error"]

    def problems(self) -> list[str]:
        """The error and unverified findings as one line each (what must be fixed or stated)."""
        return [f.message for f in self.findings if f.severity in ("error", "unverified")]

    def signature(self) -> str:
        return "|".join(sorted(f"{f.code}:{f.expected}" for f in self.findings if f.severity != "warning"))

    def line(self) -> str:
        """One line for a tool result: 'Verification FAILED - ...' ('' for a plain PASS)."""
        if self.status == "PASS":
            return ""
        shown = [f.message for f in self.findings][:4]
        return f"Verification {self.status} - " + "; ".join(shown)

    def to_dict(self) -> dict:
        facts = self.facts if isinstance(self.facts, dict) else {}
        return {"status": self.status, "kind": self.kind, "target": self.target,
                "findings": [f.to_dict() for f in self.findings][:12], "facts": facts, "checked": self.checked,
                "not_checked": self.not_checked, "codes": sorted({f.code for f in self.findings})}
