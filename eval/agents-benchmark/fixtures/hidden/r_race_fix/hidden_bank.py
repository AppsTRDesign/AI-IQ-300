import random
import threading

import pytest

from bank import Account, InsufficientFunds, transfer


def _run(threads):
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert not any(t.is_alive() for t in threads), "threads still running: deadlock"


def test_concurrent_deposits():
    a = Account("a", 0)
    _run([threading.Thread(target=lambda: [a.deposit(1) for _ in range(500)]) for _ in range(20)])
    assert a.balance == 10000


def test_concurrent_withdraws_never_negative():
    a = Account("a", 1000)
    fails = []

    def work():
        for _ in range(100):
            try:
                a.withdraw(1)
            except InsufficientFunds:
                fails.append(1)
    _run([threading.Thread(target=work) for _ in range(20)])
    assert a.balance == 0 and len(fails) == 1000


def test_opposite_transfers_keep_total_and_no_deadlock():
    accounts = [Account(str(i), 1000) for i in range(4)]

    def work(seed):
        rnd = random.Random(seed)
        for _ in range(400):
            s, t = rnd.sample(accounts, 2)
            try:
                transfer(s, t, rnd.randint(1, 50))
            except InsufficientFunds:
                pass
    _run([threading.Thread(target=work, args=(i,)) for i in range(16)])
    assert sum(a.balance for a in accounts) == 4000
    assert all(a.balance >= 0 for a in accounts)


def test_insufficient_transfer_changes_nothing():
    a, b = Account("a", 5), Account("b", 1)
    with pytest.raises(InsufficientFunds):
        transfer(a, b, 6)
    assert (a.balance, b.balance) == (5, 1)
