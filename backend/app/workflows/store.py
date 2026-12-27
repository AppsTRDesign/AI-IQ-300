"""Workflows on disk: data/workflows.json (the graphs) and data/workflow_runs/<wid>/<rid>.json (the history).

Each workflow keeps its own files folder (chat/workflows/<wid>/): the tools of its nodes write there, like a chat's
folder, and the run history links to what they made."""
from __future__ import annotations

import json
import math
import secrets
import threading
import time
import uuid
from pathlib import Path

from ..config import DATA_DIR, atomic_write, read_to_save, rmtree_long
from ..sessions import CHAT_DIR

FILE = DATA_DIR / "workflows.json"
RUNS_DIR = DATA_DIR / "workflow_runs"
FILES_DIR = CHAT_DIR / "workflows"
KEEP_RUNS = 40  # runs kept per workflow (older ones are deleted)
_lock = threading.RLock()
GONE: set[str] = set()  # deleted workflows: a run that is still stopping writes no history again

PERMISSION_MODES = ("ask", "auto", "full")


def _read() -> dict:
    try:
        data = json.loads(FILE.read_text(encoding="utf-8-sig"))
        return {k: _today(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _read_to_save() -> dict:
    return {k: _today(v) for k, v in read_to_save(FILE).items()}


def _today(wf: dict) -> dict:
    """The plain upload call of older templates is the Google Drive step now: the same work, with a form of its own."""
    for n in wf.get("nodes") or []:
        p = n.get("params") or {}
        a = p.get("args") if n.get("type") == "tool" and p.get("tool") == "google" else None
        if isinstance(a, dict) and a.get("file") and not a.get("body") and not a.get("save") and a.get("method") == "POST" \
                and str(a.get("url") or "").split("?")[0] == "https://www.googleapis.com/upload/drive/v3/files":
            n["type"], n["params"] = "gdrive", {"file": str(a["file"])}
    return wf


def _write(data: dict) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(FILE, json.dumps(data, ensure_ascii=False, indent=1))


def new_id(prefix: str = "") -> str:
    return prefix + uuid.uuid4().hex[:10]


def blank(name: str = "") -> dict:
    """A new workflow: a manual trigger alone, ready for its first node."""
    return {"name": name or "Workflow", "description": "", "enabled": False, "permission_mode": "auto",
            "nodes": [{"id": "trigger", "type": "trigger", "label": "", "params": {"kind": "manual"}, "pos": {"x": 80, "y": 60}}],
            "edges": []}


def _num(value, default: float) -> float:
    """A number a client, a model or an imported file sent, else the default ("abc" ended in a bare error 500)."""
    try:
        v = float(value or default)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def normalize(wf: dict) -> dict:
    """The fields the engine and the editor rely on, whatever a client or a model sent."""
    out = {
        "id": str(wf.get("id") or new_id()),
        "name": str(wf.get("name") or "Workflow")[:120],
        "description": str(wf.get("description") or "")[:2000],
        "enabled": bool(wf.get("enabled")),
        "permission_mode": wf.get("permission_mode") if wf.get("permission_mode") in PERMISSION_MODES else "auto",
        "catch_up": bool(wf.get("catch_up", False)),
        "nodes": [],
        "edges": [],
        "created": _num(wf.get("created"), time.time()),
        "updated": time.time(),
    }
    seen: set[str] = set()
    for i, n in enumerate(wf.get("nodes") or []):
        if not isinstance(n, dict):
            continue
        nid = str(n.get("id") or f"n{i + 1}")[:40]
        if nid in seen:
            nid = f"{nid}_{i}"
        seen.add(nid)
        pos = n.get("pos") if isinstance(n.get("pos"), dict) else {}
        out["nodes"].append({
            "id": nid, "type": str(n.get("type") or "tool"), "label": str(n.get("label") or "")[:120],
            "params": n.get("params") if isinstance(n.get("params"), dict) else {},
            "pos": {"x": _num(pos.get("x"), 0.0), "y": _num(pos.get("y"), 0.0)},
            "retry": max(0, min(5, int(_num(n.get("retry"), 0)))),
            "timeout": max(5, min(7200, int(_num(n.get("timeout"), 7200 if n.get("type") == "team" else 600)))),
            "disabled": bool(n.get("disabled")),
            "on_error": "continue" if n.get("on_error") == "continue" else "stop",
        })
    pairs: set[tuple] = set()
    for e in wf.get("edges") or []:
        if not isinstance(e, dict):
            continue
        a, b = str(e.get("from") or ""), str(e.get("to") or "")
        cond = e.get("cond") if e.get("cond") in ("true", "false") else ""
        if a in seen and b in seen and a != b and (a, b, cond) not in pairs:
            pairs.add((a, b, cond))
            out["edges"].append({"from": a, "to": b, "cond": cond})
    return out


def all_workflows() -> list[dict]:
    with _lock:
        return sorted(_read().values(), key=lambda w: -w.get("created", 0))  # a list that keeps its order while one is edited


def get(wid: str) -> dict | None:
    with _lock:
        return _read().get(wid)


def save(wf: dict, keep_state: bool = True) -> dict:
    with _lock:
        data = _read_to_save()
        old = data.get(wf.get("id") or "") or {}
        # the editor saves the steps; the switch has a call of its own and stays as it is when it is not sent
        wf = normalize({"enabled": old.get("enabled"), **wf, "created": old.get("created") or wf.get("created")})
        if keep_state:  # scheduler bookkeeping and the last run survive an edit from the editor
            for k in ("next_at", "last_run"):
                if k in old:
                    wf[k] = old[k]
        # the secret part of this workflow's web hook address (message triggers): never taken from a client
        wf["hook_key"] = old.get("hook_key") or secrets.token_urlsafe(18)
        data[wf["id"]] = wf
        _write(data)
        return wf


def patch_state(wid: str, **fields) -> None:
    """Scheduler / engine bookkeeping (next_at, last_run) without touching updated."""
    with _lock:
        data = _read_to_save()
        if wid in data:
            data[wid].update(fields)
            _write(data)


def delete(wid: str) -> bool:
    with _lock:
        data = _read_to_save()
        if data.pop(wid, None) is None:
            return False
        _write(data)
        GONE.add(wid)
        clear(wid)
    return True


def clear(wid: str) -> None:
    """The history and the working files of a deleted workflow. What its runs made (videos, documents) stays: the
    question before the delete names only the history."""
    rmtree_long(RUNS_DIR / wid)
    rmtree_long(FILES_DIR / wid / ".session")
    try:
        (FILES_DIR / wid).rmdir()  # only when nothing is in it
    except OSError:
        pass


def files_dir(wid: str) -> Path:
    d = FILES_DIR / wid
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------- run history ----------
def save_run(run: dict) -> None:
    d = RUNS_DIR / run["workflow_id"]
    with _lock:
        if run["workflow_id"] in GONE or run["id"] in GONE:
            return
        d.mkdir(parents=True, exist_ok=True)
        atomic_write(d / f"{run['id']}.json", json.dumps(run, ensure_ascii=False, indent=1))
    if run.get("status") == "running":
        return
    old = sorted(d.glob("*.json"), key=lambda p: p.stat().st_mtime)
    for p in old[:-KEEP_RUNS]:
        p.unlink(missing_ok=True)


def runs(wid: str, limit: int = 40) -> list[dict]:
    """Newest first, without each node's full output (the list stays light)."""
    out = []
    for p in sorted((RUNS_DIR / wid).glob("*.json"), key=lambda p: -p.stat().st_mtime)[:limit]:
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        trig = {k: str(v)[:200] for k, v in (r.get("trigger") or {}).items() if k in ("kind", "channel", "name", "text")}
        out.append({k: r.get(k) for k in ("id", "workflow_id", "status", "started", "ended", "error", "warned", "from_run")}
                   | {"trigger": trig, "files": [f for v in (r.get("nodes") or {}).values() for f in v.get("files") or []][:20],
                      "nodes": {k: {"status": v.get("status")} for k, v in (r.get("nodes") or {}).items()}})
    return sorted(out, key=lambda r: -(r.get("started") or 0))


def delete_run(wid: str, rid: str) -> None:
    """One run off the history; the files it made stay."""
    rid = Path(rid).name
    with _lock:
        GONE.add(rid)
        (RUNS_DIR / wid / f"{rid}.json").unlink(missing_ok=True)
    if ((get(wid) or {}).get("last_run") or {}).get("id") == rid:
        last = next(iter(runs(wid, 1)), None)
        patch_state(wid, last_run={k: last[k] for k in ("id", "status", "ended")} if last else None)


def close_cut_runs(text: str, alive: set[str] = frozenset()) -> int:
    """Runs the app's end cut off: still "running" in the history though nothing runs any more."""
    n = 0
    for p in RUNS_DIR.glob("*/*.json"):
        try:
            if '"status": "running"' not in p.read_text(encoding="utf-8")[:400]:
                continue
            r = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if r.get("status") != "running" or r["id"] in alive:  # one started while the app was still opening
            continue
        last = max([r.get("started") or 0, *(v.get("ended") or v.get("started") or 0 for v in r["nodes"].values())])
        r.update(status="stopped", ended=last, error=text)
        for v in r["nodes"].values():
            if v.get("status") in ("running", "waiting"):
                v["status"] = "stopped"
        atomic_write(p, json.dumps(r, ensure_ascii=False, indent=1))
        patch_state(r["workflow_id"], last_run={"id": r["id"], "status": "stopped", "ended": last})
        n += 1
    return n


def get_run(wid: str, rid: str) -> dict | None:
    p = RUNS_DIR / wid / f"{Path(rid).name}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
