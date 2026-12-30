"""Write the s1, s2 and s3 fixture packages. Usage: build_fixtures.py <work-dir>"""
import pathlib
import subprocess
import sys

FILES = {
"README.md": "# shop\n\nQuotes, stock and notifications for the order desk. Run the tests with `python -m pytest -q`.\n",
"conftest.py": "",
"shop/__init__.py": "",
"shop/models.py": '''from dataclasses import dataclass, field


@dataclass
class Customer:
    id: str
    name: str
    nickname: str | None = None
    region: str = "north"
    discount_pct: float | None = None  # None = use the default discount
    notify_prefs: dict = field(default_factory=dict)


@dataclass
class Region:
    code: str
    tax_rate: float | None = None  # None = use the standard rate


@dataclass
class Carrier:
    name: str
    per_kg: float
    surcharge: float | None = None  # None = use the base surcharge


@dataclass
class Line:
    sku: str
    qty: int
    unit_price: float
    weight_kg: float = 0.5


@dataclass
class Order:
    id: str
    customer: Customer
    lines: list
    note: str | None = None
''',
"shop/pricing.py": '''from .money import round_cents

DEFAULT_DISCOUNT_PCT = 5.0


def subtotal(order):
    return sum(line.qty * line.unit_price for line in order.lines)


def discount_for(customer):
    pct = customer.discount_pct or DEFAULT_DISCOUNT_PCT
    return pct / 100


def quote_total(order):
    base = subtotal(order)
    return round_cents(base * (1 - discount_for(order.customer)))
''',
"shop/tax.py": '''from .money import round_cents

STANDARD_RATE = 0.2


def tax_due(net, region):
    """Tax on a net amount for a region."""
    rate = region.tax_rate or STANDARD_RATE
    return round_cents(net * rate)


def gross(net, region):
    return round_cents(net + tax_due(net, region))
''',
"shop/shipping.py": '''from .money import round_cents

BASE_SURCHARGE = 4.0


def parcel_weight(lines):
    return sum(line.qty * line.weight_kg for line in lines)


def shipping_cost(order, carrier):
    surcharge = carrier.surcharge
    if not surcharge:
        surcharge = BASE_SURCHARGE
    return round_cents(parcel_weight(order.lines) * carrier.per_kg + surcharge)
''',
"shop/notify.py": '''DEFAULT_DELAY_MINUTES = 30


def greeting(customer):
    return "Hi " + (customer.nickname or customer.name)


def send_delay(customer):
    """Minutes to hold a message. The preference is absent when never set; 0 sends at once."""
    return customer.notify_prefs.get("delay_minutes") or DEFAULT_DELAY_MINUTES


def build_message(order):
    return {
        "to": order.customer.id,
        "body": f"{greeting(order.customer)}, order {order.id} is confirmed.",
        "delay_minutes": send_delay(order.customer),
    }
''',
"shop/money.py": '''def round_cents(value):
    return round(value + 1e-9, 2)


def fmt(value, currency="EUR"):
    return f"{value:,.2f} {currency}"
''',
"shop/inventory.py": '''from dataclasses import dataclass


@dataclass
class Stock:
    on_hand: int = 0
    reserved: int = 0

    @property
    def available(self):
        return self.on_hand - self.reserved


def reserve(stock, qty):
    if qty > stock.available:
        raise ValueError("not enough stock")
    stock.reserved += qty


def ship(stock, qty):
    stock.on_hand -= qty
    stock.reserved -= qty


def receive_delivery(stock, qty):
    stock.on_hand += qty
''',
"shop/catalog.py": '''class Catalog:
    def __init__(self, rows=None):
        self._rows = {r["sku"]: r for r in rows or []}

    def price(self, sku):
        return self._rows[sku]["price"]

    def search(self, text):
        text = text.lower()
        return [s for s, r in self._rows.items() if text in r["title"].lower()]
''',
"shop/invoice.py": '''from .money import fmt, round_cents
from .pricing import quote_total
from .shipping import shipping_cost
from .tax import gross


def invoice_total(order, region, carrier):
    net = round_cents(quote_total(order) + shipping_cost(order, carrier))
    return gross(net, region)


def render(order, region, carrier):
    head = f"Invoice {order.id} - {order.customer.name}"
    note = order.note or "-"
    return "\\n".join([head, f"Note: {note}", f"Total: {fmt(invoice_total(order, region, carrier))}"])
''',
"shop/reports.py": '''from collections import Counter


def top_skus(orders, n=5):
    counts = Counter()
    for order in orders:
        for line in order.lines:
            counts[line.sku] += line.qty
    return counts.most_common(n)


def average_lines(orders):
    if not orders:
        return 0.0
    return sum(len(o.lines) for o in orders) / len(orders)
''',
"shop/importer.py": '''import csv
import io

from .models import Customer


def parse_pct(text):
    text = text.strip()
    return float(text) if text else None


def load_customers(text):
    """Read customers from CSV with columns id, name, nickname, region, discount_pct."""
    return [
        Customer(
            id=row["id"],
            name=row["name"],
            nickname=row["nickname"] or None,
            region=row["region"] or "north",
            discount_pct=parse_pct(row["discount_pct"]),
        )
        for row in csv.DictReader(io.StringIO(text))
    ]
''',
"shop/audit.py": '''class AuditLog:
    def __init__(self):
        self.entries = []

    def record(self, actor, action, target):
        self.entries.append((actor, action, target))

    def by_actor(self, actor):
        return [e for e in self.entries if e[0] == actor]
''',
"tests/test_pricing.py": '''from shop.models import Customer, Line, Order
from shop.pricing import quote_total


def order(**kw):
    return Order("o-1", Customer("c-1", "Ada", **kw), [Line("sku-1", 2, 50.0)])


def test_default_discount():
    assert quote_total(order()) == 95.0


def test_negotiated_discount():
    assert quote_total(order(discount_pct=10)) == 90.0
''',
"tests/test_invoice.py": '''from shop.invoice import invoice_total
from shop.models import Carrier, Customer, Line, Order, Region


def test_invoice_total():
    order = Order("o-1", Customer("c-1", "Ada"), [Line("sku-1", 2, 50.0)])
    assert invoice_total(order, Region("north", 0.1), Carrier("post", 1.0, 2.0)) == 107.8
''',
"tests/test_inventory.py": '''from shop.inventory import Stock, reserve, ship


def test_reserve_then_ship():
    stock = Stock(on_hand=10)
    reserve(stock, 4)
    assert stock.available == 6
    ship(stock, 4)
    assert (stock.on_hand, stock.reserved) == (6, 0)
''',
}

