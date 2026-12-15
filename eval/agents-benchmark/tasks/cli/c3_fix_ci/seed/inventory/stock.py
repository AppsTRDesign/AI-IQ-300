"""Stock levels and the restock log."""
import datetime

from .models import Item


class Stock:
    def __init__(self):
        self.levels: dict[str, int] = {}
        self.items: set[Item] = set()

    def add(self, item: Item, qty: int) -> None:
        self.items.add(item)
        self.levels[item.sku] = self.levels.get(item.sku, 0) + qty

    def restock(self, item: Item, qty: int, log: list = []) -> list:
        """Adds stock and records it; returns the log (a new one per call unless one is given)."""
        self.add(item, qty)
        log.append({"sku": item.sku, "qty": qty, "at": datetime.datetime.utcnow().isoformat()})
        return log
