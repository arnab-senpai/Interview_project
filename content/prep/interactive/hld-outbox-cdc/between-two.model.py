"""Really plays one order for each moment at which a program could die, and counts what goes wrong."""


def play(way, mark, receiver, crash):
    """Runs one order. The program dies before step number `crash`, and then starts again."""
    saved, refused, note, sent, heard = False, crash == "refused", False, False, []
    steps = {
        "save": ["save", "publish"], "publish": ["publish", "save"], "outbox": ["both"],
    }[way]
    for n, step in enumerate(steps):
        if crash == ("order", n):
            break
        if step in ("save", "both") and refused:
            break
        saved = saved or step in ("save", "both")
        note = note or step == "both"
        if step == "publish":
            heard.append("order")
    if note:
        todo = ["publish", "mark"] if mark == "after" else ["mark", "publish"]
        for attempt in range(2):
            if sent:
                break
            for n, step in enumerate(todo):
                if attempt == 0 and crash == ("relay", n):
                    break
                if step == "publish":
                    heard.append("order")
                else:
                    sent = True
    # The receiver dies once after cooking and before its bookmark moves, so the event comes again.
    if heard and crash == "receiver":
        heard.append("order")
    cooked = min(1, len(heard)) if receiver == "ids" else len(heard)
    return saved and not heard, bool(heard) and not saved, cooked > 1


CRASHES = [None, "refused", ("order", 0), ("order", 1), ("relay", 0), ("relay", 1), "receiver"]


def run(way, mark, receiver):
    lost, ghosts, twice = (sum(x) for x in zip(*(play(way, mark, receiver, c) for c in CRASHES)))
    if way == "save":
        note = "If it dies after the first write, the order is saved and nobody hears about it."
    elif way == "publish":
        note = "The event is out before the order is safe. If the database then says no, food is cooked for nobody."
    elif lost:
        note = "Order and to-do are always together. But the to-do is crossed out before the event is sent, and in between it dies."
    elif twice:
        note = "Nothing gets lost any more. But when it isn't sure, it sends again, and the kitchen cooks again."
    else:
        note = "One write for both, cross it out only when it's sent, and the kitchen knows what it has already seen."

    def times(n):
        return f"in {n} of {len(CRASHES)} runs" if n else "never"

    return {
        "results": [
            {"id": "lost", "label": "The restaurant never hears of an order", "value": lost, "text": times(lost)},
            {"id": "ghosts", "label": "Food for an order that doesn't exist", "value": ghosts, "text": times(ghosts)},
            {"id": "twice", "label": "The same order is cooked twice", "value": twice, "text": times(twice)},
        ],
        "note": note,
    }
