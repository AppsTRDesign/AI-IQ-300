"""Workflow Studio: graph checks, templates ({{...}}), conditions, the engine (order, branches, retries, stop),
schedules (daily / interval / cron), the API and the draft from a sentence (mock model)."""
import asyncio
import datetime as dt
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.workflows import engine, nodes, schedule, store, templates


def wf_of(nodes_, edges, **kw):
    return store.normalize({"id": kw.pop("id", "wtest"), "name": "Test", "nodes": nodes_, "edges": edges,
                            "permission_mode": "auto", **kw})


TRIG = {"id": "trigger", "type": "trigger", "params": {"kind": "manual"}}


def run(wf):
    store.save(wf, keep_state=False)
    return asyncio.run(engine.run_now(wf))


# ---------- graph ----------
def test_order_and_cycles():
    wf = wf_of([TRIG, {"id": "b", "type": "delay"}, {"id": "a", "type": "delay"}],
               [{"from": "trigger", "to": "a"}, {"from": "a", "to": "b"}])
    assert nodes.order(wf) == ["trigger", "a", "b"]
    wf["edges"].append({"from": "b", "to": "a", "cond": ""})
    assert nodes.order(wf) is None
    assert any("loop" in p for p in nodes.check(wf))


def test_check_finds_problems():
    wf = wf_of([{"id": "x", "type": "tool", "params": {"tool": "todo"}},
                {"id": "y", "type": "ai", "params": {"prompt": " "}},
                {"id": "z", "type": "condition", "params": {"op": "bogus"}}], [])
    errs = " ".join(nodes.check(wf))
    assert "exactly one trigger" in errs and "choose a tool" in errs and "needs a prompt" in errs and "comparison" in errs
    bad = wf_of([{"id": "trigger", "type": "trigger", "params": {"kind": "daily", "time": "25:00"}}], [])
    assert "HH:MM" in " ".join(nodes.check(bad))
    cron = wf_of([{"id": "trigger", "type": "trigger", "params": {"kind": "cron", "cron": "0 9 *"}}], [])
    assert "5 fields" in " ".join(nodes.check(cron))


def test_normalize_drops_bad_edges_and_duplicates():
    wf = wf_of([TRIG, {"id": "a", "type": "delay"}, {"id": "a", "type": "delay"}],
               [{"from": "trigger", "to": "a"}, {"from": "trigger", "to": "a"}, {"from": "a", "to": "ghost"},
                {"from": "a", "to": "a"}])
    assert [n["id"] for n in wf["nodes"]] == ["trigger", "a", "a_2"]
    assert wf["edges"] == [{"from": "trigger", "to": "a", "cond": ""}]


def test_catalogue_has_tools_with_schemas_and_no_agent_only_ones():
    cat = nodes.catalogue()
    names = {t["name"] for t in cat["tools"]}
    assert {"web_search", "generate_image", "text_to_speech", "edit_video", "write_file", "mcp"} <= names
    assert not names & nodes.AGENT_ONLY
    ws = next(t for t in cat["tools"] if t["name"] == "web_search")
    assert ws["group"] == "web" and "query" in ws["schema"]["properties"] and ws["schema"]["required"] == ["query"]


# ---------- templates ----------
def test_render_templates():
    ctx = {"trigger": {"datetime": "2026-12-05 09:00", "date": "2026-12-05"}, "workflow": {"name": "W"},
           "nodes": {"a": {"status": "done", "output": "hello", "files": ["x.png", "y.png"],
                           "json": {"title": "T", "items": [{"cap": 'say "hi"\nnow'}]}}}}
    assert nodes.render("{{a}} {{a.output}} {{a.file}}", ctx) == "hello hello x.png"
    assert nodes.render("{{a.files}}", ctx) == "x.png\ny.png"
    assert nodes.render("{{a.json.title}} {{trigger.date}} {{now}} {{workflow.name}}", ctx) == "T 2026-12-05 2026-12-05 09:00 W"
    assert nodes.render("{{missing.output}}", ctx) == "{{missing.output}}"  # a typo stays visible
    # inside a JSON text the value is escaped, so the JSON stays valid
    text = nodes.render('{"caption": "{{a.json.items.0.cap}}"}', ctx)
    assert json.loads(text)["caption"] == 'say "hi"\nnow'
    assert nodes.render({"k": ["{{a}}"]}, ctx) == {"k": ["hello"]}


