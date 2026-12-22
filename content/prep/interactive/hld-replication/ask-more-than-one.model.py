"""Three machines, no leader. Every possible choice of machines is tried."""

from itertools import combinations

N = 3


def run(w, r):
    pairs = [(set(a), set(b)) for a in combinations(range(N), w) for b in combinations(range(N), r)]
    stale = round(100 * sum(not a & b for a, b in pairs) / len(pairs))
    writes, reads = (100 if k > N - 1 else 0 for k in (w, r))
    if stale:
        note = f"The write is on {w} of 3 machines, and you ask {r}. In {stale} of 100 cases you ask only machines that haven't heard of it."
    elif writes or reads:
        note = "Always the newest value. But you need all three machines, so one broken machine stops everything."
    else:
        note = "Whichever two you ask, one of them has the newest value. And any one machine may be broken."
    return {
        "results": [
            {"id": "stale", "label": "Reads that can get an old value", "value": stale, "text": f"{stale}%" if stale else "none"},
            {"id": "writes", "label": "Writes refused with one machine broken", "value": writes, "text": "all" if writes else "none"},
            {"id": "reads", "label": "Reads refused with one machine broken", "value": reads, "text": "all" if reads else "none"},
        ],
        "note": note,
    }
