"""A fifth cache server joins four. 4,000 menus are really placed, before and after."""

import hashlib
from bisect import bisect_left
from functools import lru_cache

MENUS = 4000
HOT = 0.20   # share of all requests that want the chef's menu
MISS = 0.03  # misses on a normal evening


def place(text):
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:4], "big")


PLACES = [place(f"menu {k}") for k in range(MENUS)]


@lru_cache(None)
def homes(rule, servers, copies):
    if rule == "mod":
        return tuple(p % servers for p in PLACES)
    ring = sorted((place(f"cache {s} {n}"), s) for s in range(servers) for n in range(copies))
    spots = [p for p, _ in ring]
    return tuple(ring[bisect_left(spots, p) % len(ring)][1] for p in PLACES)


def run(rule, copies, hot):
    before, after = homes(rule, 4, copies), homes(rule, 5, copies)
    moved = sum(a != b for a, b in zip(before, after)) / MENUS
    load = (MISS + (1 - MISS) * moved) / MISS
    share = max((1 - HOT) * after.count(s) / MENUS + (HOT / hot if s < hot else 0) for s in range(5)) * 5
    if rule == "mod":
        note = f"{round(100 * moved)} of 100 menus are suddenly looked for on another server, and they aren't there."
    elif copies < 200 and share > 1.4:
        note = "Few menus move, and only to the new server. But with so few places on the ring, the pieces are very unequal."
    elif hot == 1:
        note = "The menus are spread evenly. But the chef's menu is on one server, with a fifth of all visitors."
    else:
        note = "Only the new server starts empty, the pieces are about equal, and two servers share the chef's visitors."
    return {
        "results": [
            {"id": "moved", "label": "Menus that have to be loaded again", "value": round(100 * moved), "text": f"{round(100 * moved)}%"},
            {"id": "load", "label": "Load of the database at 7:56", "value": round(10 * load), "text": f"{load:.0f} × the usual"},
            {"id": "busiest", "label": "Load of the busiest cache server", "value": round(100 * share), "text": f"{share:.1f} × the average"},
        ],
        "note": note,
    }
