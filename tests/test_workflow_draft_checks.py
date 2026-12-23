"""Draft checks of Workflow Studio (2026-12-08): a drafted video flow read a JSON field its AI step never asked for,
used text-only AI steps for search and pictures and sent made-up argument values; the run then failed with only
"Give the text to read." These tests pin the checks that catch it before and during the run."""
import asyncio

from backend.app.workflows import api, engine, nodes, store, templates


def _wf(steps, edges=None):
    ids = [s["id"] for s in steps]
    return {"id": "t", "name": "t", "nodes": steps,
            "edges": edges if edges is not None else [{"from": a, "to": b} for a, b in zip(ids, ids[1:])]}


TRIG = {"id": "trigger", "type": "trigger", "params": {"kind": "manual"}}


def test_templates_pass_the_strict_check():
    for tid in templates.TEMPLATES:
        assert nodes.check(templates.build(tid, "tr"), strict=True) == [], tid


def test_unknown_step_and_json_of_text_step():
    wf = _wf([TRIG, {"id": "w", "type": "ai", "params": {"prompt": "write"}},
              {"id": "v", "type": "tool", "params": {"tool": "text_to_speech", "args": {"text": "{{w.json.say}} {{x.output}}"}}}])
    errs = " ".join(nodes.check(wf))
    assert "does not answer JSON" in errs and "names no step" in errs


def test_strict_json_field_must_be_in_prompt_and_run_before():
    ai = {"id": "gen", "type": "ai", "params": {"prompt": "Answer as JSON: {\"title\": \"...\"}", "json": True}}
    tts = {"id": "v", "type": "tool", "params": {"tool": "text_to_speech", "args": {"text": "{{gen.json.items.0.content}}"}}}
    errs = " ".join(nodes.check(_wf([TRIG, ai, tts]), strict=True))
    assert "never asks for it" in errs
    # the reference points at a step that is not on the way here
    errs = " ".join(nodes.check(_wf([TRIG, tts, ai], edges=[{"from": "trigger", "to": "v"}, {"from": "trigger", "to": "gen"}]), strict=True))
    assert "does not run before" in errs


def test_strict_argument_values():
    tts = {"id": "v", "type": "tool", "params": {"tool": "text_to_speech",
                                                  "args": {"text": "merhaba", "studio": "true", "rate": "fast", "colour": "x"}}}
    errs = " ".join(nodes.check(_wf([TRIG, tts]), strict=True))
    assert "studio='true' is not one of" in errs and "rate must be a number" in errs and "no argument 'colour'" in errs
    # the editor (not strict) still accepts it, so a saved workflow is not suddenly blocked by a name it never used
    assert nodes.check(_wf([TRIG, tts])) == []


def test_required_argument_missing():
    errs = nodes.check(_wf([TRIG, {"id": "v", "type": "tool", "params": {"tool": "text_to_speech", "args": {}}}]))
    assert any("is empty" in e for e in errs)  # the editor names the field as its form does


def test_empty_reference_names_the_cause(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "files_dir", lambda wid: tmp_path)
    monkeypatch.setattr(nodes, "ui_lang", lambda: "en")  # run errors follow the app's language (v1.4.6)
    ai = {"id": "gen", "type": "ai", "params": {"prompt": "Answer as JSON: {\"title\": \"...\"}", "json": True}}
    tts = {"id": "voice", "type": "tool", "params": {"tool": "text_to_speech", "args": {"text": "{{gen.json.narration}}"}}}
    wf = _wf([TRIG, ai, tts])
    wf["permission_mode"] = "full"
    from backend.app.llm import router

    async def pick(need, size, **kw):
        return "fake:model", "test"

    async def complete(mid, messages, opts, cancel=None):
        return '{"title": "x"}'
    monkeypatch.setattr(router, "pick", pick)
    monkeypatch.setattr(router, "complete", complete)
    run = asyncio.run(engine.run_now(wf))
    err = run["nodes"]["voice"]["error"]
    assert "{{gen.json.narration}}" in err and "came out empty" in err and "Give the text" not in err


def test_draft_prompt_lists_choices_and_rules():
    lines = api._tool_lines()
    assert "studio (natural|podcast|broadcast|video|warm|none)" in lines
    assert "text*" in lines
    assert "only WRITES text" in api.DRAFT_PROMPT and "edit_video" in api.DRAFT_PROMPT