@pytest.mark.parametrize("left,op,right,want", [
    ("Server error 500", "contains", "error", True), ("ok", "not_contains", "error", True),
    (" a ", "equals", "a", True), ("", "empty", "", True), ("x", "not_empty", "", True),
    ("HTTP 503", "regex", r"50[0-4]", True), ("price 1.250,5", "gt", "1000", True), ("42", "gt", "41", True),
    ("abc", "lt", "5", False)])
def test_compare(left, op, right, want):
    assert nodes.compare(left, op, right) is want


# ---------- engine ----------
def test_engine_runs_tools_in_order_and_fills_templates(monkeypatch):
    async def fake_complete(mid, messages, opts=None, cancel=None):
        return "Report about " + messages[-1]["content"]

    from app.llm import router
    monkeypatch.setattr(router, "complete", fake_complete)
    monkeypatch.setattr(router, "pick", lambda *a, **k: _done(("mock:model", "")))
    wf = wf_of([TRIG,
                {"id": "write", "type": "ai", "params": {"prompt": "the day {{trigger.date}}"}},
                {"id": "save", "type": "tool", "params": {"tool": "write_file",
                                                         "args": {"path": "out/report.md", "content": "{{write.output}}"}}},
                {"id": "say", "type": "notify", "params": {"title": "Done", "text": "{{save.file}}"}}],
               [{"from": "trigger", "to": "write"}, {"from": "write", "to": "save"}, {"from": "save", "to": "say"}],
               id="w_order")
    r = run(wf)
    assert r["status"] == "ok", r
    assert r["nodes"]["write"]["model"] == "mock:model"
    f = store.files_dir("w_order") / "out" / "report.md"
    assert f.read_text(encoding="utf-8").startswith("Report about the day 20")
    assert r["nodes"]["save"]["files"] == ["out/report.md"]
    assert r["nodes"]["say"]["output"] == "Done\nout/report.md"
    assert store.runs("w_order")[0]["status"] == "ok"
    assert store.get("w_order")["last_run"]["status"] == "ok"


async def _done(v):
    return v


def test_condition_branches_and_skips():
    wf = wf_of([TRIG,
                {"id": "c", "type": "condition", "params": {"left": "{{trigger.kind}}", "op": "equals", "right": "manual"}},
                {"id": "yes", "type": "notify", "params": {"title": "yes"}},
                {"id": "no", "type": "notify", "params": {"title": "no"}},
                {"id": "after_no", "type": "delay", "params": {"seconds": 0}}],
               [{"from": "trigger", "to": "c"}, {"from": "c", "to": "yes", "cond": "true"},
                {"from": "c", "to": "no", "cond": "false"}, {"from": "no", "to": "after_no"}], id="w_cond")
    r = run(wf)
    st = {k: v["status"] for k, v in r["nodes"].items()}
    assert st == {"trigger": "done", "c": "done", "yes": "done", "no": "skipped", "after_no": "skipped"}
    assert r["status"] == "ok"


def test_failed_step_stops_its_branch_only_and_retries():
    wf = wf_of([TRIG,
                {"id": "bad", "type": "tool", "retry": 1, "params": {"tool": "read_file", "args": {"path": "nope.txt"}}},
                {"id": "after_bad", "type": "notify", "params": {"title": "x"}},
                {"id": "other", "type": "notify", "params": {"title": "independent"}}],
               [{"from": "trigger", "to": "bad"}, {"from": "bad", "to": "after_bad"}, {"from": "trigger", "to": "other"}],
               id="w_fail")
    r = run(wf)
    assert r["status"] == "error" and "bad" in r["error"]
    assert r["nodes"]["bad"]["status"] == "error" and r["nodes"]["bad"]["attempts"] == 2
    assert r["nodes"]["after_bad"]["status"] == "skipped"
    assert r["nodes"]["other"]["status"] == "done"


def test_stop_ends_a_waiting_run():
    wf = wf_of([TRIG, {"id": "wait", "type": "delay", "params": {"seconds": 60}}],
               [{"from": "trigger", "to": "wait"}], id="w_stop")
    store.save(wf, keep_state=False)

    async def go():
        rid = engine.start(wf)
        assert engine.running_for("w_stop") == rid
        await asyncio.sleep(0.2)
        assert engine.stop(rid)
        await asyncio.wait_for(engine._RUNNING[rid]["task"], 5)
        return store.get_run("w_stop", rid)

    r = asyncio.run(go())
    assert r["status"] == "stopped" and r["nodes"]["wait"]["status"] == "stopped"
    assert engine.running_for("w_stop") is None


