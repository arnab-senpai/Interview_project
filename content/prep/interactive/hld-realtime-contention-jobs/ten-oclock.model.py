"""100,000 people want 1,000 phones at the same moment. Rough, made-up numbers."""

PEOPLE, PHONES, PATIENCE = 100000, 1000, 2     # patience: seconds until most have given up or pressed again
SERVERS = 20000                                # requests a second for all web servers
SAME_NUMBER = {"look": 1000, "update": 1000, "memory": 100000}


def run(door, count, hold):
    arrive = PEOPLE / PATIENCE if door == "open" else 500
    through = min(SERVERS, SAME_NUMBER[count])
    errors = round(100 * max(0, 1 - through / arrive))
    over = {"open": 340, "queue": 12}[door] if count == "look" else 0
    angry = 420 if hold == 0 else 0
    unsold = {0: 0, 10: 8, 180: 230}[hold]
    if over:
        note = f"{over} phones were sold that don't exist. Between looking and writing, somebody else got in."
    elif errors > 1:
        note = f"{errors} of 100 people saw an error, and pressed again at once. That made it even worse."
    elif angry:
        note = "420 people typed in their card number, and then read that the phone was gone."
    elif unsold > 20:
        note = "At noon, 230 phones were still lying in the baskets of people who had long gone."
    else:
        note = "After two seconds, all phones are held. After ten minutes, the few that weren't paid for go to the next in the queue."
    return {
        "results": [
            {"id": "over", "label": "Phones sold that don't exist", "value": over, "text": str(over) if over else "none"},
            {"id": "errors", "label": "People who see an error page", "value": errors, "text": f"{errors}%" if errors else "none"},
            {"id": "angry", "label": "People who pay and get nothing", "value": angry, "text": str(angry) if angry else "none"},
            {"id": "unsold", "label": "Phones not sold after an hour, although people want them", "value": unsold, "text": str(unsold) if unsold else "none"},
        ],
        "note": note,
    }
