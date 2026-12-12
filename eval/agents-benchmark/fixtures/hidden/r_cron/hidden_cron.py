from datetime import datetime as D

import pytest

from cronexpr import next_run


CASES = [
    ("* * * * *", D(2026, 12, 12, 10, 7, 30), D(2026, 12, 12, 10, 8)),
    ("*/15 * * * *", D(2026, 12, 12, 10, 7), D(2026, 12, 12, 10, 15)),
    ("*/15 * * * *", D(2026, 12, 12, 10, 45), D(2026, 12, 12, 11, 0)),
    ("0 9-17 * * MON-FRI", D(2026, 12, 12, 10, 7), D(2026, 12, 14, 9, 0)),        # Saturday -> Monday
    ("30 2 1 * *", D(2026, 12, 12, 0, 0), D(2027, 1, 1, 2, 30)),
    ("0 0 29 2 *", D(2026, 3, 1), D(2028, 2, 29, 0, 0)),                          # leap day
    ("0 12 * JAN,jul *", D(2026, 2, 1), D(2026, 7, 1, 12, 0)),
    ("5 4 * * 0", D(2026, 12, 12, 10, 0), D(2026, 12, 13, 4, 5)),                  # Sunday as 0
    ("5 4 * * 7", D(2026, 12, 12, 10, 0), D(2026, 12, 13, 4, 5)),                  # Sunday as 7
    ("0 0 13 * FRI", D(2026, 12, 1), D(2026, 12, 4, 0, 0)),                        # day-of-month OR day-of-week
    ("10-20/5 8 * * *", D(2026, 12, 12, 8, 10), D(2026, 12, 12, 8, 15)),
    ("0 0 31 * *", D(2026, 4, 1), D(2026, 5, 31, 0, 0)),
    ("59 23 31 12 *", D(2026, 12, 31, 23, 59), D(2027, 12, 31, 23, 59)),
]
BAD = ["* * * *", "* * * * * *", "60 * * * *", "* 24 * * *", "* * 0 * *", "* * * 13 *", "* * * * 8", "*/0 * * * *",
       "5-2 * * * *", "a * * * *", "1,,2 * * * *", "* * * FOO *"]


# ids without spaces: one result line per case in the report
@pytest.mark.parametrize("expr,after,want", CASES, ids=[f"case{i:02d}" for i in range(len(CASES))])
def test_next_run(expr, after, want):
    assert next_run(expr, after) == want


@pytest.mark.parametrize("expr", BAD, ids=[f"bad{i:02d}" for i in range(len(BAD))])
def test_invalid(expr):
    with pytest.raises(ValueError):
        next_run(expr, D(2026, 1, 1))
