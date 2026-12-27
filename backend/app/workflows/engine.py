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
STOP_GRACE = 2  # seconds a step has to end by itself after Stop (a command closes its programs), then it is cut off
OUT_LIMIT = 60_000  # characters of one node's output kept in the run record
LIVE_LIMIT = 4000  # characters sent with the live event
_RUNNING: dict[str, dict] = {}  # rid -> {"task", "cancel", "workflow_id", "run"}


# what a step tells beside its text; the run page shows these as cards, badges and buttons
KEPT = ("results", "link", "links", "sent", "sent_to", "draft", "rows", "model", "tried", "rules", "branch", "started", "ended", "tolerated",
        "reused")


class Stopped(Exception):
    pass


def running_for(wid: str) -> str | None:
    return next((rid for rid, r in _RUNNING.items() if r["workflow_id"] == wid), None)


def running() -> list[dict]:
    return [{"id": rid, "workflow_id": r["workflow_id"], "started": r["run"]["started"], "status": "running",
             "test": r["run"].get("test") or "", "nodes": {k: v.get("status") for k, v in r["run"]["nodes"].items()}}
            for rid, r in _RUNNING.items()]


def waiting_runs() -> list[tuple[str, str]]:
    """(the run id approvals know, the workflow's id) of every live run."""
    return [(_ctx_run_id(rid), r["workflow_id"]) for rid, r in _RUNNING.items()]


def _month(now: dt.datetime) -> str:
    """"Aralık 2026": the month the way a search in the app's language writes it."""
    names = _say("months", "January February March April May June July August September October November December").split()
    return f"{names[now.month - 1]} {now.year}" if len(names) == 12 else now.strftime("%Y-%m")


def _trigger_info(kind: str) -> dict:
    now = dt.datetime.now()
    return {"kind": kind, "datetime": now.strftime("%Y-%m-%d %H:%M"), "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M"), "weekday": now.strftime("%A"),
            "month": _month(now), "ts": time.time()}


def _say(key: str, fallback: str, **values) -> str:
    return N.Say(ui_lang() or "en")(key, fallback, **values)


def start(wf: dict, trigger: dict | None = None, reuse: dict | None = None, only: str = "") -> str:
    """Start a run in the background and return its id. Raises ValueError when the graph cannot run.

    reuse: an earlier run whose finished steps are taken over instead of run again (going on after a failed step).
    only: with reuse, this one step alone runs with their results (trying a step); nothing of it goes to the history."""
    errs = N.check(wf, lang=N.ui_lang())
    if errs:
        raise ValueError(" ".join(errs[:4]))
    tp = (N.trigger_of(wf) or {}).get("params") or {}
    if tp.get("kind") == "message" and (trigger or {}).get("kind") != "message":
        # started by hand: a test message (the trigger's own sample), replies are shown instead of sent
        trigger = {"kind": "message", "channel": "test", "from": "test", "name": "Test", "chat": "test",
                   "text": str(tp.get("sample") or "").strip() or "Merhaba / Hello"}
    if reuse:
        trigger = {**(reuse.get("trigger") or {}), "ts": time.time()}  # the same date and message: files keep their names
    rid = store.new_id("r")
    cancel = asyncio.Event()
    run = {"id": rid, "workflow_id": wf["id"], "name": wf["name"], "status": "running", "started": time.time(),
           "ended": None, "trigger": {**_trigger_info((trigger or {}).get("kind") or "manual"), **(trigger or {})},
           "nodes": {n["id"]: {"status": "waiting", **_what(n)} for n in wf["nodes"]}, "error": ""}
    if reuse:
        run["from_run"] = reuse.get("id")
        for n in wf["nodes"]:
            old = (reuse.get("nodes") or {}).get(n["id"]) or {}
            if n["id"] != only and old.get("status") == "done":
                run["nodes"][n["id"]] = {**old, **_what(n), "reused": True}
    if only:
        run["test"] = only
        node = next(n for n in wf["nodes"] if n["id"] == only)
        names = {n["id"]: n.get("label") or n["id"] for n in wf["nodes"]}
        need = sorted({names[src] for src, _ in N.refs_in(node.get("params") or {})
                       if src in names and src not in ("trigger", only) and run["nodes"][src].get("status") != "done"})
        if need:
            raise ValueError(_say("test_needs", "This step uses the result of: {steps}. Run the workflow once first.", steps=", ".join(need)))
    entry = {"cancel": cancel, "workflow_id": wf["id"], "run": run}
    _RUNNING[rid] = entry
    from .. import keepawake
    keepawake.set_reason(f"run:{rid}", True)  # a long video run is not cut by sleep mode (setting automation.keep_awake)
    if not only:
        store.save_run(run)  # in the history from the first second: a run the app's end cuts is not lost
    entry["task"] = asyncio.create_task(_run(wf, run, cancel))
    bus.publish("workflow", "run", _summary(run))
    return rid


