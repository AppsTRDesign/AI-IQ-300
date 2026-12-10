import datetime
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


class CouponError(ValueError):
    pass


@dataclass(frozen=True)
class Coupon:
    kind: str
    value: Decimal
    min_subtotal: Decimal = Decimal("0")
    expires: datetime.date | None = None
    single_use: bool = False


COUPONS = {
    "CAY10": Coupon("percent", Decimal("10")),
    "HOSGELDIN": Coupon("fixed", Decimal("50.00"), Decimal("200.00"), single_use=True),
    "KIS2025": Coupon("percent", Decimal("20"), expires=datetime.date(2025, 12, 31)),
}

USED = "used_coupons.json"


def used():
    p = Path(USED)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else []


def mark_used(code):
    codes = used()
    if code not in codes:
        codes.append(code)
    Path(USED).write_text(json.dumps(codes), encoding="utf-8")


def find(code, subtotal, today):
    code = code.strip().upper()
    c = COUPONS.get(code)
    if c is None:
        raise CouponError("unknown coupon")
    if c.expires is not None and today > c.expires:
        raise CouponError("coupon expired")
    if subtotal < c.min_subtotal:
        raise CouponError("minimum not reached")
    if c.single_use and code in used():
        raise CouponError("coupon already used")
    return code, c
