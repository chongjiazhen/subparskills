from datetime import date


class Movement:
    __slots__ = ("date", "kind", "sku", "quantity", "location", "note")

    def __init__(self, date, kind, sku, quantity, location, note):
        self.date = date
        self.kind = kind
        self.sku = sku
        self.quantity = quantity
        self.location = location
        self.note = note


class ParseError(Exception):
    def __init__(self, line_number, reason):
        self.line_number = line_number
        super().__init__(f"line {line_number}: {reason}")


def parse_line(text, line_number):
    stripped = text.strip()
    if not stripped:
        return None
    if stripped.startswith("#"):
        return None

    parts = stripped.split()
    if len(parts) < 5:
        raise ParseError(line_number, "not enough fields")

    date_str = parts[0]
    kind = parts[1]
    sku = parts[2].upper()
    qty_str = parts[3]
    location = parts[4].lower()

    # Validate date
    try:
        year, month, day = map(int, date_str.split("-"))
        movement_date = date(year, month, day)
    except Exception:
        raise ParseError(line_number, f"invalid date: {date_str}")

    # Validate kind
    if kind not in ("in", "out", "count"):
        raise ParseError(line_number, f"invalid kind: {kind}")

    # Validate SKU: letters, digits, hyphens
    for ch in sku:
        if not (ch.isalnum() or ch == "-"):
            raise ParseError(line_number, f"invalid SKU: {sku}")

    # Validate quantity
    try:
        qty = int(qty_str)
    except ValueError:
        raise ParseError(line_number, f"invalid quantity: {qty_str}")

    if kind in ("in", "out") and qty < 1:
        raise ParseError(line_number, f"quantity must be at least 1 for {kind}")
    if kind == "count" and qty < 0:
        raise ParseError(line_number, f"quantity must be at least 0 for count")

    # Validate location: letters, digits, hyphens
    for ch in location:
        if not (ch.isalnum() or ch == "-"):
            raise ParseError(line_number, f"invalid location: {location}")

    # NOTE is everything after LOCATION
    note_parts = parts[5:]
    note = " ".join(note_parts) if note_parts else ""

    return Movement(movement_date, kind, sku, qty, location, note)


def parse_text(text):
    lines = text.splitlines()
    movements = []
    for idx, line in enumerate(lines, start=1):
        result = parse_line(line, idx)
        if result is not None:
            movements.append(result)
    return movements