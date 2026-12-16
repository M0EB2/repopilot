def total(prices, discount_percent=0):
    subtotal = sum(prices)
    return round(subtotal * (100 - discount_percent) / 100, 2)


def shipping(subtotal):
    return 0 if subtotal >= 50 else 5
