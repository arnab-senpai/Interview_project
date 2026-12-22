"""One evening with 10,000 orders. Shares and times are planning numbers for a made-up app."""

LATE = {"never": 0, "short": 38, "long": 2}   # % of good orders given up too early
WAIT = {"never": 7 * 24 * 60, "short": 1, "long": 4}  # minutes until the last forgotten order ends


def span(minutes):
    return f"{minutes} min" if minutes < 60 else f"{minutes // 1440} days"


def run(money, when, limit):
    unpaid = 300 if when == "after" else 0   # 3 of 100 cards are refused
    if when == "after":
        back = 0
    elif money == "take":
        back = 5 * 1440 + (WAIT[limit] if limit == "never" else 0)
    else:
        back = WAIT[limit] + 1 if limit != "never" else WAIT[limit]
    late = LATE[limit]
    if unpaid:
        note = "The restaurant is already cooking when 3 of 100 cards are refused. Food can't be un-cooked."
    elif limit == "never":
        note = "If nobody looks at the tablet, the order hangs, and the customer's money hangs with it, until the bank lets it go."
    elif money == "take":
        note = "The money was really taken, so it has to be sent back. That needs days, and each time a call to support."
    elif late > 3:
        note = "Most restaurants need more than 20 seconds. You cancel orders that they'd have been glad to cook."
    else:
        note = "What can fail comes first and is easy to take back. Only then does the restaurant begin to cook."
    return {
        "results": [
            {"id": "unpaid", "label": "Meals cooked that nobody pays for", "value": unpaid, "text": f"{unpaid} an evening" if unpaid else "none"},
            {"id": "back", "label": "A declined customer has the money after", "value": back, "text": span(back) if back else "was never held"},
            {"id": "late", "label": "Good orders given up too early", "value": late, "text": f"{late}%" if late else "none"},
        ],
        "note": note,
    }
