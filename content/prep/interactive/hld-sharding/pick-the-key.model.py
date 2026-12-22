"""Eight databases, and how evenly each split fills them. Shares are planning numbers for a made-up app."""

N = 8
# Busiest database compared with the average one.
IN_ORDER = {"city": 2.4, "customer": 1.6, "restaurant": 1.9, "time": 8.0}
BY_HASH = {"city": 2.4, "customer": 1.0, "restaurant": 1.2, "time": 1.0}


def run(key, place, kitchen):
    busiest = (IN_ORDER if place == "order" else BY_HASH)[key]
    mine = 1 if key == "customer" else N
    asked = 1 if key == "restaurant" or kitchen == "copy" else N
    moved = {"order": 6, "mod": 89, "slots": 11}[place]
    if key == "time" and place == "order":
        note = "All new orders go to the newest database, and seven others have nothing to do."
    elif key == "city":
        note = "Mumbai is 30% of all orders, and it's in one database, however you place the cities."
    elif mine > 1:
        note = "To show Asha her orders, all eight databases must be asked. That's the most common question of all."
    elif place == "order":
        note = "The newest customers order the most, and they're all in the last database."
    elif place == "mod":
        note = "With a ninth database, almost every customer is suddenly in the wrong one. Moving them takes weeks."
    elif asked > 1:
        note = "A restaurant's orders are spread over all eight, and each restaurant asks every few seconds."
    else:
        note = "Asha's orders are together. The restaurants read a second copy that's about a second behind, and nobody minds."
    return {
        "results": [
            {"id": "busiest", "label": "Load of the busiest database", "value": round(100 * busiest), "text": f"{busiest:.1f} × the average"},
            {"id": "mine", "label": "Databases asked for \"My orders\"", "value": mine, "text": str(mine)},
            {"id": "asked", "label": "Databases asked for a restaurant's orders", "value": asked, "text": str(asked)},
            {"id": "moved", "label": "Orders that move for a ninth database", "value": moved, "text": f"{moved}%"},
        ],
        "note": note,
    }
