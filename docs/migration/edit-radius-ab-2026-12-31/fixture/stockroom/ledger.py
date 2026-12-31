from stockroom.parse import Movement, ParseError


class StockError(Exception):
    pass


class Ledger:
    def __init__(self):
        self._balances = {}  # (sku, location) -> quantity

    def apply(self, movement):
        key = (movement.sku, movement.location)
        if movement.kind == "in":
            self._balances[key] = self._balances.get(key, 0) + movement.quantity
        elif movement.kind == "out":
            current = self._balances.get(key, 0)
            if movement.quantity > current:
                raise StockError(f"cannot remove {movement.quantity} {movement.sku} from {movement.location}, only {current} available")
            self._balances[key] = current - movement.quantity
        elif movement.kind == "count":
            self._balances[key] = movement.quantity

    def apply_all(self, movements):
        for movement in movements:
            self.apply(movement)

    def balance(self, sku, location):
        return self._balances.get((sku, location), 0)

    def total(self, sku):
        total = 0
        for (s, l), q in self._balances.items():
            if s == sku:
                total += q
        return total

    def rows(self):
        pairs = []
        for (sku, location), quantity in self._balances.items():
            pairs.append((sku, location, quantity))
        pairs.sort(key=lambda x: (x[0], x[1]))
        return pairs