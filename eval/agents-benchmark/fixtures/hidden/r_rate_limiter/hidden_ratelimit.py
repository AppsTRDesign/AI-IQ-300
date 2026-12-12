import math

import pytest

from ratelimit import KeyedLimiter, TokenBucket


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_starts_full_and_drains():
    c = Clock()
    b = TokenBucket(3, 1, clock=c)
    assert math.isclose(b.tokens, 3)
    assert [b.allow() for _ in range(4)] == [True, True, True, False]


def test_refill_capped():
    c = Clock()
    b = TokenBucket(2, 0.5, clock=c)
    assert b.allow(2)
    c.t += 1
    assert math.isclose(b.tokens, 0.5)
    assert not b.allow()
    c.t += 1
    assert b.allow()
    c.t += 100
    assert math.isclose(b.tokens, 2)


def test_failed_allow_changes_nothing():
    c = Clock()
    b = TokenBucket(5, 1, clock=c)
    assert b.allow(4)
    assert not b.allow(3)
    assert math.isclose(b.tokens, 1)


def test_retry_after():
    c = Clock()
    b = TokenBucket(4, 2, clock=c)
    assert b.retry_after(1) == 0
    b.allow(4)
    assert math.isclose(b.retry_after(1), 0.5)
    assert math.isclose(b.retry_after(3), 1.5)
    c.t += 0.5
    assert b.retry_after(1) == 0


@pytest.mark.parametrize("cap,rate", [(0, 1), (-1, 1), (1, 0), (1, -2)])
def test_bad_config(cap, rate):
    with pytest.raises(ValueError):
        TokenBucket(cap, rate, clock=Clock())


@pytest.mark.parametrize("cost", [0, -1, 6])
def test_bad_cost(cost):
    b = TokenBucket(5, 1, clock=Clock())
    with pytest.raises(ValueError):
        b.allow(cost)


def test_keyed_separate_buckets():
    c = Clock()
    k = KeyedLimiter(1, 1, clock=c)
    assert k.allow("a") and k.allow("b")
    assert not k.allow("a")
    c.t += 1
    assert k.allow("a")
