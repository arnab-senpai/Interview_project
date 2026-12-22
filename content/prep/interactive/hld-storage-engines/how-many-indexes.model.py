"""Rows read for each question, and what one new order costs. Planning numbers for a made-up app."""

ORDERS = 365_000_000
MINE = {"none": ORDERS, "customer": 200, "customer_time": 20, "time_customer": 20_000_000}
KITCHEN = {"none": ORDERS, "restaurant": 36_500, "restaurant_time": 100}


def rows(n):
    return f"{n // 1_000_000} million" if n >= 1_000_000 else f"{n:,}"


def run(mine, kitchen, dish):
    entries = (mine != "none") + (kitchen != "none") + (3 if dish == "index" else 0)
    blocked = 100 if dish == "main" else 0
    if mine == "none" or kitchen == "none":
        note = "One of the pages still reads every order that Thali ever had."
    elif mine == "time_customer":
        note = "Sorted by time first, the customer's orders are spread over the whole index. It walks back through everybody's orders until it has found 20."
    elif blocked:
        note = "A few times a month, support's search reads the whole table on the database that also takes the orders."
    elif dish == "index":
        note = "Every order pays for three more entries, all year, for a question that comes a few times a month."
    elif MINE[mine] > 20:
        note = "It jumps to the customer. But then it reads all 200 orders and sorts them, to show 20."
    elif KITCHEN[kitchen] > 100:
        note = "It jumps to the restaurant. But then it reads a year of orders to find today's."
    else:
        note = "Two indexes, each made for one busy question. The rare question goes to a copy, where a slow answer hurts nobody."
    return {
        "results": [
            {"id": "mine", "label": "Orders read for \"My orders\"", "value": MINE[mine], "text": rows(MINE[mine])},
            {"id": "kitchen", "label": "Orders read for a restaurant's day", "value": KITCHEN[kitchen], "text": rows(KITCHEN[kitchen])},
            {"id": "entries", "label": "Index entries to write for each new order", "value": entries, "text": str(entries)},
            {"id": "blocked", "label": "Support slows the orders down", "value": blocked, "text": "yes" if blocked else "no"},
        ],
        "note": note,
    }
