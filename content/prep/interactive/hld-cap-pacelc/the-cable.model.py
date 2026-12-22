"""Customers in Kolkata: a normal day, and one hour without a line to Mumbai. Made-up numbers."""

NEAR, FAR = 12, 60                               # ms to the copy nearby, and to Mumbai
SHARE = {"coupon": 4, "menu": 90, "address": 6}  # percent of all requests


def run(coupon, menu, address):
    twice = 0 if coupon == "mumbai" else 130
    far = {"coupon": coupon == "mumbai", "menu": menu == "mumbai", "address": address == "mumbai"}
    closed = sum(SHARE[k] for k in far if far[k])
    wait = round(sum(SHARE[k] * (FAR if far[k] else NEAR) for k in far) / 100)
    missing = 400 if address == "near" else 0
    if twice:
        note = "During the cut, both cities said yes to the same coupons. Somebody has to pay for it, and nobody can take it back."
    elif menu == "mumbai":
        note = "For an hour, nobody in Kolkata could even read a menu. And on every normal day, they all wait five times as long as they need to."
    elif missing:
        note = "Asha changed her address and saw the old one half a second later. So she typed it in again."
    elif far["address"]:
        note = "It's right, but during the cut, nobody can see their own address, although it almost never changes."
    else:
        note = "Only the coupons have to wait for the line. Almost everything else goes on, and it's quick on normal days."
    return {
        "results": [
            {"id": "twice", "label": "Coupons used in both cities during the cut", "value": twice, "text": str(twice) if twice else "none"},
            {"id": "closed", "label": "Requests turned away during the cut", "value": closed, "text": f"{closed}%"},
            {"id": "missing", "label": "People a day who don't see their own change", "value": missing, "text": str(missing) if missing else "none"},
            {"id": "wait", "label": "Average wait on a normal day", "value": wait, "text": f"{wait} ms"},
        ],
        "note": note,
    }
