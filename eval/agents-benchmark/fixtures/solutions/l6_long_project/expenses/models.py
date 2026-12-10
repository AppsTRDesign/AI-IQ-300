import datetime
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Expense:
    id: int
    date: datetime.date
    amount: Decimal
    category: str
    note: str = ""

    def __post_init__(self):
        self.amount = Decimal(str(self.amount))
        if self.amount <= 0:
            raise ValueError("amount must be > 0")
        self.category = self.category.lower()
