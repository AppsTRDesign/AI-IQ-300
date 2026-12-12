from catalog import paginate


def test_page_two_starts_after_page_one():
    items = list(range(25))
    assert paginate(items, 2, 10).items == list(range(10, 20))
    assert paginate(items, 1, 10).pages == 3
