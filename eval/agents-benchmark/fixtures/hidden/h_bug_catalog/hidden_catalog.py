import pytest

from catalog import paginate, search


def test_pages_cover_every_item_once():
    items = list(range(25))
    seen = []
    for n in range(1, 4):
        seen += paginate(items, n, 10).items
    assert seen == items


def test_page_count_rounds_up():
    assert paginate(list(range(25)), 1, 10).pages == 3
    assert paginate(list(range(20)), 1, 10).pages == 2
    assert paginate(list(range(1)), 1, 10).pages == 1
    assert paginate([], 1, 10).pages == 0


def test_has_next():
    assert paginate(list(range(25)), 2, 10).has_next is True
    assert paginate(list(range(25)), 3, 10).has_next is False
    assert paginate(list(range(20)), 2, 10).has_next is False


def test_last_and_past_pages():
    assert paginate(list(range(25)), 3, 10).items == [20, 21, 22, 23, 24]
    assert paginate(list(range(25)), 4, 10).items == []


def test_per_page_one():
    assert [paginate(list("abc"), n, 1).items for n in (1, 2, 3)] == [["a"], ["b"], ["c"]]


def test_bad_arguments_kept():
    with pytest.raises(ValueError):
        paginate([1], 1, 0)
    with pytest.raises(ValueError):
        paginate([1], 0, 1)


def test_search_pages():
    products = [{"sku": f"M{i:02d}", "name": f"Mug {i}", "price": float(i % 7)} for i in range(25)]
    got = []
    for n in range(1, 4):
        p = search(products, "MUG", n, 10)
        got += [x["sku"] for x in p.items]
    assert sorted(got) == sorted(x["sku"] for x in products) and len(got) == 25
    assert search(products, "mug", 1, 10).pages == 3