def _what(n: dict) -> dict:
    """What a step was when it ran: the history still names it after the step is renamed or removed."""
    return {"label": n.get("label") or "", "type": n["type"], **({"tool": (n.get("params") or {}).get("tool") or ""} if n["type"] == "tool" else {})}


def not_started(wf: dict, trigger: dict, error: str, status: str = "error") -> None:
    """A timed or message run that could not start (or was missed): written to the history and told like a failed one."""
    now = time.time()
    run = {"id": store.new_id("r"), "workflow_id": wf["id"], "name": wf["name"], "status": status, "started": now, "ended": now,
           "trigger": {**_trigger_info(trigger.get("kind") or "schedule"), **trigger}, "nodes": {}, "error": error}
    store.save_run(run)
    store.patch_state(wf["id"], last_run={"id": run["id"], "status": status, "ended": now})
    bus.publish("workflow", "run", _summary(run))
    from .. import notifier
    notifier.run_finished(wf, run)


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


def workflow_of(ctx_run_id: str) -> str:
    """The workflow whose run asks for an approval (approval cards carry only the run's id)."""
    entry = _RUNNING.get(ctx_run_id.removeprefix("wf-"))
    return entry["workflow_id"] if entry else ""


def _ctx_run_id(rid: str) -> str:
    return f"wf-{rid}"


def _summary(run: dict) -> dict:
    return {k: run.get(k) for k in ("id", "workflow_id", "name", "status", "started", "ended", "error", "test", "warned")} | \
        {"nodes": {k: v.get("status") for k, v in run["nodes"].items()}}


def _publish_node(run: dict, nid: str) -> None:
    st = run["nodes"][nid]
    bus.publish("workflow", "node", {"run_id": run["id"], "workflow_id": run["workflow_id"], "node_id": nid,
                                     "status": st.get("status"), "output": str(st.get("output") or "")[:LIVE_LIMIT],
                                     "files": st.get("files") or [], "error": st.get("error") or "",
                                     "attempts": st.get("attempts", 0),
                                     **{k: st[k] for k in KEPT if st.get(k)}})
    if not run.get("test") and st.get("status") != "running":
        store.save_run(run)


async def _until_stopped(work, limit: float | None, cancel: asyncio.Event) -> dict:
    """A step's result, unless Stop is pressed or its time is over first. The step used to be asked only after it had
    ended: Stop did nothing for as long as a video or a speech took, and a new run was refused meanwhile."""
    job, stop = asyncio.ensure_future(work), asyncio.ensure_future(cancel.wait())
    try:
        await asyncio.wait({job, stop}, timeout=limit, return_when=asyncio.FIRST_COMPLETED)
        if cancel.is_set():
            await asyncio.wait({job}, timeout=STOP_GRACE)
            raise Stopped
        if not job.done():
            raise asyncio.TimeoutError
        return job.result()
    finally:
        stop.cancel()
        job.cancel()
        await asyncio.wait({job}, timeout=STOP_GRACE)
        if job.done() and not job.cancelled():
            job.exception()  # read, so that it is not reported as forgotten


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
            if st.get("reused") or (run.get("test") and nid != run["test"]):
                continue
            if node["type"] != "trigger" and not run.get("test") and not any(_live(e, run) for e in incoming[nid]):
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
                    # a waiting step has its own time: with the limit of 600 s a wait of an hour always failed
                    limit = None if node["type"] == "delay" else node.get("timeout", 600)
                    out = await _until_stopped(_exec(wf, node, ctx, root, run, cancel), limit, cancel)
                    st.update(out)
                    st["status"] = "done"
                    last_err = ""
                    break
                except Stopped:
                    raise
                except asyncio.TimeoutError:
                    last_err = _say("timeout", "Timed out after {s} s.", s=node.get("timeout", 600))
                except Exception as e:  # noqa: BLE001  a node's failure is its result
                    last_err = str(e)[:2000] or type(e).__name__
                if cancel.is_set():
                    raise Stopped
                if attempt < node.get("retry", 0):
                    st["error"] = last_err + " " + _say("retrying", "(retrying)")
                    _publish_node(run, nid)
                    try:  # the pause ends at once when the run is stopped, and the step is not tried again
                        await asyncio.wait_for(cancel.wait(), min(30, 3 * (attempt + 1)))
                        raise Stopped
                    except asyncio.TimeoutError:
                        pass
            if last_err:
                st.update(status="error", error=last_err)
                if node.get("on_error") == "continue":
                    st["tolerated"], run["warned"] = True, True
            else:
                st.pop("error", None)  # the note of a try that failed before the one that worked
            st["ended"] = time.time()
            if isinstance(st.get("output"), str) and len(st["output"]) > OUT_LIMIT:
                st["output"] = st["output"][:OUT_LIMIT] + f"\n...[{len(st['output']) - OUT_LIMIT} more characters]"
            _publish_node(run, nid)
        failed = [k for k, v in run["nodes"].items() if v.get("status") == "error" and not v.get("tolerated")]
        run["status"] = "error" if failed else "ok"
        if failed:
            run["error"] = _say("steps_failed", "{n} step(s) failed: {steps}", n=len(failed),
                                steps=", ".join(by_id[k].get("label") or k for k in failed))
        work = [k for k, n in by_id.items() if n["type"] != "trigger" and not n.get("disabled")]
        if not failed and not run.get("test") and work and not any(run["nodes"][k].get("status") == "done" for k in work):
            # every step was skipped: nothing was done, so the run is no success (big test 2026-12-08, B10)
            run["status"], run["error"] = "error", _say(
                "none_ran", "No step ran: every step was skipped (check the edges and conditions).")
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
        try:
            if not run.get("test"):
                store.save_run(run)
                store.patch_state(wf["id"], last_run={"id": run["id"], "status": run["status"], "ended": run["ended"],
                                                      **({"warned": True} if run.get("warned") else {})})
            if wf["id"] in store.GONE:
                store.clear(wf["id"])
        except OSError:  # a file held by another program: without this the run stayed "running" until a restart
            log.exception("workflow run record")
        _RUNNING.pop(run["id"], None)
        from .. import keepawake
        keepawake.set_reason(f"run:{run['id']}", False)
        bus.publish("workflow", "run", _summary(run))
        try:  # outside channels (desktop, push, Discord, Telegram, SMS) for a finished or failed run
            from .. import notifier
            if not run.get("test"):
                notifier.run_finished(wf, run)
        except Exception:  # noqa: BLE001 - a notification never breaks the run record
            log.exception("workflow run notification")