def test_timeout_is_an_error(monkeypatch):
    from app.llm import router

    async def slow(*a, **k):
        await asyncio.sleep(30)

    monkeypatch.setattr(router, "complete", slow)
    wf = wf_of([TRIG, {"id": "slow", "type": "ai", "timeout": 5, "params": {"prompt": "x", "model": "mock:m"}}],
               [{"from": "trigger", "to": "slow"}], id="w_timeout")
    wf["nodes"][1]["timeout"] = 0.3  # below the editor's minimum, only for the test
    store.save(wf, keep_state=False)
    r = asyncio.run(engine.run_now(wf))
    assert r["nodes"]["slow"]["status"] == "error" and "0.3" in r["nodes"]["slow"]["error"]


def test_engine_refuses_a_broken_graph():
    with pytest.raises(ValueError):
        engine.start(wf_of([{"id": "a", "type": "delay"}], []))


def test_tool_writes_stay_in_the_workflow_folder():
    wf = wf_of([TRIG, {"id": "w", "type": "tool", "params": {"tool": "write_file",
                                                             "args": {"path": "../../escape.txt", "content": "x"}}}],
               [{"from": "trigger", "to": "w"}], id="w_escape", permission_mode="ask")
    store.save(wf, keep_state=False)

    async def go():
        from app import approvals
        rid = engine.start(wf)
        task = engine._RUNNING[rid]["task"]
        for _ in range(50):  # a write outside the folder is refused or asks; nobody approves
            await asyncio.sleep(0.05)
            if task.done() or approvals.pending_for(f"wf-{rid}"):
                break
        engine.stop(rid)
        await asyncio.wait_for(task, 5)
        return store.get_run("w_escape", rid)

    r = asyncio.run(go())
    assert r["status"] in ("stopped", "error") and r["nodes"]["w"]["status"] in ("stopped", "error")
    assert not (store.FILES_DIR.parent.parent / "escape.txt").exists()


# ---------- schedules ----------
def test_cron_parse_and_next():
    f = schedule.parse_cron("*/15 9-17 * * mon-fri")
    assert f[0] == {0, 15, 30, 45} and f[1] == set(range(9, 18)) and f[4] == {1, 2, 3, 4, 5}
    sat = dt.datetime(2026, 12, 5, 10, 0)  # a Saturday
    nxt = dt.datetime.fromtimestamp(schedule.next_due({"kind": "cron", "cron": "0 9 * * 1"}, sat.timestamp()))
    assert (nxt.weekday(), nxt.hour, nxt.minute) == (0, 9, 0) and nxt.day == 7
    for bad in ("0 9 * *", "61 * * * *", "0 9 * * 8x", "5-1 * * * *"):
        with pytest.raises(ValueError):
            schedule.parse_cron(bad)


def test_daily_and_interval_next():
    base = dt.datetime(2026, 12, 5, 10, 0)  # Saturday 10:00
    d = dt.datetime.fromtimestamp(schedule.next_due({"kind": "daily", "time": "09:00"}, base.timestamp()))
    assert (d.day, d.hour) == (6, 9)
    weekdays = dt.datetime.fromtimestamp(schedule.next_due({"kind": "daily", "time": "09:00", "days": [1, 2, 3, 4, 5]},
                                                           base.timestamp()))
    assert weekdays.weekday() == 0 and weekdays.day == 7
    assert schedule.next_due({"kind": "interval", "minutes": 30}, 1000.0) == 1000.0 + 1800
    assert schedule.next_due({"kind": "manual"}, 1000.0) is None


def test_plan_runs_when_due_and_skips_missed_runs_unless_catch_up():
    wf = {"enabled": True, "nodes": [{"id": "trigger", "type": "trigger", "params": {"kind": "interval", "minutes": 10}}]}
    assert schedule.plan(wf, 5000.0) == (False, 5600.0)  # first sight: only planned
    assert schedule.plan({**wf, "next_at": 4990.0}, 5000.0)[0] is True  # due now
    missed = {**wf, "next_at": 1000.0}
    assert schedule.plan(missed, 5000.0, first=True)[0] is False  # app was closed: not run
    assert schedule.plan({**missed, "catch_up": True}, 5000.0, first=True)[0] is True
    assert schedule.timed(wf) and not schedule.timed({**wf, "enabled": False})


