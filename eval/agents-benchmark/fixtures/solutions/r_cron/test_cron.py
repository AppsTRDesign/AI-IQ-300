from datetime import datetime

from cronexpr import next_run


def test_every_minute():
    assert next_run("* * * * *", datetime(2026, 1, 1, 0, 0)) == datetime(2026, 1, 1, 0, 1)
