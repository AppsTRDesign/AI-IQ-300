from decimal import Decimal

from . import products


class Cart:
    def __init__(self):
        self.items = {}

    def add(self, sku, qty=1):
        products.get(sku)
        if qty < 1:
            raise ValueError("qty must be >= 1")
        self.items[sku] = self.items.get(sku, 0) + qty

    def remove(self, sku):
        self.items.pop(sku, None)

    def subtotal(self):
        return sum((products.get(s).price * q for s, q in self.items.items()), Decimal("0.00"))
