from .money import to_money


class Cart:
    def __init__(self):
        self.lines = []

    def add(self, sku, unit_price, qty=1):
        if qty < 1:
            raise ValueError("qty must be >= 1")
        self.lines.append({"sku": sku, "unit_price": to_money(unit_price), "qty": qty})

    def subtotal(self):
        return sum((ln["unit_price"] * ln["qty"] for ln in self.lines), to_money(0))

    def is_empty(self):
        return not self.lines
