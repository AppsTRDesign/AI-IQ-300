"""Invoice rules (from the accountant):

1. subtotal = sum of the lines
2. discount = percent of the subtotal
3. tax is charged on the amount AFTER the discount
4. total = subtotal - discount + tax
5. an empty cart gives an invoice with every amount 0.00 (it must not crash)
"""
from .discounts import discount_amount
from .money import to_money
from .tax import tax_amount


def make_invoice(cart, country="TR", discount_percent=0):
    subtotal = cart.subtotal()
    discount = discount_amount(subtotal, discount_percent)
    tax = tax_amount(subtotal - discount, country)
    total = subtotal - discount + tax
    per_item = total / len(cart.lines) if cart.lines else to_money(0)
    return {"subtotal": subtotal, "discount": discount, "tax": tax, "total": to_money(total),
            "per_item": to_money(per_item)}
