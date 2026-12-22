"""How full the servers are at the peak, before and after a zone fails."""

PEAK, ONE = 6000, 800


def percent(servers):
    return round(100 * PEAK / (servers * ONE)) if servers else 999


def run(zones, each, carts):
    total, left = zones * each, (zones - 1) * each
    normal, after = percent(total), percent(left)
    lost = 50 if carts == "memory" else 0
    if not left:
        note = "All servers are in one building. When it goes dark, so does Thali."
    elif after > 100:
        note = "After the building is gone, the rest get more than they can do. They fall one after the other."
    elif after > 80:
        note = "It just about survives, with no room for one more server to fail."
    elif total > 21:
        note = "Very safe, and most of the time these servers are almost empty."
    elif lost:
        note = "At 11 p.m. half of the servers are switched off, and their carts are gone with them."
    else:
        note = f"{left} servers are left, and that's enough."
    return {
        "results": [
            {"id": "normal", "label": "Load at the peak", "value": normal, "text": f"{normal}%"},
            {"id": "after", "label": "Load after one building fails", "value": after, "text": f"{after}%" if left else "no servers left"},
            {"id": "total", "label": "Servers you pay for", "value": total, "text": str(total)},
            {"id": "lost", "label": "Customers who lose their cart at 11 p.m.", "value": lost, "text": f"{lost}%" if lost else "none"},
        ],
        "note": note,
    }
