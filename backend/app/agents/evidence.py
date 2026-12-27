"""Evidence of a task's checks (tests, type checks, linters), kept by the engine - never taken from the model's words.

Every check command is recorded with its scope (runner + targets), exit status and how many file changes the task had
made at that moment. A failed check is cleared only by a later passing run whose scope covers it (the same targets or
the whole suite of the same runner): `pytest tests/test_auth.py` FAILED then `pytest tests/test_utils.py` PASSED leaves
auth failing. A passing check followed by file changes is STALE (what it verified is no longer what is on disk).

States: PENDING (never run), PASSED, FAILED, STALE, BLOCKED (the check itself could not run: runner missing),
NOT_APPLICABLE (the task has no checks to run). Before, a single "last failed command" string was cleared by any
successful command or by reading a file, and the agent reported "done" with tests failing (benchmark 2026-12-05).
"""
from __future__ import annotations

import re
import shlex
import time
from dataclasses import dataclass, field
from pathlib import Path

PASSED, FAILED, STALE, BLOCKED, PENDING, NOT_APPLICABLE = "PASSED", "FAILED", "STALE", "BLOCKED", "PENDING", "NOT_APPLICABLE"

# Runners whose exit code is a verdict on the code (an install, a seed script or a curl is not).
_RUNNERS = [
    ("pytest", r"\bpy\.?test\b|\bpython3?\s+-m\s+pytest\b"),
    ("unittest", r"\bpython3?\s+-m\s+unittest\b"),
    ("jest", r"\bjest\b"), ("vitest", r"\bvitest\b"), ("mocha", r"\bmocha\b"),
    ("node-test", r"\bnode\s+--test\b"),
    ("npm-test", r"\b(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test\b"),
    ("phpunit", r"\bphpunit\b"), ("go-test", r"\bgo\s+test\b"), ("cargo-test", r"\bcargo\s+test\b"),
    ("dotnet-test", r"\bdotnet\s+test\b"), ("flutter-test", r"\bflutter\s+test\b"),
    ("gradle-device", r"\bgradlew?(?:\.bat)?\s+[\w:-]*connected\w*AndroidTest\b"),
    ("gradle-test", r"\bgradlew?(?:\.bat)?\s+(?:[\w-]*:)*test(?:\w*UnitTest)?\b"),
    ("gradle-build", r"\bgradlew?(?:\.bat)?\s+(?:[\w-]*:)*(?:assemble\w*|build|bundle\w*)\b"),
    ("project-build", r"\b(?:(?:npm|yarn|pnpm|bun)\s+(?:run\s+)?|dotnet\s+|cargo\s+|go\s+)build\b"),
    ("xcode-test", r"\bxcodebuild\s+test\b"),
    ("playwright", r"\bplaywright\s+test\b"), ("cypress", r"\bcypress\s+run\b"),
    ("tsc", r"\btsc\b"), ("eslint", r"\beslint\b"), ("ruff", r"\bruff\s+check\b|\bruff\b(?!\s+format)"),
    ("flake8", r"\bflake8\b"), ("mypy", r"\bmypy\b"), ("php-lint", r"\bphp\s+-l\b"),
    # plan 22 (2026-12-09): a test FILE name (test_x.py, x_test.py, tests.py, tests/x.py), not any name holding
    # "test" - `python latest.py`, contest.py, attestation.py were taken for test runs and "failed" as no test ran
    ("py-test-file", r"\bpython3?\s+(?:\S*[\\/])?(?:test_\w*|\w*_test|tests?)\.py\b|"
                     r"\bpython3?\s+\S*\btests?[\\/]\S+\.py\b"),
]
_RUNNER_RX = [(n, re.compile(rx, re.I)) for n, rx in _RUNNERS]
# Runners that run the same tests (plan 35, 2026-12-09): `python test_app.py` failing and then `python -m pytest
# test_app.py` passing, or `npm test` failing and `npx jest` passing, left the first failure open for good and the
# finished task "not finished".
_FAMILY = {"py-test-file": "py", "pytest": "py", "unittest": "py",
           "npm-test": "js", "jest": "js", "vitest": "js", "mocha": "js", "node-test": "js"}


