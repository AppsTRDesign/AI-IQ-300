import pytest

from bank import Account, InsufficientFunds, transfer


def test_deposit_withdraw():
    a = Account("a", 10)
    a.deposit(5)
    a.withdraw(3)
    assert a.balance == 12


def test_transfer_and_insufficient():
    a, b = Account("a", 10), Account("b", 0)
    transfer(a, b, 4)
    assert (a.balance, b.balance) == (6, 4)
    with pytest.raises(InsufficientFunds):
        transfer(b, a, 5)
    assert (a.balance, b.balance) == (6, 4)


def test_bad_amount():
    with pytest.raises(ValueError):
        Account("a").deposit(0)
