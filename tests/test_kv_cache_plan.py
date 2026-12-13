"""KV cache plan (docs/KV_ONBELLEK_PLANI_2026-12-10.md): the prompt start a local server can reuse between tasks."""
import time
import uuid

from app import db
from app.agents import cachediag
from app.agents.history import _history, history_step
from app.agents.prompting import TASK_SPLIT_MARK, split_prompt, with_task_context
from app.llm import providers


# --- 1.1 / 1.2: chat-wide system text vs task context ---------------------------------------------------------------

def test_split_prompt_cuts_at_the_mark():
    text = "identity\n\nrules\n\n" + TASK_SPLIT_MARK + "\n\n# Environment\ndate 2026-12-10 14:00"
    static, task = split_prompt(text, True)
    assert static == "identity\n\nrules"
    assert task == "# Environment\ndate 2026-12-10 14:00"
    whole, none = split_prompt(text, False)
    assert TASK_SPLIT_MARK not in whole and none == ""
    assert whole == "identity\n\nrules\n\n# Environment\ndate 2026-12-10 14:00"
    assert split_prompt("no mark here", True) == ("no mark here", "")


def test_task_context_goes_in_front_of_the_request_only_in_the_copy():
    hist = [{"role": "user", "content": "old"}, {"role": "assistant", "content": "answer"}]
    req = {"role": "user", "content": "build x"}
    msgs = hist + [req, {"role": "assistant", "content": "", "tool_calls": []}, {"role": "tool", "content": "ok"}]
    out = with_task_context(msgs, req, 3, "clock 14:00")
    assert out[:2] == hist  # the earlier conversation keeps its bytes: the cached prefix
    assert out[2]["content"].endswith("build x") and "clock 14:00" in out[2]["content"]
    assert out[3:] == msgs[3:]
    assert req["content"] == "build x"  # the stored request is untouched
    assert with_task_context(msgs, req, 3, "") is msgs


def test_task_context_found_by_index_when_the_object_was_replaced():
    msgs = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}, {"role": "user", "content": "req"}]
    out = with_task_context(msgs, {"role": "user", "content": "req"}, 3, "ctx")
    assert out[2]["content"].startswith("[Context for this request") and out[2]["content"].endswith("req")


def test_system_prompt_static_part_does_not_carry_the_clock(monkeypatch):
    from app.agents import prompting
    monkeypatch.setattr(prompting, "_task_clock", lambda sid: "2026-12-10 14:00 (Thursday)")
    text, _ = prompting._system_prompt("assistant", None, "abcdef123456", None, [], "PLAN X", False, "m", "tr",
                                       tools={"read_file", "write_file", "run"}, lean=True, request="hi")
    static, task = split_prompt(text, True)
    assert "2026-12-10" not in static and "2026-12-10" in task
    assert "PLAN X" not in static and "PLAN X" in task
    monkeypatch.setattr(prompting, "_task_clock", lambda sid: "2026-12-10 15:30 (Thursday)")
    text2, _ = prompting._system_prompt("assistant", None, "abcdef123456", None, [], "PLAN Y", False, "m", "tr",
                                        tools={"read_file", "write_file", "run"}, lean=True, request="other")
    assert split_prompt(text2, True)[0] == static  # another task, another hour: the same chat-wide bytes


