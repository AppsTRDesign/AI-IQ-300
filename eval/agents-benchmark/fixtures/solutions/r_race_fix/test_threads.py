import threading

from bank import Account


def test_parallel_deposits():
    a = Account("a")
    ts = [threading.Thread(target=lambda: [a.deposit(1) for _ in range(200)]) for _ in range(10)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert a.balance == 2000
