import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from erp.billing.invoice import build_invoice  # noqa: E402
from erp.finance.tax_rules import RATES, tax_for  # noqa: E402


def half_up(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def test_issue_example():
    assert tax_for(Decimal("34.00"), "EU-2") == Decimal("2.64")


@pytest.mark.parametrize("region", ["TR", "EU-1", "EU-2", "US-NY", "NONE"])
def test_every_cent_amount_half_up(region):
    wrong = []
    for c in range(1, 20001, 7):
        a = Decimal(c) / 100
        if tax_for(a, region) != half_up(a * RATES[region]):
            wrong.append(str(a))
    assert not wrong, wrong[:5]


def test_known_cases_other_regions():
    assert tax_for(Decimal("2.50"), "EU-1") == Decimal("0.48")
    assert tax_for(Decimal("4.00"), "US-NY") == Decimal("0.36")


def test_returns_decimal_two_places():
    t = tax_for(Decimal("10"), "EU-2")
    assert isinstance(t, Decimal) and t.as_tuple().exponent == -2


def test_invoice_total_eu2():
    inv = build_invoice(7, [("a", Decimal("34.00")), ("b", Decimal("6.00"))], "EU-2")
    assert inv["tax"] == Decimal("3.11") and inv["total"] == Decimal("43.11")