# ---------- templates and API ----------
def test_built_in_templates_are_valid_in_both_languages():
    for lang in ("tr", "en", "de", "ar"):
        for item in templates.listing(lang):
            wf = store.normalize({**templates.build(item["id"], lang), "id": "t"})
            assert nodes.check(wf) == [], (lang, item["id"], nodes.check(wf))
            assert all(n["pos"]["y"] > 0 for n in wf["nodes"])


def test_api_crud_run_and_history():
    c = TestClient(app)
    assert c.get("/api/workflows/node-types").json()["builtin"][0] == "trigger"
    assert len(c.get("/api/workflows/templates").json()["templates"]) == 8  # + three message templates (v1.4.6), two for social media (v1.8.1)
    w = c.post("/api/workflows", json={"name": "Mine"}).json()
    assert w["name"] == "Mine" and w["enabled"] is False and w["problems"] == []
    w["nodes"].append({"id": "n1", "type": "notify", "params": {"title": "hi {{trigger.kind}}"}, "pos": {"x": 1, "y": 2}})
    w["edges"].append({"from": "trigger", "to": "n1"})
    w2 = c.put(f"/api/workflows/{w['id']}", json=w).json()
    assert [n["id"] for n in w2["nodes"]] == ["trigger", "n1"]
    t = c.post("/api/workflows", json={"template": "uptime_check"}).json()
    assert t["enabled"] is False and len(t["nodes"]) == 4
    with TestClient(app) as live:  # the run needs the app's event loop alive
        rid = live.post(f"/api/workflows/{w['id']}/run").json()["run_id"]
        for _ in range(100):
            r = live.get(f"/api/workflows/{w['id']}/runs/{rid}").json()
            if r.get("status") != "running":
                break
            asyncio.run(asyncio.sleep(0.05))
        assert r["status"] == "ok" and r["nodes"]["n1"]["output"] == "hi manual"
        assert live.get(f"/api/workflows/{w['id']}/runs").json()["runs"][0]["id"] == rid
    assert c.get(f"/api/workflows/{w['id']}/file", params={"path": "../../x"}).status_code in (403, 404)
    assert c.delete(f"/api/workflows/{w['id']}").json()["ok"] is True
    assert c.get(f"/api/workflows/{w['id']}").status_code == 404


def test_put_enabling_a_timed_workflow_sets_next_at():
    c = TestClient(app)
    w = c.post("/api/workflows", json={"template": "weekly_report"}).json()
    w["enabled"] = True
    c.put(f"/api/workflows/{w['id']}", json=w)
    nxt = store.get(w["id"])["next_at"]
    assert nxt and dt.datetime.fromtimestamp(nxt).weekday() == 0
    w["enabled"] = False
    c.put(f"/api/workflows/{w['id']}", json=w)
    assert not store.get(w["id"]).get("next_at")
    c.delete(f"/api/workflows/{w['id']}")


def test_draft_from_a_sentence_repairs_once(monkeypatch):
    from app.llm import router
    answers = iter([
        '{"name": "x", "nodes": [{"id": "s", "type": "tool", "params": {"tool": "web_search"}}], "edges": []}',
        '```json\n{"name": "Haber", "nodes": [{"id": "trigger", "type": "trigger", "params": {"kind": "daily", '
        '"time": "08:30"}}, {"id": "s", "type": "tool", "params": {"tool": "web_search", "args": {"query": "haber"}}}, '
        '{"id": "n", "type": "notify", "params": {"title": "{{s.output}}"}}], "edges": [{"from": "trigger", "to": "s"}, '
        '{"from": "s", "to": "n"}]}\n```'])
    prompts = []

    async def fake(mid, messages, opts=None, cancel=None):
        prompts.append(messages[-1]["content"])
        return next(answers)

    monkeypatch.setattr(router, "complete", fake)
    r = TestClient(app).post("/api/workflows/draft", json={"text": "her sabah haberleri bildir", "model": "mock:m"}).json()
    wf = r["workflow"]
    assert wf["name"] == "Haber" and [n["id"] for n in wf["nodes"]] == ["trigger", "s", "n"]
    assert wf["nodes"][2]["pos"]["y"] > wf["nodes"][1]["pos"]["y"] > wf["nodes"][0]["pos"]["y"]
    assert "web_search" in prompts[0] and "exactly one trigger" in prompts[1].lower()
