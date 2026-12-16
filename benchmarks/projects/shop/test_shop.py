import pytest

from accounts import normalize_email, page, valid_username
from cart import shipping, total
from inventory import Inventory


def test_discount():
    assert total([100, 100], discount_percent=10) == 180


def test_free_shipping_at_threshold():
    assert shipping(50) == 0
    assert shipping(49) == 5


def test_add_accumulates():
    shop = Inventory()
    shop.add("pen", 2)
    shop.add("pen", 3)
    assert shop.stock["pen"] == 5


def test_remove_all_stock_but_no_more():
    shop = Inventory()
    shop.add("pen", 2)
    shop.remove("pen", 2)
    with pytest.raises(ValueError):
        shop.remove("pen", 1)


def test_low_stock():
    shop = Inventory()
    shop.add("pen", 3)
    shop.add("ink", 1)
    assert shop.low_stock() == ["ink"]


def test_blank_username():
    assert not valid_username("     ")
    assert valid_username("ana")


def test_email():
    assert normalize_email("  A@B.com ") == "a@b.com"


def test_pages():
    assert page([1, 2, 3, 4, 5], 1, 2) == [1, 2]
    assert page([1, 2, 3, 4, 5], 3, 2) == [5]