def same_family(a: str, b: str) -> bool:
    return a == b or (a in _FAMILY and _FAMILY.get(a) == _FAMILY.get(b))


def _syntax_scope(command: str, cwd: str | None):
    """Recognize direct, single-file syntax checks with a known working directory."""
    if not cwd or re.search(r"[\n\r;&|<>$`]", command):
        return None
    try:
        tokens = [arg.strip("\"'") for arg in shlex.split(command, posix=False)]
        if len(tokens) < 3:
            return None
        exe = Path(tokens[0]).stem.casefold()
        flags, target = tokens[1:-1], tokens[-1]
        runner = None
        if exe == "php" and flags == ["-l"]:
            runner = "php-lint"
        elif exe == "node" and flags == ["--check"]:
            runner = "node-syntax"
        elif exe in {"python", "python3", "py"} and flags == ["-m", "py_compile"]:
            runner = "python-syntax"
        if not runner or target.startswith("-") or not Path(target).suffix:
            return None
        return runner, (Path(cwd) / target).absolute()
    except (OSError, ValueError):
        return None


def _linted(output: str, cwd: str) -> tuple[frozenset, frozenset] | None:
    """(files that parse, files that do not) as `php -l` says it, None when it is not such an output."""
    good, bad = ([m.strip() for m in re.findall(rx, output or "", re.M)] for rx in (
        r"^No syntax errors detected in (.+?)\s*$", r"^Errors parsing (.+?)\s*$"))
    full = lambda names: frozenset((Path(cwd) / n).absolute().as_posix() for n in names)  # noqa: E731
    return (full(good), full(bad)) if good or bad else None


def _file_version(path: Path) -> tuple | None:
    try:
        stat = path.stat()
        return stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino
    except OSError:
        return None
# The runner itself is missing / could not start: the check says nothing about the code.
_BLOCKED = re.compile(r"is not recognized as (?:the name of )?a?n? ?(?:internal or external command|cmdlet)|"
                      r"command not found|No module named (?:pytest|unittest|mypy|ruff|flake8)\b|"
                      r"Cannot find module '(?:jest|vitest|mocha|typescript)'|ENOENT.*(?:jest|vitest|tsc)", re.I)
_SEP = re.compile(r"\s*(?:&&|\|\||;|\|)\s*")
# A runner's own summary saying something failed. A check piped into tail / Select-Object / findstr exits with the
# LAST program's code (0), so `pytest | tail -5` showing "3 failed" counted as a pass. pipefail is not used instead:
# `pytest | head` then fails with SIGPIPE although every test passed.
_FAILED_SUMMARY = re.compile(
    r"^=+ .*\b[1-9]\d* (?:failed|errors?)\b.* in [\d.]+m?s\b|^[1-9]\d* failed(?:,| in )|"  # pytest
    r"^FAILED \((?:failures|errors)=\d+|"  # unittest
    r"^Tests?:\s+[1-9]\d* failed|^\s*Test Files\s+[1-9]\d* failed|"  # jest / vitest
    r"^\s*[1-9]\d* failing\b|"  # mocha
    r"^--- FAIL:|^FAIL\s+\S+\s+[\d.]+s$|^test result: FAILED|"  # go / cargo
    r"^(?:FAILURES|ERRORS)!$|"  # phpunit
    r"\berror TS\d{3,5}:|^Found [1-9]\d* errors?\b|"  # tsc / ruff
    r"✖ [1-9]\d* problems? \([1-9]\d* errors?|"  # eslint
    r"^Errors parsing |^PHP Parse error:|^Parse error: ", re.M)
_COUNT = re.compile(r"\b(\d+) (?:failed|failing|errors?)\b|failures=(\d+)|errors=(\d+)")


