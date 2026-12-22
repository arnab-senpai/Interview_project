"""An evening when payments take 30 seconds, and a normal one. Made-up numbers, run through Little's law."""

WORKERS, OTHERS = 200, 75  # the other pages need 1,500 requests a second x 0.05 s
PAYMENTS, SLOW = 21, 30.0
HICCUP = 2.0  # percent of payments on a normal evening that a short network problem hits


def run(timeout, retry, pool):
    limit = min(SLOW, float(timeout)) if timeout != "none" else SLOW
    # Without a limit, the answer comes after 30 seconds, so nothing is tried again.
    tries = 1 if timeout == "none" else {"never": 1, "three": 4, "once": 2}[retry]
    waiting = PAYMENTS * limit * tries
    if pool == "own":
        waiting = min(waiting, 40)
    busy = round(OTHERS + waiting)
    wait = limit * tries + (1 if retry == "once" and tries == 2 else 0)
    # A limit of 0.3 s cuts off the slower half of all good payments.
    fails = 50.0 if timeout == "0.3" else HICCUP
    normal = fails if tries == 1 and (retry == "never" or timeout == "none") else round(100 * (fails / 100) ** tries, 2)
    if busy > WORKERS:
        note = f"The payments want {round(waiting)} workers. The carts and the tracking get nothing, although they're fine."
    elif timeout == "0.3":
        note = "0.3 seconds is the normal time, so about half of the good payments get cut off."
    elif wait > 6:
        note = "The other pages are alive. But a customer who pays looks at a spinner until they give up."
    elif normal > 1:
        note = "Tonight is fine. But on every normal evening, 2 of 100 payments fail because of a hiccup that one more try would repair."
    elif busy > 180:
        note = "It just about works. One more small problem, and everything stands still."
    else:
        note = "Payments don't work tonight, and the customers are told so quickly. Everything else is fine."
    return {
        "results": [
            {"id": "busy", "label": "Workers needed tonight, of 200", "value": busy, "text": f"{busy}"},
            {"id": "wait", "label": "A customer who pays tonight waits", "value": wait, "text": f"{wait:g} s"},
            {"id": "normal", "label": "Payments that fail on a normal evening", "value": normal, "text": f"{normal:g}%" if normal >= 0.01 else "almost none"},
        ],
        "note": note,
    }
