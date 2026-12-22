"""One restaurant gets a fifth of all orders. 16 databases, split by restaurant."""

N = 16
HOT = 0.20


def run(parts, who):
    busiest = (HOT / parts + (1 - HOT) / N) * N
    normal = parts if who == "all" else 1
    if parts == 1:
        note = "One database gets the chef's orders and its normal share as well. The other 15 are bored."
    elif who == "all":
        note = f"Now every small restaurant has to ask {parts} databases for its ten orders, every few seconds."
    elif busiest > 1.5:
        note = "Better, but the databases with the chef's parts still have more than they should."
    elif parts > 8:
        note = "Very even. But the chef's own screen now asks every database there is, each time."
    else:
        note = "Only the chef's kitchen pays, and only a little. Everybody else notices nothing."
    return {
        "results": [
            {"id": "busiest", "label": "Load of the busiest database", "value": round(100 * busiest), "text": f"{busiest:.1f} × the average"},
            {"id": "normal", "label": "Databases asked by a normal restaurant", "value": normal, "text": str(normal)},
            {"id": "chef", "label": "Databases asked by the chef's kitchen", "value": parts, "text": str(parts)},
        ],
        "note": note,
    }
