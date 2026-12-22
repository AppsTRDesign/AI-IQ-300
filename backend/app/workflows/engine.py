"""Running a workflow.

Nodes run one after another in dependency order. A node runs when at least one edge into it is live: the node
before it finished, and for an edge out of a condition node, the branch ("true" / "false") matches. A node whose
inputs all failed or were not taken is skipped, so a failed step stops only its own branch. Tool nodes make the
same call an agent makes, through the same permission checks: in "ask" mode the approval card appears on the
workflow's run panel (and as a notification). Each node has a timeout and a number of retries.

Live state goes out on the event bus, topic "workflow": run (the run's status), node (one node's status and output),
notify (a notify node's message)."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import re
import time
from pathlib import Path

from .. import approvals
from ..config import load_settings
from ..config import ui_lang
from ..events import bus
from . import nodes as N
from . import store

log = logging.getLogger("aiiq.workflows")
OUT_LIMIT = 60_000  # characters of one node's output kept in the run record
LIVE_LIMIT = 4000  # characters sent with the live event
_RUNNING: dict[str, dict] = {}  # rid -> {"task", "cancel", "workflow_id", "run"}


class Stopped(Exception):
    pass


def running_for(wid: str) -> str | None:
    return next((rid for rid, r in _RUNNING.items() if r["workflow_id"] == wid), None)


def running() -> list[dict]:
    return [{"id": rid, "workflow_id": r["workflow_id"], "nodes": {k: v.get("status") for k, v in r["run"]["nodes"].items()}}
            for rid, r in _RUNNING.items()]


def _trigger_info(kind: str) -> dict:
    now = dt.datetime.now()
    return {"kind": kind, "datetime": now.strftime("%Y-%m-%d %H:%M"), "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M"), "weekday": now.strftime("%A"), "ts": time.time()}


def start(wf: dict, trigger: dict | None = None) -> str:
    """Start a run in the background and return its id. Raises ValueError when the graph cannot run."""
    errs = N.check(wf, lang=N.ui_lang())
    if errs:
        raise ValueError(" ".join(errs[:4]))
    tp = (N.trigger_of(wf) or {}).get("params") or {}
    if tp.get("kind") == "message" and (trigger or {}).get("kind") != "message":
        # started by hand: a test message (the trigger's own sample), replies are shown instead of sent
        trigger = {"kind": "message", "channel": "test", "from": "test", "name": "Test", "chat": "test",
                   "text": str(tp.get("sample") or "").strip() or "Merhaba / Hello"}
    rid = store.new_id("r")
    cancel = asyncio.Event()
    run = {"id": rid, "workflow_id": wf["id"], "name": wf["name"], "status": "running", "started": time.time(),
           "ended": None, "trigger": {**_trigger_info((trigger or {}).get("kind") or "manual"), **(trigger or {})},
           "nodes": {n["id"]: {"status": "waiting"} for n in wf["nodes"]}, "error": ""}
    entry = {"cancel": cancel, "workflow_id": wf["id"], "run": run}
    _RUNNING[rid] = entry
    from .. import keepawake
    keepawake.set_reason(f"run:{rid}", True)  # a long video run is not cut by sleep mode (setting automation.keep_awake)
    entry["task"] = asyncio.create_task(_run(wf, run, cancel))
    bus.publish("workflow", "run", _summary(run))
    return rid


def stop(rid: str) -> bool:
    entry = _RUNNING.get(rid)
    if not entry:
        return False
    entry["cancel"].set()
    approvals.cancel_all_for(_ctx_run_id(rid))
    return True


async def run_now(wf: dict, trigger: dict | None = None) -> dict:
    """Run and wait for the end (tests, the draft check)."""
    rid = start(wf, trigger)
    await _RUNNING[rid]["task"]
    return store.get_run(wf["id"], rid) or {}


def _ctx_run_id(rid: str) -> str:
    return f"wf-{rid}"


def _summary(run: dict) -> dict:
    return {k: run.get(k) for k in ("id", "workflow_id", "name", "status", "started", "ended", "error")} | \
        {"nodes": {k: v.get("status") for k, v in run["nodes"].items()}}


def _publish_node(run: dict, nid: str) -> None:
    st = run["nodes"][nid]
    bus.publish("workflow", "node", {"run_id": run["id"], "workflow_id": run["workflow_id"], "node_id": nid,
                                     "status": st.get("status"), "output": str(st.get("output") or "")[:LIVE_LIMIT],
                                     "files": st.get("files") or [], "error": st.get("error") or "",
                                     "attempts": st.get("attempts", 0)})


async def _run(wf: dict, run: dict, cancel: asyncio.Event) -> None:
    by_id = {n["id"]: n for n in wf["nodes"]}
    incoming: dict[str, list[dict]] = {n["id"]: [] for n in wf["nodes"]}
    for e in wf["edges"]:
        incoming[e["to"]].append(e)
    ctx = {"trigger": run["trigger"], "workflow": {"name": wf["name"], "id": wf["id"]}, "nodes": run["nodes"]}
    root = store.files_dir(wf["id"])
    try:
        for nid in N.order(wf) or []:
            if cancel.is_set():
                raise Stopped
            node, st = by_id[nid], run["nodes"][nid]
            if node["type"] != "trigger" and not any(_live(e, run) for e in incoming[nid]):
                st["status"] = "skipped"
                _publish_node(run, nid)
                continue
            if node.get("disabled"):
                st.update(status="done", output="", skipped_by_user=True)  # a switched-off node passes through
                _publish_node(run, nid)
                continue
            st.update(status="running", started=time.time(), attempts=0)
            _publish_node(run, nid)
            last_err = ""
            for attempt in range(node.get("retry", 0) + 1):
                st["attempts"] = attempt + 1
                try:
                    out = await asyncio.wait_for(_exec(wf, node, ctx, root, run, cancel), node.get("timeout", 600))
                    st.update(out)
                    st["status"] = "done"
                    last_err = ""
                    break
                except Stopped:
                    raise
                except asyncio.TimeoutError:
                    last_err = f"Timed out after {node.get('timeout', 600)} s."
                except Exception as e:  # noqa: BLE001  a node's failure is its result
                    last_err = str(e)[:2000] or type(e).__name__
                if cancel.is_set():
                    raise Stopped
                if attempt < node.get("retry", 0):
                    st["error"] = f"{last_err} (retrying)"
                    _publish_node(run, nid)
                    await asyncio.sleep(min(30, 3 * (attempt + 1)))
            if last_err:
                st.update(status="error", error=last_err)
            st["ended"] = time.time()
            if isinstance(st.get("output"), str) and len(st["output"]) > OUT_LIMIT:
                st["output"] = st["output"][:OUT_LIMIT] + f"\n...[{len(st['output']) - OUT_LIMIT} more characters]"
            _publish_node(run, nid)
        failed = [k for k, v in run["nodes"].items() if v.get("status") == "error"]
        run["status"] = "error" if failed else "ok"
        if failed:
            run["error"] = f"{len(failed)} step(s) failed: " + ", ".join(by_id[k].get("label") or k for k in failed)
        work = [k for k, n in by_id.items() if n["type"] != "trigger" and not n.get("disabled")]
        if not failed and work and not any(run["nodes"][k].get("status") == "done" for k in work):
            # every step was skipped: nothing was done, so the run is no success (big test 2026-12-08, B10)
            run["status"], run["error"] = "error", "No step ran: every step was skipped (check the edges and conditions)."
    except (Stopped, asyncio.CancelledError):
        run["status"] = "stopped"
        for v in run["nodes"].values():
            if v.get("status") in ("waiting", "running"):
                v["status"] = "stopped"
    except Exception as e:  # noqa: BLE001
        log.exception("workflow run")
        run["status"], run["error"] = "error", str(e)[:500]
    finally:
        run["ended"] = time.time()
        try:  # the Verification Engine's view of the run: a run called "ok" with a failed step is not ok
            from ..verification.workflow_check import verify_run
            v = verify_run(wf, run)
            run["verification"] = v.to_dict()
            if v.status == "FAILED" and run.get("status") == "ok":
                run["status"], run["error"] = "error", "; ".join(v.problems()[:3])
        except Exception:  # noqa: BLE001 - the check must never lose the run record
            log.exception("workflow run verification")
        store.save_run(run)
        store.patch_state(wf["id"], last_run={"id": run["id"], "status": run["status"], "ended": run["ended"]})
        _RUNNING.pop(run["id"], None)
        from .. import keepawake
        keepawake.set_reason(f"run:{run['id']}", False)
        bus.publish("workflow", "run", _summary(run))
        try:  # outside channels (desktop, push, Discord, Telegram, SMS) for a finished or failed run
            from .. import notifier
            notifier.run_finished(wf, run)
        except Exception:  # noqa: BLE001 - a notification never breaks the run record
            log.exception("workflow run notification")


def _live(edge: dict, run: dict) -> bool:
    src = run["nodes"].get(edge["from"]) or {}
    if src.get("status") != "done":
        return False
    if edge.get("cond") in ("true", "false"):
        return str(src.get("branch")) == edge["cond"]
    return True


async def _exec(wf: dict, node: dict, ctx: dict, root: Path, run: dict, cancel: asyncio.Event) -> dict:
    t, p = node["type"], N.render(node.get("params") or {}, ctx)
    if t == "trigger":
        trig = run["trigger"]
        return {"output": trig.get("text") or "" if trig.get("kind") == "message" else trig["datetime"]}
    if t == "reply":
        from . import inbox
        return {"output": await inbox.reply(run, str(p.get("text") or "")[:4000])}
    if t == "delay":
        secs = max(0.0, min(86400.0, float(p.get("seconds") or 0)))
        try:
            await asyncio.wait_for(cancel.wait(), secs)
            raise Stopped
        except asyncio.TimeoutError:
            pass
        return {"output": f"waited {secs:g} s"}
    if t == "condition":
        ok = N.compare(p.get("left", ""), p.get("op") or "not_empty", p.get("right", ""))
        return {"output": "true" if ok else "false", "branch": "true" if ok else "false"}
    if t == "notify":
        title = str(p.get("title") or wf["name"])[:200]
        text = str(p.get("text") or "")[:2000]
        bus.publish("workflow", "notify", {"workflow_id": wf["id"], "run_id": run["id"], "title": title, "text": text})
        out = f"{title}\n{text}".strip()
        from .. import notifier
        chans = p.get("channels") if isinstance(p.get("channels"), list) and p.get("channels") else None
        if notifier.wants("workflow_notify"):  # to the step's own channels, else to all that are on: desktop, push, Discord, Telegram, SMS (Settings > Notifications)
            sent = await notifier.send(title, text, chans, url="/#workflows")
            if sent:
                out += "\n\n" + "\n".join(f"{k}: {v}" for k, v in sent.items())
        return {"output": out}
    if t == "ai":
        return await _ai(p, cancel)
    if t == "tool":
        _check_filled(node, p, ctx)
        return await _tool(wf, node, p, root, run, cancel)
    raise ValueError(f"Unknown node type {t}")


def _check_filled(node: dict, p: dict, ctx: dict) -> None:
    """A tool argument that was only {{references}} and filled in as nothing: stop with the real cause (which
    reference, from which step) instead of the tool's own "give the text" message (2026-12-08: a drafted video
    flow read a JSON field the AI step never wrote and the voice step said only "Give the text to read.")."""
    raw = (node.get("params") or {}).get("args") or {}
    bad = []
    for k, v in raw.items():
        if N.refs_in(v) and not str((p.get("args") or {}).get(k) or "").strip():
            bad.append((k, N.empty_refs(v, ctx)))
    body = (node.get("params") or {}).get("body")
    if N.refs_in(body) and not str(p.get("body") or "").strip():
        bad.append(("body", N.empty_refs(body, ctx)))
    if bad:
        say = N.Say(N.ui_lang())
        parts = []
        for k, refs in bad:
            names = ", ".join(refs) or "?"
            src = sorted({r[2:-2].split(".")[0] for r in refs})
            parts.append(say("empty_ref", "'{arg}' came out empty: {refs}", arg=k, refs=names)
                         + (say("empty_ref_src", " (step {steps} gave no such value)", steps=", ".join(src)) if src else ""))
        raise ValueError("; ".join(parts) + say("empty_ref_fix", ". Make the earlier step produce it (for an AI step: "
                                                "ask for that exact JSON field in its prompt) or change the reference."))


async def _ai(p: dict, cancel: asyncio.Event) -> dict:
    from ..llm import router
    prompt = str(p.get("prompt") or "").strip()
    want_json = bool(p.get("json"))
    mid = str(p.get("model") or "").strip()
    if not mid:
        mid, _why = await router.pick(p.get("need") or "writing", len(prompt) // 3 + 2000)
        mid = mid or load_settings().get("active_model") or ""
    if not mid:
        raise ValueError(N.Say(N.ui_lang())("no_model", "No model is set up: choose one in the step or in Settings > "
                                            "Models."))
    lang = ui_lang() or "en"
    system = str(p.get("system") or "").strip() or (
        "You are one step of an automated workflow. Do exactly the task and answer with the result only: no "
        "introduction, no questions back, no offers of more help. Write in " + N.lang_name(lang)
        + " unless the task asks for another language.")
    if want_json:
        system += " Answer with ONE valid JSON value and nothing else (no code fence)."
    text = (await router.complete(mid, [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                                  {}, cancel)).strip()
    if cancel.is_set():
        raise Stopped
    if not text:
        raise ValueError(N.Say(lang)("empty_answer", "{model} returned an empty answer.", model=mid))
    out = {"output": text, "model": mid}
    if want_json:
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
        try:
            out["json"] = json.loads(raw)
        except ValueError:
            m = re.search(r"[\[{].*[\]}]", raw, re.S)
            try:
                out["json"] = json.loads(m.group(0)) if m else None
            except ValueError:
                out["json"] = None
        if out["json"] is None:
            raise ValueError(N.Say(lang)("bad_json", "The model's answer is not valid JSON."))
    return out


async def _tool(wf: dict, node: dict, p: dict, root: Path, run: dict, cancel: asyncio.Event) -> dict:
    from ..tools.registry import TOOLS, ToolContext, split_args
    name = p.get("tool") or ""
    spec = TOOLS.get(name)
    if not spec or name in N.AGENT_ONLY:
        raise ValueError(N.Say(N.ui_lang())("unknown_tool", "Unknown tool '{tool}'.", tool=name))
    # switches from the editor arrive as booleans; tools read their arguments as text ("true" / "false")
    raw = {k: ("true" if v is True else "false" if v is False else v) for k, v in (p.get("args") or {}).items()
           if v not in (None, "")}
    args, body = split_args(name, raw)
    if str(p.get("body") or "").strip():
        body = str(p["body"])
    session = root / ".session"
    session.mkdir(parents=True, exist_ok=True)
    steps: list[dict] = []
    ctx = ToolContext(run_id=_ctx_run_id(run["id"]), root=root, mode=wf.get("permission_mode") or "auto",
                      cancel=cancel, session_dir=session, owner=f"workflow:{wf['id']}",
                      step=lambda kind, data: steps.append({"kind": kind, **({"data": data} if data else {})}),
                      lang=ui_lang() or "en", goal=f"Workflow '{wf['name']}', step "
                      f"'{node.get('label') or node['id']}'", agent="workflow")
    res = await spec.fn(ctx, args, body)
    if cancel.is_set():
        raise Stopped
    files = _files(root, ctx.files_changed, res.data)
    out = {"output": str(res.output or ""), "files": files}
    if not res.ok:
        raise ValueError(str(res.output or N.Say(N.ui_lang())("tool_failed", "The tool failed."))[:2000])
    return out


def _files(root: Path, changed: list, data: dict) -> list[str]:
    """Files a tool made, relative to the workflow's folder (only ones that exist there)."""
    cands = list(changed or [])
    for k in ("path", "output", "file", "audio", "video", "image"):
        if isinstance((data or {}).get(k), str):
            cands.append(data[k])
    for k in ("files", "paths", "images"):
        if isinstance((data or {}).get(k), list):
            cands += [x for x in data[k] if isinstance(x, str)]
    out: list[str] = []
    base = root.resolve()
    for c in cands:
        p = Path(c)
        p = p if p.is_absolute() else base / p
        try:
            rel = p.resolve().relative_to(base).as_posix()
        except (ValueError, OSError):
            continue
        if p.is_file() and rel not in out:
            out.append(rel)
    return out[:50]
