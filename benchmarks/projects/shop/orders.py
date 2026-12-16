def order_total(lines):
    return sum(line["price"] * line["quantity"] for line in lines)


def apply_coupon(amount, coupon):
    return max(amount - coupon, 0)


def add_tax(amount, rate):
    return round(amount * (1 + rate), 2)


def can_cancel(status):
    return status in ("new", "paid")


def newest_first(orders):
    return sorted(orders, key=lambda order: order["created"], reverse=True)


def paid_revenue(orders):
    return sum(order["amount"] for order in orders if order["status"] == "paid")


def average_order(amounts):
    return sum(amounts) / len(amounts) if amounts else 0


def split_bill(cents, people):
    share, extra = divmod(cents, people)
    return [share + (1 if i < extra else 0) for i in range(people)]
