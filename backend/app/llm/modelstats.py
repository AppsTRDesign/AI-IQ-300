"""Per-model track record: tasks, failures, how fast the first token comes and how long a model turn takes.
Kept in data/model_stats.json; shown in Settings > Models and used by the pool to prefer fast, reliable models."""
from __future__ import annotations

import builtins
import json
import math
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
                if ours(v.get("last_error") or ""):
                    v.pop("last_error")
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


# The grade of a model for one kind of work (2026-12-23, finding 348): what its last MARKS pieces of such work were worth.
# Only what the app saw counts: a check that passed, a part the lead had to repair, a call that failed.
WORTH = {"verified": 1.0, "ok": 0.9, "partial": 0.5, "fixed": 0.4, "switched": 0.3, "error": 0.0}  # switched: its provider was busy or out of quota, which is not all the model's doing
SOURCES = ("chat", "team", "asked")  # a task of a chat, a part of a team, a question of another model or program
RECENT = 30  # the last pieces of work kept by name, for Settings > Model performance
MARKS = 30  # older work is forgotten: a model a provider has improved is not held to last month's failures
_PRIOR, _PRIOR_N = 0.75, 4  # a model nobody has tried starts here and moves to its own numbers as they come in
_LAST_MARK = 0


def _mark(k: dict, status: str, verified: bool) -> str:
    global _LAST_MARK
    _LAST_MARK = max(_LAST_MARK + 1, int(time.time() * 1000))
    worth = WORTH["verified"] if verified and status == "ok" else WORTH.get(status, 0.0)
    k["marks"] = [*(k.get("marks") or [])[-(MARKS - 1):], [_LAST_MARK, worth]]
    return str(_LAST_MARK)


def _worth(k: dict) -> tuple[float, int]:
    """(sum, count) of a kind's marks; a record from before the marks counts as its totals say, up to MARKS tasks."""
    marks = [float(m[1]) for m in k.get("marks") or [] if isinstance(m, list) and len(m) == 2]
    old = max(0, (k.get("tasks") or 0) - len(marks)) if len(marks) < MARKS else 0
    total = sum(k.get(x) or 0 for x in ("ok", "partial", "failed"))
    if old and total:
        old = min(old, MARKS - len(marks))
        rate = (WORTH["ok"] * (k.get("ok") or 0) + WORTH["partial"] * (k.get("partial") or 0)) / total
        return sum(marks) + rate * old, len(marks) + old
    return sum(marks), len(marks)


def grade(model: str, kind: str = "") -> dict:
    """{"grade": 0-100, "n": pieces of this kind of work behind it}. Few pieces pull less: the grade starts at what the
    model does in all its work (itself starting at 75) and moves to its record in this kind."""
    _file()
    with _LOCK:
        s = _STATS.get(model) or {}
        got, n = _worth(s)
        base = (_PRIOR * _PRIOR_N + got) / (_PRIOR_N + n)
        if not kind:
            return {"grade": round(100 * base), "n": n}
        got, n = _worth((s.get("kinds") or {}).get(kind) or {})
        return {"grade": round(100 * (base * _PRIOR_N + got) / (_PRIOR_N + n)), "n": n}


def choice(models: list[str], kind: str = "") -> dict[str, float]:
    """What each model is worth trying for this kind of work: its grade and a bonus for work it has hardly been given
    (UCB1), so a new model gets its chance and one that failed early gets another."""
    rows = {m: grade(m, kind) for m in models}
    total = sum(r["n"] for r in rows.values())
    return {m: r["grade"] + 6 * math.sqrt(math.log(total + 1) / (r["n"] + 1)) for m, r in rows.items()}


def remark(model: str, kind: str, mark: str, status: str) -> bool:
    """A piece of work turned out better or worse than it looked when it ended: verified | fixed."""
    _file()
    with _LOCK:
        k = ((_STATS.get(model) or {}).get("kinds") or {}).get(kind) or {}
        row = next((m for m in k.get("marks") or [] if str(m[0]) == str(mark)), None)
        if row is None or status not in WORTH:
            return False
        row[1] = WORTH[status]
        for own in ((_STATS[model]).get("marks") or []):
            if str(own[0]) == str(mark):
                own[1] = WORTH[status]
        k[status] = (k.get(status) or 0) + 1
        for r in _STATS[model].get("recent") or []:
            if str(r.get("mark")) == str(mark):
                r["status"] = status
        _save()
    return True


