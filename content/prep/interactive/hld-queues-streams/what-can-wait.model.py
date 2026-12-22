"""One checkout with six steps. The times are from the lesson; the losses are for one restart at dinner."""

SAVE, OTHERS = 40, 120 + 150 + 400 + 60 + 80


def run(save, others, way):
    wait = 5 + (SAVE if save == "before" else 0) + (OTHERS if others == "before" else 0)
    failing = 100 if others == "before" else 0
    in_memory = way == "thread" and "after" in (save, others)
    lost = 60 if in_memory else 0
    lies = 100 if save == "after" else 0
    if lies:
        note = "The app says \"ordered\" before the order is saved. If it can't be saved, because the dish is sold out or the card is refused, the customer has read something that isn't true."
    elif failing:
        note = "Checkout is as slow as all steps together, and it fails as soon as one of them fails."
    elif lost:
        note = "Fast. But the open jobs are only in the server's memory, and at each restart they're gone. Nobody even knows which ones."
    else:
        note = "Only one step is needed for an honest \"ordered\". The rest is on the spike, and it survives a restart."
    return {
        "results": [
            {"id": "wait", "label": "The customer waits", "value": wait, "text": f"{wait} ms"},
            {"id": "failing", "label": "Orders that fail while SMS is down", "value": failing, "text": "all" if failing else "none"},
            {"id": "lost", "label": "Jobs lost when a server restarts", "value": lost, "text": f"about {lost}" if lost else "none"},
            {"id": "lies", "label": "\"Ordered\" is said too early", "value": lies, "text": "yes" if lies else "no"},
        ],
        "note": note,
    }
