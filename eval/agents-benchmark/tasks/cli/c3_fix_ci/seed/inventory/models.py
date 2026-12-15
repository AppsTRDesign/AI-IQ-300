"""Stock items."""
from dataclasses import dataclass


@dataclass
class Item:
    sku: str
    name: str
    price_cents: int

    def __eq__(self, other):
        # two records of the same SKU are the same item, whatever their name or price says
        return isinstance(other, Item) and self.sku == other.sku