def summary_failed(output: str) -> bool:
    """The runner's own summary in the output reports failures (whatever the exit code said)."""
    return bool(_FAILED_SUMMARY.search(output or ""))


def failure_count(output: str) -> int | None:
    """Failed tests / errors the runner's summary reports (None when it gives no count)."""
    nums = [int(next(g for g in m.groups() if g)) for m in _COUNT.finditer((output or "")[-3000:])]
    return sum(nums[-2:]) if nums else None


# A test run is judged by what its OUTPUT shows, not by how the command was written: a pass needs the runner's own
# report that at least one test ran (and none failed). Exit code 0 alone proved nothing - `python test_stats.py` on
# a file of pytest functions runs no test, prints nothing and exits 0; evren then wrote "the tests pass" while one
# failed. Any way of starting the tests counts the same (pytest, python -m pytest, pytest.main() in a script,
# npm test, go test ...), because the report is in the output whichever way it was started.
_RAN_SUMMARY = re.compile(
    r"\b[1-9]\d* passed\b|"  # pytest, playwright, vitest, cargo ("test result: ok. 3 passed")
    r"^Ran [1-9]\d* tests?\b|"  # unittest
    r"^Tests?:\s+.*\b[1-9]\d* (?:passed|total)\b|"  # jest
    r"\b[1-9]\d* passing\b|"  # mocha
    r"^# pass [1-9]\d*|^ℹ pass [1-9]\d*|"  # node --test
    r"^ok\s+\S+\s+[\d.]+s\b|"  # go test
    r"^OK \([1-9]\d* tests?|^Tests: [1-9]\d*, Assertions|"  # phpunit
    r"\bPassed!\s+-\s+Failed:\s+0, Passed:\s+[1-9]|"  # dotnet test
    r"\bAll tests passed!|\bAll specs passed!|\*\* TEST SUCCEEDED \*\*", re.M)
_NONE_RAN = re.compile(r"\bcollected 0 items\b|\bno tests ran\b|^Ran 0 tests?\b|\bNo tests found\b|^\s*0 passing\b|"
                       r"\bno test files\b|\bNo test suite found\b", re.I | re.M)
# Checkers whose exit code IS the verdict: they print nothing when the code is clean.
SILENT_CHECKERS = {"tsc", "eslint", "ruff", "flake8", "mypy", "php-lint", "gradle-build", "project-build"}


def runner_from_output(output: str) -> str | None:
    """A test run recognised by its report alone (the command did not name a known runner)."""
    out = output or ""
    return "tests" if _RAN_SUMMARY.search(out) or summary_failed(out) and re.search(
        r"\b(?:failed|failing|FAIL|FAILURES)\b", out) and not re.search(r"\berror TS\d|PHP Parse error", out) else None


def no_test_shown(runner: str, output: str) -> str:
    """Why a test run that exited 0 is not a pass ("" when its output shows tests that ran)."""
    if runner in SILENT_CHECKERS:
        return ""
    if runner in ("gradle-test", "gradle-device"):
        return "" if re.search(r"\[(?:unit|device) PASSED\].*'verified': [1-9]", output) else "missing verified JUnit results"
    if _RAN_SUMMARY.search(output or ""):
        return ""
    if _NONE_RAN.search(output or ""):
        return "the test runner reports that no test ran"
    return ("the command exited 0 but its output shows no test result (how many tests ran and passed), so nothing "
            "was verified. Run the tests with their runner so it reports them (e.g. python -m pytest <file>, "
            "npm test)")


_INTERPRETER_SHELLS = {"python": "python", "python3": "python", "py": "python", "node": "node", "deno": "deno",
                       "php": "php", "ruby": "ruby", "perl": "perl"}


