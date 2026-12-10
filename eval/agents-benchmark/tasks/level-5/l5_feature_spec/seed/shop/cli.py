"""python -m shop.cli SKU[:QTY] ...   e.g.  python -m shop.cli TEA:2 CUP:6"""
import sys

from .cart import Cart
from .pricing import quote


def build(args):
    cart = Cart()
    for a in args:
        sku, _, qty = a.partition(":")
        cart.add(sku.upper(), int(qty or 1))
    return cart


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    q = quote(build(argv))
    for k in ("subtotal", "shipping", "total"):
        print(f"{k}: {q[k]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
