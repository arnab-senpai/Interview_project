"""One month: one crash, one copy that is down for ten minutes, five network pauses of 5 s. Made-up numbers."""

ORDERS, LAG = 21, 0.5  # orders a second at dinner, seconds a copy is behind
TAKE_OVER = 40         # seconds to choose a copy, start it and tell every server
COPY_DOWN, PAUSES, PAUSE = 600, 5, 5


def run(confirm, detect, fence):
    silence = {"hand": 240, "slow": 20, "fast": 2}[detect]
    needless = PAUSES if silence < PAUSE else 0  # a leader that was alive is replaced
    failovers = 1 + needless
    lost = round(ORDERS * LAG) * failovers if confirm == "leader" else 0
    stopped = failovers * (silence + (TAKE_OVER if detect != "hand" else 0))
    if confirm == "both":
        stopped += COPY_DOWN
    split = 0 if fence == "yes" else 25 * failovers
    if confirm == "both":
        note = "One copy was broken for ten minutes, and the leader waited for it. A copy that should make you safer closed the shop."
    elif needless:
        note = "Five times the network was only slow for a moment, and each time a healthy leader was replaced."
    elif lost:
        note = f"{lost} customers paid, and read \"saved\". No machine that is still alive knows their orders."
    elif stopped > 90:
        note = "Four minutes until someone was sure enough to press the button. That's quick for a person at 8:20 p.m."
    elif split:
        note = "The old leader came back and still took orders for a while. Now two databases disagree."
    else:
        note = "About a minute without orders, once in the month. Nothing was lost."
    text = f"{stopped} s" if stopped < 120 else f"{stopped / 60:.0f} min"
    return {
        "results": [
            {"id": "lost", "label": "Orders lost, although the app said \"saved\"", "value": lost, "text": str(lost)},
            {"id": "stopped", "label": "Time without any orders", "value": stopped, "text": text},
            {"id": "split", "label": "Orders taken by the wrong leader", "value": split, "text": str(split)},
        ],
        "note": note,
    }
