from inventory import Item


def test_item_is_frozen() -> None:
    item = Item("A1", "Bolt", 10, "Acme")
    try:
        item.stock = 5  # type: ignore[misc]
    except AttributeError:
        return
    raise AssertionError("expected frozen dataclass")
