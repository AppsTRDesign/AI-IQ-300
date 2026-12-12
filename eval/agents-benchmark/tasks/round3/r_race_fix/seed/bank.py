"""A tiny in-memory bank."""
import time


class InsufficientFunds(Exception):
    pass


class Account:
    def __init__(self, name, balance=0):
        self.name = name
        self.balance = balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        current = self.balance
        time.sleep(0)  # give other threads a chance (simulates I/O)
        self.balance = current + amount

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        current = self.balance
        time.sleep(0)
        if current < amount:
            raise InsufficientFunds(f"{self.name} has {current}, needs {amount}")
        self.balance = current - amount


def transfer(source, target, amount):
    """Moves amount from source to target; InsufficientFunds leaves both unchanged."""
    source.withdraw(amount)
    time.sleep(0)
    target.deposit(amount)