def _live(edge: dict, run: dict) -> bool:
    src = run["nodes"].get(edge["from"]) or {}
    if src.get("status") != "done" and not src.get("tolerated"):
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
        if re.fullmatch(r"\d{1,2}:\d\d", str(p.get("until") or "")):
            from .schedule import next_due
            secs = (next_due({"kind": "daily", "time": p["until"]}, time.time()) or time.time()) - time.time()
        else:
            secs = max(0.0, min(86400.0, float(p.get("seconds") or 0)))
        try:
            await asyncio.wait_for(cancel.wait(), secs)
            raise Stopped
        except asyncio.TimeoutError:
            pass
        return {"output": _say("waited", "Waited {s} s", s=round(secs))}
    if t == "condition":
        from . import steps
        return await steps.condition(p, lambda q, text: _yes_no(p, q, text, cancel))
    if t == "notify":
        title = str(p.get("title") or wf["name"])[:200]
        text = str(p.get("text") or "")[:2000]
        made = [f for v in run["nodes"].values() for f in v.get("files") or []]
        bus.publish("workflow", "notify", {"workflow_id": wf["id"], "run_id": run["id"], "title": title, "text": text,
                                           "files": made[:20]})
        out = {"output": f"{title}\n{text}".strip()}
        from .. import notifier
        chans = p.get("channels") if isinstance(p.get("channels"), list) and p.get("channels") else None
        sent = {c: "off" for c in chans or notifier.on_channels() or ["desktop"]}
        if notifier.wants("workflow_notify"):  # to the step's own channels, else to all that are on: desktop, push, Discord, Telegram, SMS (Settings > Notifications)
            files = [q for f in str(p.get("files") or "").split("\n") if f.strip() and (q := root / f.strip()).is_file()
                     and q.resolve().is_relative_to(root.resolve())]
            sent = await notifier.send(title, text, chans, url=notifier.run_link(wf["id"], run["id"]), files=files,
                                       actions=notifier.run_actions(wf["id"], run["id"], made)) or sent
        out["sent"] = sent
        return out
    if t == "ai":
        def at_work(mid: str) -> None:  # a free model may take a minute to begin: the page names who is being waited for
            run["nodes"][node["id"]]["model"] = mid
            _publish_node(run, node["id"])
        return await _ai(p, cancel, at_work)
    if t == "team":  # the office's team does it: a task on its board, with its people, its folder and its memory
        from .. import office_team
        return await office_team.work(str(p.get("task") or ""), p, str(p.get("model") or ""), wf.get("permission_mode") or "auto", N.ui_lang(), cancel,
                                      wf["id"], root, name=node.get("label") or wf["name"])
    if t in N.GOOGLE_STEPS:
        from . import steps
        return await steps.google(t, p, lambda tool, args: _tool(wf, node, {"tool": tool, "args": args}, root, run, cancel))
    if t == "tool":
        _check_filled(node, p, ctx)
        if p.get("tool") == "research":
            from . import steps
            claimed: set = set()
            return await steps.research(p.get("args") or {}, lambda tool, args: _tool(wf, node, {**p, "tool": tool, "args": args}, root, run,
                                                                                     cancel, claimed))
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


