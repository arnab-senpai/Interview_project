"""60,000 open lines: heartbeats, and one server that dies. Planning numbers, not measurements."""

LINES = 60_000
LIMIT = 60  # seconds of silence before the load balancer closes a line


def run(heartbeat, servers):
    every = None if heartbeat == "none" else int(heartbeat)
    beats = LINES // every if every else 0
    cut = 0 if every and every < LIMIT else LINES // 4  # a quarter of the orders are quiet for a minute or more
    load = LINES // (servers - 1)
    if cut:
        note = "The load balancer thinks that quiet lines are dead and closes them. The phones connect again, and again."
    elif beats > 5000:
        note = "Safe, but the servers now spend their time on saying \"I'm still here\"."
    elif load > 20_000:
        note = f"When one server dies, the others get {load:,} lines each. That's more than they can hold, so the next one falls."
    elif servers > 5:
        note = "It works, and half of these servers have nothing to do."
    else:
        note = "One server can die at dinner, and the rest are full but alive."
    return {
        "results": [
            {"id": "cut", "label": "Quiet lines that get closed", "value": cut, "text": f"{cut:,}"},
            {"id": "beats", "label": "Heartbeats", "value": beats, "text": f"{beats:,} a second"},
            {"id": "load", "label": "Lines on each server after one dies", "value": load, "text": f"{load:,}"},
            {"id": "servers", "label": "Servers you pay for", "value": servers, "text": str(servers)},
        ],
        "note": note,
    }