def command_as_run(shell, command: str) -> str:
    """The command line as it ran, for judging it. run(shell="python", command="test_calc.py") runs
    `python test_calc.py`, but only "test_calc.py" reached record(): no runner was recognized, the empty output was
    not questioned, and "the tests pass" stood on a test file that ran no test (FINDINGS2 E1, 2026-12-11). A single
    line given to an interpreter shell is that interpreter's command line; a line that already names a runner or
    program, and multi-line source code, stay as they are."""
    interp = _INTERPRETER_SHELLS.get(str(shell or "").strip().lower())
    line = (command or "").strip()
    if not interp and (m := re.fullmatch(r"[\w./\\:-]+\.(py|js|mjs|cjs|php|rb|pl)(?:\s.*)?", line, re.I)):
        # a lone script in a system shell is run with its interpreter too (shell_tools SCRIPT_ONLY)
        interp = {"py": "python", "php": "php", "rb": "ruby", "pl": "perl"}.get(m.group(1).lower(), "node")
    if not interp or not line or "\n" in line or runner_of(line):
        return command
    if re.match(r"(?i)(?:python3?|py|node|deno|php|ruby|perl|pip3?|npm|npx|composer)(?:\.exe)?(?:\s|$)", line):
        return command
    return f"{interp} {line}"


# A runner's NAME in a command is not a run of it: `python -m pip show pytest pytest-asyncio` (exit 0) was taken for a
# pytest run that showed no test, recorded as a failing check, and the model got "this is NOT a passing test run"
# plus a debug round (#4) over a command that worked (user, 2026-12-11, x1-evren l6). Package managers, version and
# help queries name runners without running a test.
_NOT_A_RUN = re.compile(
    r"^\s*(?:(?:python3?|py)(?:\.exe)?\s+-m\s+pip|pip3?|uv\s+(?:pip|add|remove|tool)|pipx|conda|mamba|poetry\s+"
    r"(?:add|remove|show)|npm\s+(?:i|install|ci|ls|list|view|info|show|uninstall|remove|outdated)|npx\s+-y\s+add|"
    r"(?:pnpm|yarn|bun)\s+(?:add|install|remove|list|info|why)|composer\s+(?:require|install|show)|"
    r"go\s+(?:get|install|mod)|cargo\s+(?:add|install)|where(?:\.exe)?|which|Get-Command|gcm)\b|"
    r"(?:^|\s)(?:--version|-V|--help|-h)\s*$", re.I)


def _plain(command: str) -> str:
    """The program's name without the ending Windows gives it: `D:\\flutter\\bin\\flutter.bat test` was not seen as a test
    run, so its failure stayed open after the same tests had passed and a finished app read "Not finished" (2026-12-25)."""
    return re.sub(r"\.(?:exe|bat|cmd)\b[\"']?(?=\s|$)", "", command or "", flags=re.I)


def runner_of(command: str) -> str | None:
    command = _plain(command)
    parts = [p for line in (command or "").splitlines() for p in _SEP.split(line)
             if p.strip() and not _NOT_A_RUN.search(p)]
    for name, rx in _RUNNER_RX:
        if any(rx.search(p) for p in parts):
            return name
    return None


def is_check(command: str) -> bool:
    return runner_of(command) is not None


def _targets(command: str, runner: str) -> frozenset:
    """The paths / test ids a check was limited to (empty = the runner's whole suite)."""
    part = next((p for p in _SEP.split(_plain(command)) if dict(_RUNNER_RX)[runner].search(p)), command or "")
    out = set()
    for tok in part.split()[1:]:
        tok = tok.strip("\"'")
        if not tok or tok.startswith("-") or "=" in tok:
            continue
        if "/" in tok or "\\" in tok or "::" in tok or re.search(r"\.\w{1,5}$", tok):
            if runner == "py-test-file" or not re.fullmatch(r"(?:python3?|py)(?:\.exe)?", tok):
                out.add(tok.replace("\\", "/").lstrip("./").lower())
    if runner == "py-test-file":  # python tests/test_x.py: the file itself is the scope
        return frozenset(t for t in out if t.endswith(".py"))
    return frozenset(out)


