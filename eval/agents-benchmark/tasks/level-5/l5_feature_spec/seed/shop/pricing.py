from decimal import ROUND_HALF_UP, Decimal

SHIPPING = Decimal("39.90")
FREE_SHIPPING_FROM = Decimal("500.00")


def money(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def quote(cart):
    """Price breakdown of a cart: subtotal, shipping, total."""
    subtotal = money(cart.subtotal())
    shipping = Decimal("0.00") if subtotal >= FREE_SHIPPING_FROM or subtotal == 0 else SHIPPING
    return {"subtotal": subtotal, "shipping": shipping, "total": money(subtotal + shipping)}
