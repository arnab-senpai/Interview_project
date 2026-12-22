"""40,000 phones on the tracking screen at dinner. Planning numbers, not measurements."""

WATCHERS = 40_000
NEWS = 1 / 5 + 6 / 2100  # for each order and second: a position every 5 s, and 6 changes of status in 35 minutes
LIFT = 40                # seconds without a signal
RESTART = 20_000         # lines on the server that is restarted
EVERY = {"poll2": 2, "poll10": 10, "poll30": 30}


def run(way, resume, wait):
    if way in EVERY:
        requests, late = WATCHERS / EVERY[way], EVERY[way]
        missed = 0  # each answer holds the order as it is now
        storm = round(requests)
    else:
        requests = WATCHERS * NEWS if way == "long" else 0
        late = 0
        missed = 0 if resume == "yes" else round(LIFT * NEWS)
        storm = RESTART if wait == "fixed" else round(RESTART / 30)
    requests = round(requests)
    if way in EVERY and late > 2:
        note = "Fewer questions, but the rider's dot jumps, and \"delivered\" comes when the food is already on the table."
    elif way in EVERY:
        note = "About 6 of 10 answers say \"nothing new\". And each one costs a login check and a database read."
    elif way == "long":
        note = "News arrives at once. But there's news about every 5 seconds, and each piece costs a whole new request."
    elif missed:
        note = f"In the lift, {missed} messages were sent to nobody. The phone doesn't even know that it missed them."
    elif storm > 1000:
        note = "After the restart, 20,000 phones wait exactly 3 seconds. Then they all come back in the same second."
    elif way == "ws":
        note = "It works. But connecting again and catching up is code that you write yourself, and this phone has nothing to say."
    else:
        note = "The phone listens, the server speaks, and a browser connects again by itself."
    return {
        "results": [
            {"id": "requests", "label": "Requests to the servers", "value": requests, "text": f"{requests:,} a second"},
            {"id": "late", "label": "News can be late by", "value": late, "text": f"{late} s" if late else "almost nothing"},
            {"id": "missed", "label": "Messages lost in the lift", "value": missed, "text": str(missed)},
            {"id": "storm", "label": "Busiest second after a restart", "value": storm, "text": f"{storm:,} requests"},
        ],
        "note": note,
    }
