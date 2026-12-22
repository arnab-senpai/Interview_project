"""Three bad nights: a machine freezes, a machine dies, and an answer from the bank gets lost."""

RIDERS = 20_000
WAIT = {"none": 0, "short": 30, "long": 600}


def run(lock, guard, unfinished):
    # A number is only worth something if a lock gives it out.
    guarded = guard == "row" or (guard == "number" and lock != "none")
    if guarded:
        frozen = 0
    elif lock == "none":
        frozen = RIDERS            # all machines pay everyone
    else:
        frozen = 212 if lock == "short" else 40   # the long lock only fails for a very long freeze
    twice = frozen + (1 if unfinished == "new" else 0)
    never = 1 if unfinished == "leave" else 0
    wait = WAIT[lock]
    if not guarded and lock == "none":
        note = "Three machines, and each of them pays everybody." if guard == "nothing" else "Without a lock nobody gives out numbers, so there's nothing to check. Each machine pays everybody."
    elif not guarded:
        note = "The lock ends while a machine is frozen, and it doesn't know. A longer time only makes that rarer, and after a crash everybody waits longer."
    elif unfinished == "leave":
        note = "Nobody is paid twice. But a machine died in the middle of one rider, and nobody ever looks at that row again."
    elif unfinished == "new":
        note = "The bank had done the transfer, and only its answer was lost. A new transfer pays this rider twice."
    elif wait > 60:
        note = "All is right, but after a crash everything stands still for ten minutes."
    elif lock == "none":
        note = "No lock at all. One row for each rider and day, and the bank recognises a transfer that it already has."
    else:
        note = "The lock makes sure that usually only one machine works. The check makes sure that it's right even if there are two."
    return {
        "results": [
            {"id": "twice", "label": "Riders paid twice", "value": twice, "text": f"{twice:,}" if twice else "nobody"},
            {"id": "never", "label": "Riders never paid", "value": never, "text": str(never) if never else "nobody"},
            {"id": "wait", "label": "Standstill after a crash", "value": wait, "text": {0: "none", 30: "30 s", 600: "10 min"}[wait]},
        ],
        "note": note,
    }
