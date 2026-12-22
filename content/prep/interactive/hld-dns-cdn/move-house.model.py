"""The worst case after an address changes, and what a short memory costs. Made-up numbers."""

VISIT = 300  # seconds a normal visit lasts, with a request every few seconds


def span(seconds):
    if seconds < 180:
        return f"{seconds} s"
    if seconds < 7200:
        return f"{seconds / 60:g} min"
    return f"{seconds / 3600:.1f} hours"


def run(ttl, change):
    outage = change + ttl
    lookups = max(1, VISIT // ttl)
    if outage > 7200:
        note = "The record was right after a moment. Some phones will only notice tomorrow."
    elif outage > 300:
        note = "Changing the record is the small part. Most of the wait is people who still remember the old address."
    elif lookups > 5:
        note = "The move is quick, but every phone asks for the address again and again, and each time somebody waits."
    else:
        note = "In the worst case, someone looked the address up one second before you changed it."
    return {
        "results": [
            {"id": "outage", "label": "Longest time a customer is cut off", "value": outage, "text": span(outage)},
            {"id": "lookups", "label": "Lookups during a visit of 5 minutes", "value": lookups, "text": str(lookups)},
        ],
        "note": note,
    }
