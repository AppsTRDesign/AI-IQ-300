from shop.pricing import calc_total


def test_total():
    assert calc_total([("a", 2, 1.25)]) == 2.5


def test_discount():
    assert calc_total([("a", 1, 10.0)], 25) == 7.5
