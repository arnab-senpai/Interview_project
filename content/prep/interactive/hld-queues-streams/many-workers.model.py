"""One hour of dinner: 1,260 events a second, and one worker handles 150. The chef has a fifth of them."""

PEAK, EACH, HOT = 1260, 150, 0.20


def run(key, parts, workers):
    busy = min(parts, workers)
    share = HOT + (1 - HOT) / busy if key == "restaurant" else 1 / busy
    behind = max(0, PEAK * share - EACH) * 3600
    late = round(behind / EACH / 60)
    backwards = 38 if key == "none" else 0
    idle = max(0, workers - parts)
    if backwards:
        note = "The events of one order are in different partitions. Some workers are faster than others, so \"delivered\" overtakes \"cooking\"."
    elif late and key == "restaurant" and busy > 8:
        note = "There are enough workers. But all of the chef's orders are in one partition, and one worker can't manage them."
    elif late:
        note = f"{busy} workers manage {busy * EACH:,} events a second, and {PEAK:,} come in. Nothing is lost, but the pile grows all evening."
    elif idle:
        note = f"{idle} workers have no partition and do nothing."
    else:
        note = "Each order stays in one partition, so it stays in order. And different orders are handled side by side."
    return {
        "results": [
            {"id": "backwards", "label": "Orders that go backwards", "value": backwards, "text": f"{backwards}%" if backwards else "none"},
            {"id": "late", "label": "Messages late at the end of dinner", "value": late, "text": f"{late} min" if late else "no"},
            {"id": "idle", "label": "Workers without anything to do", "value": idle, "text": str(idle) if idle else "none"},
        ],
        "note": note,
    }
