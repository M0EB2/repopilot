from orders import (add_tax, apply_coupon, average_order, can_cancel, newest_first,
                    order_total, paid_revenue, split_bill)
from schedule import (chunk, format_minutes, is_leap_year, is_open, next_weekday,
                      overlaps, unique_in_order)
from text import initials, is_palindrome, mask_card, parse_tags, slugify, truncate, word_counts


def test_text():
    assert slugify("Hello, World!") == "hello-world"
    assert truncate("abcdefgh", 6) == "abc..."
    assert truncate("abcdef", 6) == "abcdef"
    assert initials("ada lovelace") == "AL"
    assert word_counts("A a b") == {"a": 2, "b": 1}
    assert mask_card("12345678") == "****5678"
    assert is_palindrome("Never odd, or even")
    assert parse_tags("a, b,, ") == ["a", "b"]


def test_orders():
    assert order_total([{"price": 3, "quantity": 2}, {"price": 4, "quantity": 1}]) == 10
    assert apply_coupon(5, 8) == 0
    assert add_tax(10, 0.075) == 10.75
    assert can_cancel("paid") and not can_cancel("shipped")
    assert newest_first([{"created": 1}, {"created": 2}])[0]["created"] == 2
    assert paid_revenue([{"amount": 5, "status": "paid"}, {"amount": 7, "status": "new"}]) == 5
    assert average_order([]) == 0 and average_order([2, 4]) == 3
    assert split_bill(100, 3) == [34, 33, 33]


def test_schedule():
    assert is_leap_year(2000) and not is_leap_year(1900)
    assert not overlaps((1, 2), (2, 3)) and overlaps((1, 3), (2, 4))
    assert format_minutes(65) == "1:05"
    assert next_weekday(6) == 0
    assert is_open(9) and not is_open(17)
    assert chunk([1, 2, 3], 2) == [[1, 2], [3]]
    assert unique_in_order([3, 1, 3]) == [3, 1]
