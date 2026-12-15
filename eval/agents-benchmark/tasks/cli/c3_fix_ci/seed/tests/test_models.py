from inventory.models import Item


def test_same_sku_is_same_item():
    assert Item("A1", "Defter", 4590) == Item("A1", "Defter (yeni)", 4590)


def test_items_dedupe_in_a_set():
    assert len({Item("A1", "Defter", 4590), Item("A1", "Defter", 4590), Item("B2", "Kalem", 1250)}) == 2