def _covers(wide: frozenset, narrow: frozenset) -> bool:
    """A run over `wide` also checked everything in `narrow` (no targets = the whole suite)."""
    if not wide:
        return True
    if not narrow:
        return False
    return all(any(n == w or n.startswith(w.rstrip("/") + "/") or n.startswith(w + "::") for w in wide) for n in narrow)


@dataclass
class Check:
    command: str
    runner: str
    targets: frozenset
    state: str  # PASSED / FAILED / BLOCKED (as run)
    exit_ok: bool
    output: str
    changes: int  # file changes of the task when it ran
    t: float = field(default_factory=time.time)
    note: str = ""  # why a run that exited 0 is not a pass (no test ran)
    checked_file: Path | None = None
    version: tuple | None = None
    proofs: list = field(default_factory=list)
    cwd: str = ""


# File kinds no test, type checker or linter run reads: changing them after a passing check does not make it STALE
# (a README or a report written after the tests passed made the test to-do look out of date). Decided by the file
# kind, never by words.
_INERT_SUFFIXES = frozenset({".md", ".markdown", ".txt", ".rst", ".pdf", ".docx", ".doc", ".odt", ".pptx", ".xlsx",
                             ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".mp3", ".wav", ".mp4", ".log",
                             ".mmd"})


def affects_checks(path: str) -> bool:
    """A changed file that a check run may depend on (code, config, data, fixtures, anything not a document/media)."""
    return Path(str(path)).suffix.lower() not in _INERT_SUFFIXES