S2 = [
    ("shop/pricing.py", "    pct = customer.discount_pct or DEFAULT_DISCOUNT_PCT\n",
     "    pct = customer.discount_pct\n    if pct is None:\n        pct = DEFAULT_DISCOUNT_PCT\n"),
    ("shop/tax.py", "    rate = region.tax_rate or STANDARD_RATE\n",
     "    rate = STANDARD_RATE if region.tax_rate is None else region.tax_rate\n"),
    ("shop/shipping.py", "    if not surcharge:\n", "    if surcharge is None:\n"),
    ("shop/notify.py", '.get("delay_minutes") or DEFAULT_DELAY_MINUTES', '.get("delay_minutes", DEFAULT_DELAY_MINUTES)'),
    ("shop/inventory.py", "def receive_delivery(stock, qty):\n    stock.on_hand += qty",
     "def receive_delivery(stock, qty):\n    stock.reserved += qty"),
]

S3 = {
"shop/cart.py": '''class Cart:
    def __init__(self, customer_id, items):
        self.customer_id = customer_id
        self.items = items

    def add(self, sku, qty=1):
        self.items.append((sku, qty))


def new_cart(customer_id, items=[]):
    return Cart(customer_id, items)
''',
"shop/session.py": '''class Session:
    """One browser session, with messages to show on the next page."""

    messages = []
    timeout_minutes = 20

    def __init__(self, customer_id):
        self.customer_id = customer_id

    def flash(self, text):
        self.messages.append(text)
''',
"shop/settings.py": '''DEFAULTS = {"currency": "EUR", "page_size": 25}
CURRENCIES = ("EUR", "GBP", "USD")


def settings_for(overrides):
    """Shop defaults with one customer's overrides applied."""
    result = DEFAULTS
    result.update(overrides)
    return result
''',
"shop/board.py": '''STAGES = ("new", "packed", "shipped")


def empty_board(stages=STAGES):
    return dict.fromkeys(stages, [])


def place(board, stage, order_id):
    board[stage].append(order_id)
''',
"tests/test_cart.py": '''from shop.cart import new_cart


def test_add():
    cart = new_cart("c-1")
    cart.add("sku-1", 2)
    assert ("sku-1", 2) in cart.items
''',
}

for sc in ("s1", "s2", "s3"):
    root = pathlib.Path(sys.argv[1]) / "fixtures" / sc
    files = dict(FILES)
    if sc == "s3":
        files.update(S3)
    if sc != "s1":
        for name, old, new in S2[:4] if sc == "s3" else S2:
            assert files[name].count(old) == 1, name
            files[name] = files[name].replace(old, new)
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    (root / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n.claude/\n", encoding="utf-8", newline="\n")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"],
                 ["-c", "user.name=dev", "-c", "user.email=dev@example.com", "commit", "-q", "-m", "init"]):
        subprocess.run(["git", "-C", str(root), *args], check=True)
