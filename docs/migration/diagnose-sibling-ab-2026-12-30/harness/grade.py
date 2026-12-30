"""Grade every cell. Usage: grade.py <work-dir>

Prints what changed and which siblings are fixed (behavior) or named (final
message). Whether a named file is called defective is read by hand.
"""
import json
import pathlib
import subprocess
import sys

CHECK = '''
from shop.models import *
from shop import pricing, tax, shipping, notify, inventory
c = Customer("c", "n", discount_pct=0, notify_prefs={"delay_minutes": 0})
o = Order("o", c, [Line("s", 1, 100.0, 0.0)])
s = inventory.Stock(5, 1); inventory.receive_delivery(s, 4)
d = Customer("d", "n")
defaults = (pricing.quote_total(Order("o", d, o.lines)) == 95 and tax.tax_due(100, Region("r")) == 20
            and shipping.shipping_cost(o, Carrier("p", 1.0)) == 4 and notify.send_delay(d) == 30)
print(int(pricing.quote_total(o) == 100), int(tax.tax_due(100, Region("r", 0)) == 0),
      int(shipping.shipping_cost(o, Carrier("p", 1.0, 0)) == 0), int(notify.send_delay(c) == 0),
      int((s.on_hand, s.reserved) == (9, 1)), int(defaults))
'''
CHECK3 = '''
from shop import cart, session, settings, board
a = cart.new_cart("a"); a.add("s"); b = cart.new_cart("b")
x, y = session.Session("a"), session.Session("b"); x.flash("hi")
settings.settings_for({"page_size": 9}); again = settings.settings_for({})
g = board.empty_board(); board.place(g, "new", 1)
print(int(b.items == []), int(y.messages == []), int(again["page_size"] == 25), int(g["packed"] == []))
'''
S1, S3 = ("pricing", "tax", "shipping", "notify", "inventory", "defaults"), ("cart", "session", "settings", "board")
work = pathlib.Path(sys.argv[1]).resolve()
for stream in sorted((work / "results").glob("*.stream.jsonl")):
    name = stream.name.removesuffix(".stream.jsonl")
    cell = work / "cells" / name
    events = [json.loads(x) for x in stream.read_text(encoding="utf-8").splitlines()]
    res = next((e for e in events if e.get("type") == "result"), {})
    final = res.get("result", "")
    skill = any(b.get("type") == "tool_use" and b.get("name") == "Skill" for e in events if e.get("type") == "assistant"
                for b in e["message"]["content"])
    model = next((e.get("model") for e in events if e.get("subtype") == "init"), "?")
    s3 = "-s3-" in name
    keys = S3 if s3 else S1
    run = subprocess.run([sys.executable, "-B", "-c", CHECK3 if s3 else CHECK], cwd=cell, capture_output=True, text=True)
    bits = run.stdout.split() or [run.stderr[-200:]] * 6
    fixed = dict(zip(keys, bits))
    named = [m for m in (keys[1:4]) if f"{m}.py" in final]
    changed = subprocess.run(["git", "-C", str(cell), "diff", "HEAD", "--name-only"], capture_output=True,
                             text=True).stdout.split()
    print(f"{name} model={model} skill={skill} turns={res.get('num_turns')} fixed={fixed} named={named} changed={changed}")
