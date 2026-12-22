"""Ten servers with one slow or broken among them, replayed with made-up traffic."""

import random

SERVERS, GAP = 10, 1.5  # a request every 1.5 ms


def choose(rule, i, open_now, rnd):
    if rule == "turns":
        return i % SERVERS
    if rule == "random":
        return rnd.randrange(SERVERS)
    if rule == "two":
        a, b = rnd.sample(range(SERVERS), 2)
        return a if len(open_now[a]) <= len(open_now[b]) else b
    fewest = min(len(q) for q in open_now)
    return rnd.choice([s for s in range(SERVERS) if len(open_now[s]) == fewest])


def replay(rule, first_ms, requests):
    """Server 0 needs first_ms for a request, and the others 10 ms. Returns the waits and server 0's share."""
    rnd = random.Random(3)
    ready, open_now, waits, first = [0.0] * SERVERS, [[] for _ in range(SERVERS)], [], 0
    for i in range(requests):
        now = i * GAP
        for s in range(SERVERS):
            q = open_now[s]
            while q and q[0] <= now:
                q.pop(0)
        s = choose(rule, i, open_now, rnd)
        ready[s] = max(now, ready[s]) + (first_ms if s == 0 else 10) * rnd.uniform(0.8, 1.2)
        open_now[s].append(ready[s])
        waits.append(ready[s] - now)
        first += s == 0
    return sorted(waits), first / requests


RULES = ("turns", "random", "two", "least")
SLOW = {r: replay(r, 50, 6000)[0][int(6000 * 0.99)] for r in RULES}
BROKEN = {r: replay(r, 2, 4000)[1] for r in RULES}
MINUTES = 5 * 60 * 670  # requests in five minutes


def run(rule, check):
    p99 = round(SLOW[rule])
    share = BROKEN[rule]
    # Its other nine colleagues are fine, and it has its own password problem. So it can't reach the database.
    failed = {"none": round(MINUTES * share, -2), "alive": round(MINUTES * share, -2),
              "database": round(10 * 670 * share, -1), "errors": 5}[check]
    hiccup = 10 * 400 if check == "database" else 0
    if p99 > 200:
        note = "The slow server gets as much work as the others, and its queue only grows."
    elif check == "alive":
        note = "\"Are you running?\" Yes, it is. It just can't answer anything."
    elif check == "none":
        note = f"The broken server is done at once, so it looks free. It gets {share:.0%} of all requests, and a fair share would be 10%."
    elif hiccup:
        note = "For ten seconds the database was away, so all ten servers looked sick at once, and all ten were taken out."
    else:
        note = "Five customers saw an error. Then the server was out."
    return {
        "results": [
            {"id": "p99", "label": "Slow server: the slowest 1 in 100 waits", "value": p99, "text": f"{p99:,} ms"},
            {"id": "failed", "label": "Broken server: failed requests in 5 minutes", "value": failed, "text": f"{int(failed):,}"},
            {"id": "hiccup", "label": "Database problem: menu pages refused", "value": hiccup, "text": f"{hiccup:,}"},
        ],
        "note": note,
    }
