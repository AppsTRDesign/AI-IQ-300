from shop import is_open, pick_winner, tags_report


def test_open_now():
    assert is_open() is True


def test_winner():
    assert pick_winner(["ada", "bora", "ceren"]) == "ada"


def test_tags():
    items = [{"tags": ["red", "sale"]}, {"tags": ["blue", "red"]}, {}]
    assert tags_report(items) == "blue, red, sale"
