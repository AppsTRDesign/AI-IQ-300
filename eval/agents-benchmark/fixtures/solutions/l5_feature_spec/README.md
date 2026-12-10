# Çay shop

A tiny shop: a catalogue (`shop/products.py`), a cart (`shop/cart.py`), pricing with shipping (`shop/pricing.py`)
and a command line (`python -m shop.cli TEA:2 CUP:6`).

Run the tests with `python -m pytest`.

## Coupons

`python -m shop.cli TEA:2 --coupon CAY10`

- CAY10: 10% off
- HOSGELDIN: 50.00 off from 200.00, single use
- KIS2025: 20% off until 2025-12-31