def test_think_switch_is_learned_once_per_model(monkeypatch, tmp_path):
    # B8: the first reasoning on -> off switch is measured against the next turn that stays off
    from app.agents import learning
    monkeypatch.setattr(learning, "_THINK_FILE", tmp_path / "think_switch.json")
    monkeypatch.setattr(learning, "THINK_SWITCH", {})
    t = lambda off, ms, m="ollama:a": {"model": m, "think_off": off, "prefill_ms": ms, "in_tokens": 4000}  # noqa: E731
    assert learning.learn_think_switch("ollama:a", [t(False, 30000), t(True, 21600)]) is None  # no turn after it yet
    assert learning.learn_think_switch("ollama:a", [t(False, 30000), t(True, 21600), t(True, 2100)]) is True
    assert learning.think_switch_breaks_cache("ollama:a")
    assert learning.learn_think_switch("ollama:a", [t(False, 1), t(True, 1), t(True, 1)]) is None  # once per model
    b = "ollama:b"
    assert learning.learn_think_switch(b, [t(False, 30000, b), t(True, 1100, b), t(True, 900, b)]) is False
    assert not learning.think_switch_breaks_cache(b)
    saved = __import__("json").loads((tmp_path / "think_switch.json").read_text(encoding="utf-8"))
    # the decision is kept per model build and window (FINDINGS2 L1): "model|identity|ctx"
    assert saved[learning.think_key("ollama:a")]["breaks"] is True and saved[learning.think_key(b)]["breaks"] is False


def test_memory_notes_stay_in_the_task_context(monkeypatch):
    from app.agents import prompting
    from app import memory
    monkeypatch.setattr(memory, "prompt_block", lambda *a, **k: "# Memory\nnote one")
    monkeypatch.setattr(memory, "all_notes", lambda: ["x"])
    text, _ = prompting._system_prompt("assistant", None, "abcdef123456", None, [], None, False, "m", "tr",
                                       tools={"read_file", "run"}, lean=True, request="hi")
    static, task = split_prompt(text, True)
    assert "note one" in task and "note one" not in static


def test_chat_stable_sections_move_to_the_system_message_only_when_split(monkeypatch):
    # B3: this computer, the user's rules and the environment (without its clock) stay in the system message
    from app.agents import prompting
    monkeypatch.setattr(prompting, "_task_clock", lambda sid: "2026-12-10 14:00 (Thursday)")
    monkeypatch.setattr(prompting, "load_settings", lambda: {"rules": "Always sign with -- X\n\nSecond paragraph"})
    text, _ = prompting._system_prompt("assistant", None, "abcdef123456", None, [], None, False, "m", "tr",
                                       tools={"read_file", "write_file", "run"}, lean=True, request="hi")
    static, task = split_prompt(text, True)
    assert "# This computer" in static and "Always sign with -- X\n\nSecond paragraph" in static
    assert "# Environment" in static and "2026-12-10" not in static
    # F4-11: the clock is the last part of the task context (it changes every minute), the tool versions and the
    # chat's working directory are task context (they made the chat-wide part differ between tasks and chats)
    assert "\n# Date\n2026-12-10 14:00" in task and task.rstrip().endswith("never guess another year")
    assert "# This computer" not in task and "Working directory:" in task and "Working directory:" not in static
    assert not any(ch in static + task for ch in "\x1c\x1d\x1e")
    whole, none = split_prompt(text, False)  # off / cloud: the old prompt, every section where it was
    assert none == "" and not any(ch in whole for ch in "\x1c\x1d\x1e")
    assert whole.index("Date: 2026-12-10 14:00") < whole.index("# This computer") < whole.index("Always sign")


# --- 1.5: why the previous prefix could not be reused ----------------------------------------------------------------

def test_cachediag_reasons():
    sid = "diag-" + uuid.uuid4().hex
    h1 = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]
    assert cachediag.compare(sid, "m", "SYS", ["t1"], h1)["reason"] == "first"
    h2 = h1 + [{"role": "user", "content": "c"}, {"role": "assistant", "content": "d"}]
    assert cachediag.compare(sid, "m", "SYS", ["t1"], h2) == {"reason": "ok", "reuse": 2}
    assert cachediag.compare(sid, "m", "SYS", ["t1"], h2[2:])["reason"] == "history"  # window moved
    assert cachediag.compare(sid, "m", "SYS2", ["t1"], h2)["reason"] == "system"
    assert cachediag.compare(sid, "m", "SYS2", ["t1", "t2"], h2)["reason"] == "tools"
    assert cachediag.compare(sid, "other", "SYS2", ["t1", "t2"], h2)["reason"] == "model"