def ours(error: str) -> bool:
    """The app itself failed, not the model: "FileNotFoundError: ..." from its own code counted as the model's error and stood on
    its page with a path of this computer (2026-12-25). A provider's failure has words of its own; a dropped line is none of ours."""
    m = re.match(r"(?:[\w.-]+:\S+: )?([A-Z]\w*(?:Error|Exception))\b", str(error or ""))
    kind = getattr(builtins, m[1], None) if m else None
    return isinstance(kind, type) and issubclass(kind, Exception) and (kind is FileNotFoundError or not issubclass(kind, (ConnectionError, TimeoutError)))


def record(model: str, status: str, first_ms: float | None = None, turn_ms: float | None = None,
           error: str = "", tps: float | None = None, kind: str = "", stage: str = "", verified: bool = False,
           tokens: int = 0, task_ms: float | None = None, source: str = "chat", role: str = "", what: str = "") -> str:
    """One finished task (or one failure that moved the task to another model: status 'switched').
    status 'partial': the task stopped at the step limit or went out under a "not finished" warning - neither a
    success nor a provider failure, counted on its own (U5, user decision 2026-12-09). tps: output tokens per second
    over the task's generation time. source, role, what: where the work came from, as whom and its short name. Returns the mark of this piece of work (see remark)."""
    global _DIRTY
    mark = ""
    if not model or model == "?" or status == "error" and ours(error):
        return mark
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
        mark = _mark(s, status, verified)
        s["first_ms"] = _ema(s.get("first_ms"), first_ms)
        s["turn_ms"] = _ema(s.get("turn_ms"), turn_ms)
        if tps and model.split(":", 1)[0] in CLI_PREFIXES and tps > CLI_TPS_MAX:
            tps = None  # a burst, not a speed
        s["tps"] = _ema(s.get("tps"), tps)
        s["last"] = time.time()
        src = source if source in SOURCES else "chat"
        by = s.setdefault("by", {}).setdefault(src, {"n": 0, "ok": 0})
        by["n"] += 1
        by["ok"] += status == "ok"
        s["recent"] = [*(s.get("recent") or [])[-(RECENT - 1):], {
            "at": int(time.time()), "kind": kind if kind in KINDS else "other", "status": "verified" if verified and status == "ok" else status,
            "secs": round((task_ms or 0) / 1000, 1), "tokens": int(tokens or 0), "source": src, "role": role[:40],
            "what": " ".join(what.split())[:80], "mark": mark}]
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
            k["marks"] = [*(k.get("marks") or [])[-(MARKS - 1):], list(s["marks"][-1])]
            if tokens:
                k["tokens"] = int(k.get("tokens") or 0) + int(tokens)
            k["turn_ms"] = _ema(k.get("turn_ms"), turn_ms)
            k["tps"] = _ema(k.get("tps"), tps)
        _DIRTY += 1
        if _DIRTY >= 3 or s["tasks"] <= 3:
            _save()
    return mark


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
            out[m] = {**{k: v for k, v in s.items() if k not in ("times", "marks", "kinds")},
                      "kinds": {k: {x: y for x, y in v.items() if x != "marks"} for k, v in (s.get("kinds") or {}).items()},
                      "median_ms": times[len(times) // 2] if times else None,
                      "tokens_per_verified": round(s["tokens"] / s["verified"]) if s.get("verified") and s.get("tokens") else None,
                      "fail_pct": round(100 * (s.get("failed") or 0) / n) if n else 0,
                      "partial_pct": round(100 * (s.get("partial") or 0) / n) if n else 0}
    for m, v in out.items():
        v["grade"] = grade(m)["grade"]
        for k, row in v["kinds"].items():
            row["grade"] = grade(m, k)["grade"]
    return out


def best_kinds(model: str, least: int = 2) -> list[tuple[str, int, int]]:
    """[(kind, grade, pieces)] of what this model has done at least `least` times, the best first ("other" says nothing)."""
    _file()
    rows = [(k, g["grade"], g["n"]) for k in ((_STATS.get(model) or {}).get("kinds") or {})
            if k not in ("other", "chat", "team") and (g := grade(model, k))["n"] >= least]
    return sorted(rows, key=lambda r: (-r[1], -r[2]))


_BRIEF: dict[str, tuple[float, str]] = {}
BRIEF_S = 6 * 3600


def brief(model: str, agent: str = "") -> str:
    """"code 90, research 85": what this model is good at here, for the models that hand out work; "" without a record.
    Rounded to fives and kept for six hours: it stands in system prompts, and a prompt that changes after every task would
    lose the provider's and the local program's prompt cache. agent: a subscription agent's prefix without a chosen model -
    the one it used last."""
    _file()
    if agent:
        mine = [(s.get("last") or 0, k) for k, s in _STATS.items() if k.startswith(agent + ":")]
        model = max(mine)[1] if mine else ""
    at, text = _BRIEF.get(model, (0.0, ""))
    if not text or time.time() - at > BRIEF_S:
        text = ", ".join(f"{k} {5 * round(g / 5)}" for k, g, _ in best_kinds(model)[:4])
        _BRIEF[model] = (time.time(), text)
    return text


def performance(model: str = "", kind: str = "") -> str:
    """The record in words, for a model that chooses who does what (the MCP tool model_performance)."""
    stats = {m: v for m, v in all_stats().items() if v.get("tasks")}
    if model:
        words = model.lower().split()
        stats = {m: v for m, v in stats.items() if all(w in m.lower() for w in words)}
        if not stats:
            return f"No record of a model named {model!r}. Call it without a model to see all of them."
    if not stats:
        return "Nothing measured yet: the record grows with every task, team part and question."
    out = ["Grades are 0-100 and come from results: checks that passed, parts that had to be repaired, calls that failed. A "
           "grade behind few pieces of work says little.", "", "# Best for each kind of work"]
    for k in [kind] if kind else [k for k in KINDS if k not in ("other", "chat", "team")]:
        rows = sorted(((v["kinds"][k]["grade"], v["kinds"][k]["tasks"], m) for m, v in stats.items() if k in v["kinds"]), reverse=True)
        if rows:
            out.append(f"- {k}: " + "; ".join(f"{m} {g} ({n} done)" for g, n, m in rows[:5]))
    team = [(m, v) for m, v in stats.items() if (v.get("by") or {}).get("team")]
    if team:
        out += ["", "# As members of a team"]
        for m, v in sorted(team, key=lambda x: -x[1]["by"]["team"]["n"]):
            mine = [r for r in v.get("recent") or [] if r["source"] == "team"]
            checked, fixed = (sum(r["status"] == s for r in mine) for s in ("verified", "fixed"))
            t = v["by"]["team"]
            out.append(f"- {m}: {t['n']} parts, {t['ok']} finished" + (f", {checked} passed a check" if checked else "")
                       + (f", {fixed} had to be repaired by the lead" if fixed else "")
                       + (f"; last parts: {', '.join(r['kind'] + ' ' + r['status'] for r in mine[-4:])}" if mine else ""))
    out += ["", "# Each model"]
    for m, v in sorted(stats.items(), key=lambda x: -(x[1].get("last") or 0))[:1 if model and len(stats) == 1 else 25]:
        by = ", ".join(f"{n} {x['n']}" for n, x in (v.get("by") or {}).items())
        kinds = ", ".join(f"{k} {x['grade']} ({x['tasks']})" for k, x in sorted(v["kinds"].items(), key=lambda x: -x[1]["grade"]) if k != "other")
        out.append(f"- {m}: grade {v['grade']}, {v['tasks']} pieces of work" + (f" ({by})" if by else "") + (f"; {kinds}" if kinds else "")
                   + (f"; first word after {v['first_ms'] / 1000:.1f} s" if v.get("first_ms") else "") + (f", {v['tps']:.0f} tokens/s" if v.get("tps") else ""))
    return "\n".join(out)


def reset(model: str | None = None) -> None:
    with _LOCK:
        if model:
            _STATS.pop(model, None)
        else:
            _STATS.clear()
        _BRIEF.clear()
        _save()
