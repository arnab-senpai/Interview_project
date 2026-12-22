"""1,000 coupons, 5,000 taps in the same moment. A simple model of PostgreSQL with made-up times."""

CAP, TAPS = 1000, 5000


def run(check, level, retry):
    # How long the counter row is held: one statement, or a lock over two more trips to the database.
    hold_ms = {"app": 1, "lock": 3, "atomic": 1}[check]
    extra = 137 if check == "app" and level != "ser" else 0
    # Above read committed, a transaction that waited for a changed row is stopped. So is one of two that depend on each other.
    stopped = 0 if level == "rc" or extra else 1800
    errors = stopped if retry == "no" else 0
    seconds = CAP * hold_ms / 1000 * (2.5 if stopped and retry == "yes" else 1)
    if extra and level == "rr":
        note = "Everyone has a fixed picture, and in many pictures the count is 999. They write different rows, so nobody notices."
    elif extra:
        note = "Between reading and writing, others read the same number."
    elif errors:
        note = "The limit holds. But the database stopped many transactions, and nobody tried them again."
    elif seconds > 2 and stopped:
        note = "Right in the end, but many transactions had to run more than once."
    elif seconds > 2:
        note = "Right, but each customer holds the row while the app thinks, and everybody else waits in line."
    else:
        note = "The row is held for one short statement. Whoever comes too late changes no row."
    return {
        "results": [
            {"id": "extra", "label": "Coupons too many", "value": extra, "text": str(extra)},
            {"id": "errors", "label": "Customers who see an error", "value": errors, "text": f"{errors:,}"},
            {"id": "seconds", "label": "All 1,000 coupons are given out after", "value": seconds, "text": f"{seconds:g} s"},
        ],
        "note": note,
    }
