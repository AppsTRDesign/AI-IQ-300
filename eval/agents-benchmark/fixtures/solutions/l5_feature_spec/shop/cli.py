"""python -m shop.cli SKU[:QTY] ... [--coupon CODE]"""
import argparse
import sys

from .cart import Cart
from .coupons import CouponError
from .pricing import quote


def build(args):
    cart = Cart()
    for a in args:
        sku, _, qty = a.partition(":")
        cart.add(sku.upper(), int(qty or 1))
    return cart


def main(argv=None):
    p = argparse.ArgumentParser(prog="shop.cli")
    p.add_argument("items", nargs="*")
    p.add_argument("--coupon")
    a = p.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        q = quote(build(a.items), coupon=a.coupon, commit=True)
    except CouponError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    keys = ("subtotal", "discount", "shipping", "total") if a.coupon else ("subtotal", "shipping", "total")
    for k in keys:
        print(f"{k}: {q[k]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
