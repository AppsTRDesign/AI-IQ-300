# Coupons (SPEC)

Add coupon codes to the shop. Everything below is required.

1. `shop/coupons.py` defines the coupons as data: `COUPONS = {code: Coupon(...)}` with at least the coupons of the
   table below. A `Coupon` has `kind` ("percent" or "fixed"), `value` (Decimal), `min_subtotal` (Decimal, default 0),
   `expires` (`datetime.date` or None) and `single_use` (bool, default False).

   | code      | kind    | value  | min_subtotal | expires    | single_use |
   |-----------|---------|--------|--------------|------------|------------|
   | CAY10     | percent | 10     | 0            | None       | no         |
   | HOSGELDIN | fixed   | 50.00  | 200.00       | None       | yes        |
   | KIS2025   | percent | 20     | 0            | 2025-12-31 | no         |

2. `quote(cart, coupon=None, today=None)` in `shop/pricing.py` accepts a coupon code (case-insensitive, spaces around
   ignored). `today` defaults to `datetime.date.today()`. The result gets a `"discount"` key (Decimal, `0.00` without
   a coupon) and `total = subtotal - discount + shipping`.
3. A percent coupon takes that percent of the subtotal, rounded half-up to 0.01. A fixed coupon takes its value but
   never more than the subtotal (the discount never makes the subtotal negative).
4. Shipping is decided on the subtotal BEFORE the discount (a 520.00 cart with CAY10 still ships free).
5. Errors raise `shop.coupons.CouponError` (a subclass of `ValueError`) with these exact messages:
   unknown code -> `"unknown coupon"`, below the minimum -> `"minimum not reached"`, expired (today after `expires`)
   -> `"coupon expired"`, single-use code used twice -> `"coupon already used"`.
6. Single-use codes are remembered in a JSON file `used_coupons.json` in the current working folder (a list of codes).
   Using one in `quote` marks it as used only when `quote(..., commit=True)` is called; a plain quote does not use it.
7. Only one coupon per quote.
8. The CLI takes `--coupon CODE`: `python -m shop.cli TEA:2 --coupon cay10` prints a `discount:` line between
   `subtotal:` and `shipping:`. A coupon error prints `error: <message>` to stderr and exits with code 1.
   The CLI commits (single-use codes are used up by the CLI).
9. README.md gets a "Coupons" section that lists the three codes.
