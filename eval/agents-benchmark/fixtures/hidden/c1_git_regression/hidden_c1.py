from pricing import apply_discount, format_cents, order_total, with_tax


def test_half_up_cases():
    assert apply_discount(1005, 10) == 905
    assert apply_discount(1, 50) == 1          # 0.5 -> 1
    assert apply_discount(999, 12.5) == 874    # 874.125 -> 874
    assert apply_discount(1999, 15) == 1699    # 1699.15 -> 1699
    assert apply_discount(2999, 15) == 2549    # 2549.15
    assert apply_discount(3, 50) == 2          # 1.5 -> 2


def test_order_totals():
    assert order_total(199, 100) == 16915
    assert order_total(333, 10) == 3164
    assert order_total(101, 55) == 5000        # 5555 - 10% = 4999.5 -> 5000


def test_later_helpers_still_work():
    assert format_cents(-5) == "-0.05"
    assert with_tax(1005) == 1206
    assert with_tax(333, 18) == 393            # 392.94 -> 393
