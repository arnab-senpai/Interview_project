"""How much photo traffic reaches Mumbai. A simple model of caches with a time limit, with made-up numbers."""

PHOTOS, PLACES, BYTES = 200_000, 40, 60_000
REQUESTS = 200_000_000  # a day: 2 million visits with 100 photos each
DAY = 86_400
MENU = 60  # the menu, which holds the names, is kept for a minute


def misses(requests, seconds):
    """Requests a day that find no copy, if requests come at random and each miss makes a new copy."""
    return requests / (1 + requests * seconds / DAY)


def run(max_age, name, shield):
    at_edge = misses(REQUESTS / PHOTOS / PLACES, max_age) * PLACES  # for one photo, from all places
    fetched = misses(at_edge, max_age) if shield == "yes" else at_edge
    terabytes = fetched * PHOTOS * BYTES / 1e12
    stale = MENU / 60 if name == "new" else max_age / 60
    rush = 30 * (1 if shield == "yes" else PLACES)
    if stale > 2 and max_age >= DAY:
        note = "Nobody tells the edge that the photo changed. It keeps giving out the old one until its time is up."
    elif terabytes > 1:
        note = "The copies get old before many people can use them, so the same photos are fetched again and again."
    elif stale > 2:
        note = "A few minutes of the old photo. Marketing said now."
    elif rush > 100:
        note = "Thirty new photos, and 40 places ask for each of them in the same minute."
    else:
        note = "A new photo has a new name, so no edge has an old copy of it."
    days = stale / 1440
    when = f"{stale:g} min" if stale < 60 else "1 day" if days == 1 else f"{days:g} days"
    amount = f"{terabytes:.1f} TB" if terabytes >= 0.1 else "under 0.1 TB"
    return {
        "results": [
            {"id": "terabytes", "label": "Photos that Mumbai sends in a day", "value": round(terabytes, 3), "text": amount},
            {"id": "stale", "label": "A new photo shows up everywhere after", "value": stale, "text": when},
            {"id": "rush", "label": "Requests to Mumbai when 30 new photos go live", "value": rush, "text": f"{rush:,}"},
        ],
        "note": note,
    }
