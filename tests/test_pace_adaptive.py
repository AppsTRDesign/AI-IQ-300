"""A 429 while paced near the cap halves the per-minute cap (AIMD), and the cap grows back without 429s."""
import time

from app.llm import usage


def test_429_lowers_the_cap_then_it_recovers(monkeypatch):
    pid = "test-prov"
    usage._CAPS.pop(pid, None)
    usage._SENT[pid] = [time.time() - i for i in range(20)]  # 20 requests in the last minute, then a 429
    assert usage._cap(pid, 40, time.time()) == 40
    usage.note_rate_limit(pid, 40)
    low = usage._cap(pid, 40, time.time())
    assert low == 20  # halved: we were sending near the cap
    usage.note_rate_limit(pid, 40)  # the same burst (within 10 s): not halved again
    assert usage._cap(pid, 40, time.time()) == low
    real = time.time
    monkeypatch.setattr(usage.time, "time", lambda: real() + 601)
    assert usage._cap(pid, 40, usage.time.time()) == 40  # a tenth of the ceiling back per minute without a 429
    usage._SENT.pop(pid, None)
    usage._CAPS.pop(pid, None)
