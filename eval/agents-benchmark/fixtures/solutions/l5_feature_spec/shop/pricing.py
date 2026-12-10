import datetime
from decimal import ROUND_HALF_UP, Decimal

from . import coupons

SHIPPING = Decimal("39.90")
FREE_SHIPPING_FROM = Decimal("500.00")


def money(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def quote(cart, coupon=None, today=None, commit=False):
    """Price breakdown of a cart: subtotal, discount, shipping, total."""
    today = today or datetime.date.today()
    subtotal = money(cart.subtotal())
    shipping = Decimal("0.00") if subtotal >= FREE_SHIPPING_FROM or subtotal == 0 else SHIPPING
    discount = Decimal("0.00")
    if coupon:
        code, c = coupons.find(coupon, subtotal, today)
        discount = money(subtotal * c.value / 100) if c.kind == "percent" else min(money(c.value), subtotal)
        if commit and c.single_use:
            coupons.mark_used(code)
    return {"subtotal": subtotal, "discount": discount, "shipping": shipping, "total": money(subtotal - discount + shipping)}