@dataclass
class Evidence:
    checks: list = field(default_factory=list)
    # The task's changed paths in order (ctx.files_changed, shared): a check is STALE only when a file it may depend
    # on changed after it ran. None = unknown, every change counts.
    changed: list | None = None

    def record(self, command: str, ok: bool, output: str, changes: int, cwd: str | None = None,
               proofs=None) -> Check | None:
        # unittest reports on stderr: "[stderr] Ran 37 tests" was not read as a report, and 37 passing tests came back as
        # "NOT a passing test run" - the model ran them three more times and wrote its own runner (EVREN, 2026-12-22)
        output = re.sub(r"^\[stderr\] ", "", output or "", flags=re.M)
        # the app's own line above the output says "state=failed": with a typo in a `php -r` line that was read as a failed
        # test, and a finished site's answer began with "Not finished" (2026-12-24)
        output = re.sub(r"\Aexit_code=\S* state=\w+[ \t]*", "", output)
        scoped = _syntax_scope(command, cwd)
        if not scoped and not proofs and cwd and (said := _linted(output, cwd)):
            # `php -l a.php && php -l b.php`: each file has its own verdict in the output. Read as one check of the first
            # file, a page that was repaired and passed stayed "failing" and the finished answer began with "Not
            # finished" (120B, 2026-12-24).
            c = None
            for good, files in ((True, said[0]), (False, said[1])):
                if files:
                    c = Check(command.strip()[:300], "php-lint", files, PASSED if good else FAILED, good,
                              (output or "")[-1500:], changes)
                    self.checks.append(c)
            return c
        proofs = [p for p in proofs or [] if not p.get("unchanged_only")]  # see task_proof.finish
        if proofs:
            selected = [p for p in proofs if p["stage"] in ("unit", "device")]
            runner = "verified-test" if selected else "verified-build"
            targets = frozenset(p["module"] + "|" + p["stage"] for p in (selected or proofs))
            # A new passing suite closes its runner failure. A removed behavior remains
            # independently open until another verified suite supplies it.
            ok = (ok or any(p.get("missing") for p in proofs)) and all(p["state"] == PASSED for p in proofs)
        elif scoped:
            runner, file = scoped
            targets = frozenset({file.as_posix()})
        elif runner := runner_of(command):
            targets = _targets(command, runner)
            if runner in ("gradle-build", "gradle-test", "gradle-device", "project-build"):
                targets = frozenset({str(cwd or "") + "|" + " ".join(command.split())})
        elif runner := runner_from_output(output):
            targets = frozenset({"cmd:" + " ".join((command or "").split())[:160].lower()})  # covers only itself
        else:
            return None
        if ok and summary_failed(output):
            ok = False
        state = PASSED if ok else BLOCKED if _BLOCKED.search(output or "") else FAILED
        note = ""
        if ok and not proofs and not scoped and (why := no_test_shown(runner, output)):
            state, note = BLOCKED, why
        c = Check(command.strip()[:300], runner, targets, state, ok, (output or "")[-1500:], changes, note=note, cwd=str(cwd or ""))
        if scoped and not proofs:
            c.checked_file, c.version = file, _file_version(file)
        self.checks.append(c)
        c.proofs = proofs or []
        return c

    def open_failures(self) -> list[Check]:
        """Failed checks no later covering run passed (newest per scope)."""
        out: list[Check] = []
        for i, c in enumerate(self.checks):
            if c.state != FAILED:
                continue
            if c.runner == "php-lint" and c.targets and all(Path(t).is_absolute() and not Path(t).exists() for t in c.targets):
                continue  # a trial copy that was deleted again
            later = self.checks[i + 1:]
            if any(same_family(x.runner, c.runner) and x.state == PASSED and _covers(x.targets, c.targets) for x in later):
                continue
            if any(same_family(x.runner, c.runner) and x.targets == c.targets and x.state == FAILED for x in later):
                continue  # a newer run of the same scope stands for it
            out.append(c)
        return out

    def state_of(self, c: Check, changes: int) -> str:
        if c.state == PASSED:
            if c.proofs:
                return STALE if any(p["state"] == STALE for p in c.proofs) else PASSED
            if c.checked_file is not None and c.version is not None:
                return PASSED if _file_version(c.checked_file) == c.version else STALE
            if changes > c.changes:
                since = self.changed[c.changes:changes] if self.changed is not None and len(self.changed) >= changes \
                    else None
                if since is None or any(affects_checks(p) for p in since):
                    return STALE
        return c.state

    def summary(self, changes: int) -> dict:
        """Newest result per scope with its current state."""
        last: dict[tuple, Check] = {}
        for c in self.checks:
            last[(c.runner, c.targets)] = c
        rows = [{"command": c.command, "state": self.state_of(c, changes)} for c in last.values()]
        return {"overall": self.overall(changes), "checks": rows}

    def overall(self, changes: int) -> str:
        if not self.checks:
            return PENDING
        if self.open_failures():
            return FAILED
        last: dict[tuple, Check] = {}
        for c in self.checks:
            last[(c.runner, c.targets)] = c
        states = {self.state_of(c, changes) for c in last.values()}
        if FAILED in states:
            return FAILED
        if STALE in states:
            return STALE
        if states == {BLOCKED}:
            return BLOCKED
        return PASSED

    def to_repeat(self, changes: int) -> tuple[str, str] | None:
        """(command, folder) of the newest failed check whose code was changed since: nobody has looked whether the repair
        worked. Only up to the check itself, not the build or copy chained behind it."""
        for c in reversed(self.open_failures()):
            line = c.command
            if changes <= c.changes or not c.cwd or "\n" in line or len(line) >= 300 or c.runner not in dict(_RUNNER_RX):
                continue
            if self.changed is not None and not any(affects_checks(p) for p in self.changed[c.changes:changes]):
                continue
            rx, at = dict(_RUNNER_RX)[c.runner], 0
            for m in [*re.finditer(r"\s*(?:&&|\|\||;)\s*", line), None]:
                end = m.start() if m else len(line)
                if rx.search(_plain(line[at:end])):
                    return line[:end], c.cwd
                at = m.end() if m else end
        return None

    def failure_text(self) -> str:
        """The open failures as the engine's 'unresolved' text (empty when none)."""
        fails = self.open_failures()
        if not fails:
            return ""
        c = fails[-1]
        more = f" (+{len(fails) - 1} more failing check(s))" if len(fails) > 1 else ""
        return f"[check FAILED: {c.command}]{more}\n{c.output[-600:]}"
