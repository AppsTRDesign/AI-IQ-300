import pytest

from catalog import paginate, search

PRODUCTS = [
    {"sku": "A1", "name": "Red Mug", "price": 7.5},
    {"sku": "A2", "name": "Blue Mug", "price": 6.0},
    {"sku": "A3", "name": "Mug Tree", "price": 19.0},
    {"sku": "B1", "name": "Plate", "price": 9.0},
]


def test_first_page():
    p = paginate(list(range(5)), 1, 2)
    assert p.items == [0, 1]
    assert p.total == 5


def test_bad_arguments():
    with pytest.raises(ValueError):
        paginate([1], 0, 2)
    with pytest.raises(ValueError):
        paginate([1], 1, 0)


def test_search_sorted_by_price():
    p = search(PRODUCTS, "mug")
    assert [x["sku"] for x in p.items] == ["A2", "A1", "A3"]
