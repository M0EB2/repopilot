class Inventory:
    def __init__(self):
        self.stock = {}

    def add(self, item, count):
        self.stock[item] = self.stock.get(item, 0) + count

    def remove(self, item, count):
        if count > self.stock.get(item, 0):
            raise ValueError("not enough stock")
        self.stock[item] -= count

    def low_stock(self, limit=3):
        return sorted(name for name, count in self.stock.items() if count < limit)