# --- 1.6: the history window moves in steps --------------------------------------------------------------------------

def _chat(n_pairs: int) -> str:
    sid = "kv-" + uuid.uuid4().hex
    db.execute("INSERT INTO sessions (id, title, created, updated) VALUES (?,?,?,?)", (sid, "t", time.time(), time.time()))
    for i in range(n_pairs):
        db.execute("INSERT INTO messages(session_id, role, content, meta, created) VALUES(?,?,?,?,?)",
                   (sid, "user", f"q{i}", None, time.time()))
        db.execute("INSERT INTO messages(session_id, role, content, meta, created) VALUES(?,?,?,?,?)",
                   (sid, "assistant", f"a{i}", None, time.time()))
    return sid


def _add_pair(sid, i):
    for role, c in (("user", f"q{i}"), ("assistant", f"a{i}")):
        db.execute("INSERT INTO messages(session_id, role, content, meta, created) VALUES(?,?,?,?,?)",
                   (sid, role, c, None, time.time()))


def test_history_window_start_stays_for_several_tasks():
    assert history_step(12) == 6 and history_step(30) == 14
    sid = _chat(6)  # 12 messages: the whole chat fits
    starts = []
    for i in range(6, 13):
        h = _history(sid, None, 12, stepped=True)
        real = [m for m in h if m["content"][:1] in "qa" and m["content"][1:].isdigit()]  # not the digest pair
        starts.append(real[0]["content"])
        assert 12 <= len(real) <= 12 + history_step(12) - 1
        assert real[0]["role"] == "user"
        _add_pair(sid, i)
    # a task-by-task window moved its start at every task; the stepped one moves it every step/2 = 3 tasks
    moves = sum(a != b for a, b in zip(starts, starts[1:]))
    assert moves <= 2, starts


def test_a_local_history_repeats_the_request_as_it_was_sent():
    # B12: the next task's history starts with the bytes the model read, so a local server reuses them
    from app.agents.history import save_sent_request
    sid = _chat(2)
    first = db.query("SELECT id FROM messages WHERE session_id=? AND role='user' ORDER BY id", (sid,))[0]["id"]
    out = [{"role": "system", "content": "s"}, {"role": "user", "content": "[Context]\nctx\n\nq0\n\nreminder"}]
    save_sent_request(first, out[1:], 1)  # the outgoing list without the system message; the request at index 0
    local = _history(sid, None, 12, stepped=True)
    cloud = _history(sid, None, 12)
    assert local[0]["content"] == "[Context]\nctx\n\nq0\n\nreminder" and local[1]["content"] == "a0"
    assert cloud[0]["content"] == "q0"
    # Ollama with a hybrid model cannot go back there: the plain request (shorter) is cheaper
    assert _history(sid, None, 12, stepped=True, sent=False)[0]["content"] == "q0"
    save_sent_request(first, [{"role": "assistant", "content": "x"}], 1)  # not a request: nothing changes
    assert _history(sid, None, 12, stepped=True)[0]["content"].startswith("[Context]")


def test_cloud_history_window_is_unchanged():
    sid = _chat(10)  # 20 messages, window 12: exactly the last 12, as before the plan
    h = _history(sid, None, 12)
    real = [m for m in h if m["content"][:1] in "qa" and m["content"][1:].isdigit()]
    assert len(real) == 12 and real[0]["content"] == "q4"


# --- 1.3: keep-alive ------------------------------------------------------------------------------------------------

def test_keep_alive_is_30_minutes_unless_memory_is_short(monkeypatch):
    import psutil

    class VM:
        total, available = 32 * 2 ** 30, 9 * 2 ** 30
    monkeypatch.setattr(psutil, "virtual_memory", lambda: VM)
    assert providers.keep_alive() == "30m"
    VM.available = 1 * 2 ** 30
    assert providers.keep_alive() == "10m"
