import importlib.util
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import dedupe  # noqa: E402

_spec = importlib.util.spec_from_file_location("ref_dedupe", HERE / "_ref_dedupe.py")
ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ref)


def data(n, seed=1):
    rnd = random.Random(seed)
    names = ["ayse", "can", "elif", "deniz", "ali", "zeynep"]
    out = []
    for i in range(1, n + 1):
        u = rnd.randint(0, n // 3)
        email = f"user{u}@example.com"
        if rnd.random() < 0.3:
            email = "  " + email.upper() + " "
        out.append({"id": i, "email": email, "name": rnd.choice(names), "spent": round(rnd.uniform(0, 500), 2)})
    return out


def test_same_results_small():
    d = data(3000, 2)
    assert dedupe.find_duplicates(d) == ref.find_duplicates(d)
    assert dedupe.top_spenders(d, 25) == ref.top_spenders(d, 25)
    assert dedupe.merge(d) == ref.merge(d)


def test_ties_and_edges():
    d = [{"id": 3, "email": "a@x", "name": "n", "spent": 5.0}, {"id": 1, "email": "b@x", "name": "n", "spent": 5.0},
         {"id": 2, "email": " A@X ", "name": "m", "spent": 1.0}]
    assert dedupe.top_spenders(d, 2) == ref.top_spenders(d, 2)
    assert dedupe.top_spenders(d, 10) == ref.top_spenders(d, 10)
    assert dedupe.top_spenders([], 3) == []
    assert dedupe.find_duplicates(d) == [["a@x", [3, 2]]]
    assert dedupe.merge(d) == ref.merge(d)


def test_input_not_mutated():
    d = data(500, 3)
    before = [dict(r) for r in d]
    dedupe.find_duplicates(d)
    dedupe.top_spenders(d, 10)
    dedupe.merge(d)
    assert d == before


TIMING = """
import sys, time
sys.path.insert(0, {here!r})
import dedupe, hidden_test_perf as h
d = h.data(200_000, 4)
t = time.perf_counter()
dedupe.find_duplicates(d)
dedupe.top_spenders(d, 100)
dedupe.merge(d)
print(time.perf_counter() - t)
"""


def test_fast_on_200k():
    import subprocess
    try:
        r = subprocess.run([sys.executable, "-c", TIMING.format(here=str(HERE))], capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        raise AssertionError("still slower than 30 s on 200k records") from None
    assert r.returncode == 0, r.stderr[-300:]
    assert float(r.stdout.strip().splitlines()[-1]) < 3.0
