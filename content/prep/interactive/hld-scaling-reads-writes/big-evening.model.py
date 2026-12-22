"""One very popular dish for an evening. Rough, made-up numbers."""

VIEWS, ROWS, LIKES, SERVERS = 40000, 5, 20000, 40
READS, SAME_ROW = 100000, 1000    # what one database can do in a second
DISHES, FILL = 1000, 0.1          # dishes that are looked at, seconds to make a page


def run(keep, refill, likes, copies):
    if keep == 0:
        reads = VIEWS * ROWS
    elif refill == "all":
        reads = round(VIEWS * FILL) * ROWS / FILL      # everybody who comes while the page is being made
    else:
        reads = DISHES * ROWS / keep
    load = round(100 * reads / (READS * (1 + copies)))
    writes = LIKES if likes == "each" else SERVERS
    row = round(100 * writes / SAME_ROW)
    if load > 70 and keep == 0:
        note = f"Every look at the page goes to the database: {VIEWS * ROWS:,} rows a second."
    elif load > 70:
        note = "Most of the time it's quiet. But each time the copy runs out, 4,000 people ask for the same page at the same moment."
    elif row > 70:
        note = "Reading is fine. But 20,000 people a second queue up to change one single row."
    elif keep > 30:
        note = "The database is asleep. But when a restaurant changes a price, people see the old one for up to ten minutes."
    elif copies:
        note = "It works, and four of the five databases have nothing to do."
    else:
        note = "200 pages a second are made anew, and 40 times a second somebody writes down the likes. That's all."
    old = f"{keep} s" if keep < 60 else f"{keep // 60} min"
    return {
        "results": [
            {"id": "reads", "label": "Reads, at the worst moment", "value": load, "text": f"{load}% of what it can do"},
            {"id": "row", "label": "Writes to the row of this dish", "value": row, "text": f"{row}% of what it can do"},
            {"id": "old", "label": "A price on the page can be out of date for", "value": keep, "text": old if keep else "no time"},
            {"id": "cost", "label": "More databases to pay for", "value": copies, "text": str(copies) if copies else "none"},
        ],
        "note": note,
    }
