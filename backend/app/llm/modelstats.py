"""Per-model track record: tasks, failures, how fast the first token comes and how long a model turn takes.
Kept in data/model_stats.json; shown in Settings > Models and used by the pool to prefer fast, reliable models."""
from __future__ import annotations

import json
import re
import threading
import time

_LOCK = threading.Lock()
_STATS: dict[str, dict] = {}
_FILE = None
_DIRTY = 0


def _file():
    global _FILE
    if _FILE is None:
        from ..config import DATA_DIR
        _FILE = DATA_DIR / "model_stats.json"
        try:
            data = json.loads(_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                _STATS.update({k: v for k, v in data.items() if isinstance(v, dict)})
            # Before v1.5.0 a subscription agent's speed came from its streamed bursts (Antigravity: 1145 and 4048
            # tokens/s, 2026-12-17); its requests are measured now - an impossible old figure is dropped, not averaged
            for k, v in _STATS.items():
                if k.split(":", 1)[0] in CLI_PREFIXES and (v.get("tps") or 0) > CLI_TPS_MAX:
                    v["tps"] = None
        except (OSError, ValueError):
            pass
    return _FILE


CLI_PREFIXES = ("codex-cli", "claude-code", "antigravity-cli")
CLI_TPS_MAX = 400  # no subscription agent writes faster (measured 25-170 tokens/s)


def _ema(old: float | None, new: float | None, w: float = 0.3) -> float | None:
    if new is None or new <= 0:
        return old
    return round(new if old is None else old * (1 - w) + new * w, 1)


# 2026-12-18 (Codex as the team lead: "a model can be great at code, average at tests, very good at review"): the
# record is kept per kind of work too. Kinds of a main task come from the tools it used (task_kind); a delegated
# answer says its own kind (ask_model / ask_models).
KINDS = ("code", "tests", "review", "research", "analysis", "writing", "translation", "documents", "browser", "media",
         "commands", "team", "chat", "other")
_TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|_test\.[a-z]+$|\.(test|spec)\.[a-z]+$", re.I)
_TEST_CMD = re.compile(r"\b(pytest|unittest|jest|vitest|mocha|phpunit|playwright test|go test|cargo test|dotnet test|"
                       r"(npm|pnpm|yarn|bun) (run )?test)\b", re.I)


def task_kind(steps: list[dict]) -> str:
    """The kind of work a finished task was, from its tool steps (kinds, not words of the request)."""
    kinds = {s.get("kind") for s in steps}
    paths = [str(((s.get("data") or {}).get("args") or {}).get("path") or "").replace("\\", "/")
             for s in steps if s.get("kind") in ("file", "edit")]
    tests_run = any(_TEST_CMD.search(str((s.get("data") or {}).get("command") or "")) for s in steps
                    if s.get("kind") in ("command", "process"))
    if "team" in kinds:
        return "team"
    if paths:
        return "tests" if all(_TEST_PATH.search(p) for p in paths if p) and any(paths) else "code"
    for k, names in (("tests", {"__tests"}), ("documents", {"document"}), ("browser", {"browser", "visual", "screenshot"}),
                     ("research", {"search", "fetch"}), ("media", {"image_gen", "video_gen", "video_edit", "speech",
                                                                  "transcribe", "photo"}),
                     ("commands", {"command", "process"})):
        if k == "tests":
            if tests_run:
                return "tests"
            continue
        if kinds & names:
            return k
    return "chat"


STAGES = ("new", "repair", "verify")


def task_stage(steps: list[dict]) -> str:
    """new: something was made; repair: files were changed after a command of the task had failed first; verify: commands
    ran and nothing was changed. '' for a plain answer (Sorun 35: one success rate mixed all three)."""
    failed = ran = False
    for s in steps:
        if s.get("kind") in ("command", "process"):
            ran, failed = True, failed or s.get("status") == "error"
        elif s.get("kind") in ("file", "edit", "document"):
            return "repair" if failed else "new"
    return "verify" if ran else ""


def record(model: str, status: str, first_ms: float | None = None, turn_ms: float | None = None,
           error: str = "", tps: float | None = None, kind: str = "", stage: str = "", verified: bool = False,
           tokens: int = 0, task_ms: float | None = None) -> None:
    """One finished task (or one failure that moved the task to another model: status 'switched').
    status 'partial': the task stopped at the step limit or went out under a "not finished" warning - neither a
    success nor a provider failure, counted on its own (U5, user decision 2026-12-09). tps: output tokens per second
    over the task's generation time."""
    global _DIRTY
    if not model or model == "?":
        return
    _file()
    with _LOCK:
        s = _STATS.setdefault(model, {"tasks": 0, "ok": 0, "failed": 0, "first_ms": None, "turn_ms": None})
        s["tasks"] += 1
        if status == "ok":
            s["ok"] += 1
        elif status == "partial":
            s["partial"] = (s.get("partial") or 0) + 1
        elif status in ("error", "switched", "stalled"):
            s["failed"] += 1
            s["last_error"] = error[:160]
        s["first_ms"] = _ema(s.get("first_ms"), first_ms)
        s["turn_ms"] = _ema(s.get("turn_ms"), turn_ms)
        if tps and model.split(":", 1)[0] in CLI_PREFIXES and tps > CLI_TPS_MAX:
            tps = None  # a burst, not a speed
        s["tps"] = _ema(s.get("tps"), tps)
        s["last"] = time.time()
        if task_ms:  # the last 40 task times: their median is not moved by one very long task
            s["times"] = [*(s.get("times") or [])[-39:], int(task_ms)]
        if stage in STAGES:
            g = s.setdefault("stages", {}).setdefault(stage, {"n": 0, "ok": 0, "verified": 0})
            g["n"] += 1
            g["ok"] += status == "ok"
            g["verified"] += bool(verified)
        if tokens:
            s["tokens"] = int(s.get("tokens") or 0) + int(tokens)
            s["verified"] = int(s.get("verified") or 0) + bool(verified)
        if kind:  # the same numbers for this kind of work alone
            k = s.setdefault("kinds", {}).setdefault(kind if kind in KINDS else "other",
                                                      {"tasks": 0, "ok": 0, "failed": 0, "turn_ms": None, "tps": None})
            k["tasks"] += 1
            if status == "ok":
                k["ok"] += 1
            elif status == "partial":
                k["partial"] = (k.get("partial") or 0) + 1
            elif status in ("error", "switched", "stalled"):
                k["failed"] += 1
            k["turn_ms"] = _ema(k.get("turn_ms"), turn_ms)
            k["tps"] = _ema(k.get("tps"), tps)
        _DIRTY += 1
        if _DIRTY >= 3 or s["tasks"] <= 3:
            _save()


def _save() -> None:
    global _DIRTY
    try:
        from ..config import atomic_write
        atomic_write(_file(), json.dumps(_STATS, indent=1))
        _DIRTY = 0
    except OSError:
        pass


def flush() -> None:
    with _LOCK:
        if _DIRTY:
            _save()


def first_ms(model: str) -> int | None:
    """The usual wait for this model's first token (None: never measured)."""
    _file()
    v = (_STATS.get(model) or {}).get("first_ms")
    return int(v) if v else None


def fail_rate(model: str) -> float:
    _file()
    s = _STATS.get(model) or {}
    n = s.get("tasks") or 0
    return (s.get("failed") or 0) / n if n >= 3 else 0.0


def rank_key(model: str) -> tuple[int, int]:
    """(reliability bucket, speed bucket) - smaller is better; unknown models sit in the middle, so new ones get tried."""
    _file()
    s = _STATS.get(model) or {}
    if (s.get("tasks") or 0) < 3:
        return 1, 3
    fr = fail_rate(model)
    first = s.get("first_ms") or 4000
    return (0 if fr < 0.15 else 1 if fr < 0.4 else 2), min(8, int(first // 1500))


def all_stats() -> dict:
    _file()
    with _LOCK:
        out = {}
        for m, s in _STATS.items():
            n = s.get("tasks") or 0
            times = sorted(s.get("times") or [])
            out[m] = {**{k: v for k, v in s.items() if k != "times"},
                      "median_ms": times[len(times) // 2] if times else None,
                      "tokens_per_verified": round(s["tokens"] / s["verified"]) if s.get("verified") and s.get("tokens") else None,
                      "fail_pct": round(100 * (s.get("failed") or 0) / n) if n else 0,
                      "partial_pct": round(100 * (s.get("partial") or 0) / n) if n else 0}
        return out


def reset(model: str | None = None) -> None:
    with _LOCK:
        if model:
            _STATS.pop(model, None)
        else:
            _STATS.clear()
        _save()
