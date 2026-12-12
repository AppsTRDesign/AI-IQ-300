"""A tiny in-memory bank (thread-safe)."""
import itertools
import threading
import time


class InsufficientFunds(Exception):
    pass


_order = itertools.count()


class Account:
    def __init__(self, name, balance=0):
        self.name = name
        self.balance = balance
        self.lock = threading.RLock()
        self._rank = next(_order)

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        with self.lock:
            current = self.balance
            time.sleep(0)
            self.balance = current + amount

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        with self.lock:
            current = self.balance
            time.sleep(0)
            if current < amount:
                raise InsufficientFunds(f"{self.name} has {current}, needs {amount}")
            self.balance = current - amount


def transfer(source, target, amount):
    """Moves amount from source to target; InsufficientFunds leaves both unchanged."""
    first, second = sorted((source, target), key=lambda a: a._rank)  # one global lock order: no deadlock
    with first.lock, second.lock:
        source.withdraw(amount)
        time.sleep(0)
        target.deposit(amount)