async def _yes_no(p: dict, question: str, text: str, cancel: asyncio.Event) -> bool:
    out = await _ai({"model": p.get("model"), "need": "reasoning", "json": True, "system": "You decide one yes / no question about a text.",
                     "prompt": f"Question: {question}\n\nText:\n{text[:12000]}\n\nAnswer as JSON: {{\"yes\": true}} or {{\"yes\": false}}"}, cancel)
    v = out["json"].get("yes") if isinstance(out["json"], dict) else out["json"]
    if not isinstance(v, bool):
        raise ValueError(_say("no_yes_no", "The model gave no clear yes or no."))
    return v


async def _ai(p: dict, cancel: asyncio.Event, at_work=None) -> dict:
    """The step's model; when it fails, up to two others of the pool (unless the step says to stay with it)."""
    from ..llm import router
    tried: list[dict] = []
    while True:
        try:
            out = await _ai_once(p, cancel, {x["model"] for x in tried}, at_work)
            return {**out, **({"tried": tried} if tried else {})}
        except (Stopped, asyncio.CancelledError):
            raise
        except Exception as e:  # noqa: BLE001 - quota, sign-in, an empty or broken answer: another model may do it
            mid = getattr(e, "model", "") or p.get("model") or ""
            tried.append({"model": mid, "error": str(e)[:300]})
            if cancel.is_set() or not mid or len(tried) > 2 or p.get("fallback") is False:
                raise
            nxt, _why = await router.pick(p.get("need") or "writing", len(str(p.get("prompt") or "")) // 3 + 2000,
                                          exclude={x["model"] for x in tried})
            if not nxt:
                raise
            log.info("workflow AI step: %s failed (%s), trying %s", mid, e, nxt)
            p = {**p, "model": nxt}


async def _ai_once(p: dict, cancel: asyncio.Event, not_these: set[str], at_work=None) -> dict:
    from ..llm import router
    prompt = str(p.get("prompt") or "").strip()
    want_json = bool(p.get("json"))
    mid = str(p.get("model") or "").strip()
    if not mid:
        mid, _why = await router.pick(p.get("need") or "writing", len(prompt) // 3 + 2000, exclude=not_these)
        mid = mid or load_settings().get("active_model") or ""
    if not mid:
        raise ValueError(N.Say(N.ui_lang())("no_model", "No model is set up: choose one in the step or in Settings > "
                                            "Models."))
    if at_work:
        at_work(mid)
    lang = ui_lang() or "en"
    system = str(p.get("system") or "").strip() or (
        "You are one step of an automated workflow. Do exactly the task and answer with the result only: no "
        "introduction, no questions back, no offers of more help. Write in " + N.lang_name(lang)
        + " unless the task asks for another language.")
    if want_json:
        system += " Answer with ONE valid JSON value and nothing else (no code fence)."
    def bad(e: Exception) -> Exception:
        e.model = mid  # which model it was, for the next try and for the run page
        return e
    try:
        text = (await router.complete(mid, [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                                      {"effort": str(p["effort"])} if p.get("effort") else {}, cancel)).strip()
    except Exception as e:  # noqa: BLE001
        raise bad(e)
    if cancel.is_set():
        raise Stopped
    if not text:
        raise bad(ValueError(N.Say(lang)("empty_answer", "{model} returned an empty answer.", model=mid)))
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
            raise bad(ValueError(N.Say(lang)("bad_json", "The model's answer is not valid JSON.")))
    return out


async def _tool(wf: dict, node: dict, p: dict, root: Path, run: dict, cancel: asyncio.Event, claimed: set | None = None) -> dict:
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
    if claimed is not None:
        ctx.read_urls = claimed  # several questions of one step share the pages they have read
    res = await spec.fn(ctx, args, body)
    if cancel.is_set():
        raise Stopped
    files = _files(root, ctx.files_changed, res.data)
    out = {"output": str(res.output or ""), "files": files}
    if isinstance((res.data or {}).get("results"), list):
        out["results"] = [{k: r.get(k) for k in ("title", "url", "snippet", "read") if r.get(k)} for r in res.data["results"]
                          if isinstance(r, dict) and str(r.get("url") or "").startswith("http")][:12]
        out["output"] = re.sub(r"\AEngines: [^\n]*\n+", "", out["output"])  # which search engines answered: not for the next step
    if link := (res.data or {}).get("link"):
        out["link"] = str(link)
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
