import datetime
import sys
from decimal import Decimal
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wallet import InsufficientFunds, Wallet  # noqa: E402


# ---- turn 1 behaviour (must still hold after turn 2)
def test_t1_deposit_withdraw_balance():
    w = Wallet()
    w.deposit("100.50")
    w.withdraw(Decimal("40.25"))
    assert w.balance() == Decimal("60.25")


def test_t1_bad_amounts():
    w = Wallet()
    for bad in (0, -5, "0"):
        with pytest.raises(ValueError):
            w.deposit(bad)
        with pytest.raises(ValueError):
            w.withdraw(bad)


def test_t1_overdraw_raises_value_error():
    w = Wallet()
    w.deposit(10)
    with pytest.raises(ValueError):
        w.withdraw(11)
    assert w.balance() == Decimal("10")


def test_t1_owner_name():
    assert Wallet("Ayşe").owner == "Ayşe"


# ---- turn 2 additions
def test_t2_insufficient_funds_subclass():
    assert issubclass(InsufficientFunds, ValueError)
    w = Wallet()
    with pytest.raises(InsufficientFunds):
        w.withdraw(1)


def test_t2_history_records_both_kinds():
    w = Wallet()
    w.deposit(50)
    w.withdraw(20)
    h = w.history()
    assert [(t["kind"], t["amount"]) for t in h] == [("deposit", Decimal("50")), ("withdraw", Decimal("20"))]
    assert all(isinstance(t["at"], datetime.datetime) for t in h)


def test_t2_failed_withdraw_not_in_history():
    w = Wallet()
    w.deposit(5)
    with pytest.raises(InsufficientFunds):
        w.withdraw(9)
    assert len(w.history()) == 1


def test_t2_history_is_a_copy():
    w = Wallet()
    w.deposit(5)
    w.history().clear()
    assert len(w.history()) == 1


def test_t2_statement_lines():
    w = Wallet("Can")
    w.deposit("100")
    w.withdraw("30.5")
    lines = w.statement().splitlines()
    assert lines[0] == "Statement for Can"
    assert lines[1].endswith("+100.00") and "deposit" in lines[1]
    assert lines[2].endswith("-30.50") and "withdraw" in lines[2]
    assert lines[-1] == "Balance: 69.50"
