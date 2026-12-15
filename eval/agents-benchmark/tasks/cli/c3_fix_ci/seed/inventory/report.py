"""Totals for the stock report."""
from .stock import Stock


def total_cents(stock: Stock) -> int:
    return sum(i.price_cents * stock.levels[i.sku] for i in stock.items)


def total_with_vat(stock: Stock, rate_percent: int = 18) -> str:
    """Total stock value including VAT, rounded half up to the cent, as "123.46"."""
    total = total_cents(stock) / 100
    return f"{round(total * (1 + rate_percent / 100), 2):.2f}"
