import datetime

from legacy import Registry, build_info, parse_version, run_jobs, stamp


def test_registry():
    r = Registry(b=2, a=1)
    assert list(r) == ["a", "b"] and r["b"] == 2 and len(r) == 2
    assert dict(r.items()) == {"a": 1, "b": 2}


def test_versions():
    assert parse_version("1.10.2") == (1, 10, 2)
    assert parse_version("1.10") > parse_version("1.9")


def test_stamp():
    assert stamp(datetime.datetime(2026, 5, 6, 7, 8, 9)) == "2026-05-06T07:08:09Z"
    assert stamp().endswith("Z") and len(stamp()) == 20


def test_build_info():
    assert build_info("x", "3.1") == {"name": "x", "version": (3, 1), "built": "2026-01-02T03:04:05Z"}


def test_jobs():
    assert run_jobs([1, 2, 3]) == [1, 4, 9]
