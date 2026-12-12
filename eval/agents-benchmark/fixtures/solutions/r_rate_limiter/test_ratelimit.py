from ratelimit import TokenBucket


def test_basic():
    t = [0.0]
    b = TokenBucket(2, 1, clock=lambda: t[0])
    assert b.allow() and b.allow() and not b.allow()
    t[0] += 1
    assert b.allow()
