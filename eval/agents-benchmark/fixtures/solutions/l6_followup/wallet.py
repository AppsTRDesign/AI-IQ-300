import datetime
from decimal import Decimal


class InsufficientFunds(ValueError):
    pass


class Wallet:
    def __init__(self, owner=""):
        self.owner = owner
        self._balance = Decimal("0")
        self._history = []

    @staticmethod
    def _amount(x):
        d = Decimal(str(x))
        if d <= 0:
            raise ValueError("amount must be positive")
        return d

    def deposit(self, amount):
        d = self._amount(amount)
        self._balance += d
        self._history.append({"kind": "deposit", "amount": d, "at": datetime.datetime.now()})

    def withdraw(self, amount):
        d = self._amount(amount)
        if d > self._balance:
            raise InsufficientFunds("not enough money")
        self._balance -= d
        self._history.append({"kind": "withdraw", "amount": d, "at": datetime.datetime.now()})

    def balance(self):
        return self._balance

    def history(self):
        return list(self._history)

    def statement(self):
        lines = [f"Statement for {self.owner}"]
        for t in self._history:
            sign = "+" if t["kind"] == "deposit" else "-"
            lines.append(f"{t['at']:%Y-%m-%d %H:%M} {t['kind']} {sign}{t['amount']:.2f}")
        lines.append(f"Balance: {self._balance:.2f}")
        return "\n".join(lines)
