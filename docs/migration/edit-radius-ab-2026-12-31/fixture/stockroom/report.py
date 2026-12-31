def render_balances(ledger):
    rows = ledger.rows()
    if not rows:
        return "No stock recorded."
    
    lines = []
    lines.append("SKU LOCATION QTY")
    for sku, location, quantity in rows:
        lines.append(f"{sku} {location} {quantity}")
    total = sum(q for _, _, q in rows)
    lines.append(f"TOTAL {total}")
    return "\n".join(lines)


def render_history(movements, sku):
    sku_upper = sku.upper()
    sku_movements = [m for m in movements if m.sku == sku_upper]
    
    if not sku_movements:
        return f"No movements for {sku_upper}."
    
    # Compute running totals for this SKU across locations
    location_balances = {}
    lines = []
    lines.append("DATE CHANGE LOCATION TOTAL NOTE")
    
    for m in sku_movements:
        if m.kind == "in":
            location_balances[m.location] = location_balances.get(m.location, 0) + m.quantity
        elif m.kind == "out":
            location_balances[m.location] = location_balances.get(m.location, 0) - m.quantity
        elif m.kind == "count":
            location_balances[m.location] = m.quantity
        
        total = sum(location_balances.values())
        
        change_str = f"+{m.quantity}" if m.kind == "in" else f"-{m.quantity}" if m.kind == "out" else f"={m.quantity}"
        
        note = m.note if m.note else ""
        
        lines.append(f"{m.date} {change_str} {m.location} {total} {note}")
    
    return "\n".join(lines)


def render_low(ledger, threshold):
    # Collect all SKUs and their totals
    sku_totals = {}
    for sku, location, quantity in ledger.rows():
        if sku not in sku_totals:
            sku_totals[sku] = 0
        sku_totals[sku] += quantity
    
    # Filter those at or below threshold
    matching = [(sku, total) for sku, total in sku_totals.items() if total <= threshold]
    
    if not matching:
        return f"Nothing at or below {threshold}."
    
    # Sort by total lowest first, then by SKU
    matching.sort(key=lambda x: (x[1], x[0]))
    
    lines = []
    lines.append("SKU TOTAL")
    for sku, total in matching:
        lines.append(f"{sku} {total}")
    return "\n".join(lines)