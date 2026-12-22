"""Minutes in a month in which orders fail. Made-up numbers, chosen to show what adds up."""

MONTH = 30 * 24 * 60
SINGLE = 90          # minutes a month in which one server of a service is down


def run(servers, tips, pay, release):
    broken = SINGLE if servers == 1 else round(MONTH * (SINGLE / MONTH) ** servers + 2, 1)  # 2: switching over
    needed = 3 + (tips == "wait")
    parts = {
        "broken servers": broken * needed,
        "bad new versions": 45 if release == "all" else 6,
        "the payment company": 60 if pay == "one" else 5,
        "the tips": 25 if tips == "wait" else 0,          # it's slow now and then, besides broken servers
    }
    down = round(sum(parts.values()))
    cost = 4 * servers * 25000 + (40000 if pay == "two" else 0) + (10000 if release == "few" else 0)
    worst = max(parts, key=parts.get)
    if down <= 43 and cost > 260000:
        note = "The promise is kept, but half of the servers have nothing to do."
    elif down <= 43:
        note = "Every part may have a bad moment now, and orders still go through."
    else:
        note = f"The largest part comes from {worst}: {parts[worst]:.0f} minutes. Start there."
    return {
        "results": [
            {"id": "down", "label": "Minutes a month without orders", "value": down, "text": f"{down} minutes"},
            {"id": "cost", "label": "Cost a month", "value": cost, "text": f"Rs {cost / 100000:.1f} lakh"},
        ],
        "note": note,
    }
