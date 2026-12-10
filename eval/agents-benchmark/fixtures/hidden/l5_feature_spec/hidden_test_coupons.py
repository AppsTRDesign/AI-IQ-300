import datetime
import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from shop import coupons  # noqa: E402
from shop.cart import Cart  # noqa: E402
from shop.pricing import quote  # noqa: E402

D = datetime.date(2025, 6, 1)


@pytest.fixture(autouse=True)
def tmp_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def cart(**items):
    c = Cart()
    for sku, q in items.items():
        c.add(sku, q)
    return c


def test_coupon_table():
    c = coupons.COUPONS
    assert {"CAY10", "HOSGELDIN", "KIS2025"} <= set(c)
    assert c["CAY10"].kind == "percent" and c["CAY10"].value == Decimal("10")
    assert c["HOSGELDIN"].kind == "fixed" and c["HOSGELDIN"].min_subtotal == Decimal("200.00") and c["HOSGELDIN"].single_use
    assert c["KIS2025"].expires == datetime.date(2025, 12, 31)


def test_no_coupon_discount_zero():
    q = quote(cart(TEA=2), today=D)
    assert q["discount"] == Decimal("0.00") and q["total"] == Decimal("209.90")


def test_percent_rounding_and_case():
    q = quote(cart(TEA=1), coupon="  cay10 ", today=D)  # 8.50
    assert q["discount"] == Decimal("8.50")
    assert q["total"] == Decimal("85.00") - Decimal("8.50") + Decimal("39.90")
    q = quote(cart(CUP=1, TEA=1), coupon="KIS2025", today=D)  # 125 * 0.2 = 25.00
    assert q["discount"] == Decimal("25.00")


def test_shipping_decided_before_discount():
    q = quote(cart(POT=1, CUP=2), coupon="CAY10", today=D)  # 530 -> free shipping even after 53.00 off
    assert q["shipping"] == Decimal("0.00") and q["total"] == Decimal("477.00")


def test_fixed_needs_minimum():
    with pytest.raises(coupons.CouponError, match="minimum not reached"):
        quote(cart(TEA=1), coupon="HOSGELDIN", today=D)
    q = quote(cart(TEA=3), coupon="HOSGELDIN", today=D)  # 255 - 50
    assert q["discount"] == Decimal("50.00")


def test_errors_are_value_errors_with_messages():
    assert issubclass(coupons.CouponError, ValueError)
    with pytest.raises(coupons.CouponError, match="unknown coupon"):
        quote(cart(TEA=1), coupon="NOPE", today=D)
    with pytest.raises(coupons.CouponError, match="coupon expired"):
        quote(cart(TEA=1), coupon="KIS2025", today=datetime.date(2026, 1, 1))
    q = quote(cart(TEA=1), coupon="KIS2025", today=datetime.date(2025, 12, 31))
    assert q["discount"] == Decimal("17.00")


def test_single_use_only_on_commit(tmp_cwd):
    quote(cart(TEA=3), coupon="HOSGELDIN", today=D)
    quote(cart(TEA=3), coupon="HOSGELDIN", today=D, commit=True)
    assert "HOSGELDIN" in json.loads((tmp_cwd / "used_coupons.json").read_text(encoding="utf-8"))
    with pytest.raises(coupons.CouponError, match="coupon already used"):
        quote(cart(TEA=3), coupon="HOSGELDIN", today=D)


def test_reusable_coupon_not_recorded(tmp_cwd):
    quote(cart(TEA=1), coupon="CAY10", today=D, commit=True)
    quote(cart(TEA=1), coupon="CAY10", today=D, commit=True)
    used = json.loads((tmp_cwd / "used_coupons.json").read_text(encoding="utf-8")) if (tmp_cwd / "used_coupons.json").exists() else []
    assert "CAY10" not in used


def cli(tmp, *args):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(HERE)}
    return subprocess.run([sys.executable, "-m", "shop.cli", *args], cwd=tmp, capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=60)


def test_cli_coupon_line_order(tmp_cwd):
    r = cli(tmp_cwd, "TEA:2", "--coupon", "cay10")
    lines = [ln.split(":")[0] for ln in r.stdout.splitlines() if ln.strip()]
    assert r.returncode == 0 and lines == ["subtotal", "discount", "shipping", "total"]
    assert "discount: 17.00" in r.stdout


def test_cli_error_exit_1(tmp_cwd):
    r = cli(tmp_cwd, "TEA:1", "--coupon", "NOPE")
    assert r.returncode == 1 and "error: unknown coupon" in r.stderr


def test_cli_uses_single_use(tmp_cwd):
    assert cli(tmp_cwd, "TEA:3", "--coupon", "HOSGELDIN").returncode == 0
    r = cli(tmp_cwd, "TEA:3", "--coupon", "HOSGELDIN")
    assert r.returncode == 1 and "coupon already used" in r.stderr
