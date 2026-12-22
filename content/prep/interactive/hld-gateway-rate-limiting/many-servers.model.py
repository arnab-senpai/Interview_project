"""Thirteen gateways and one limit of 3, first under attack and then with Redis down for five minutes. Made-up numbers."""

SERVERS, LIMIT = 13, 3
OUTAGE = 300  # seconds
SCRIPT = 10   # login codes the script asks for each second
MENUS = 2000  # menu pages a second at dinner
LOGINS = 900  # customers who want to log in during the outage


def texts_sent(count):
    """The script hits all 13 gateways at the same moment, ten times over."""
    if count == "local":
        seen = [0] * SERVERS
        sent = 0
        for _ in range(10):
            for s in range(SERVERS):
                if seen[s] < LIMIT:
                    seen[s] += 1
                    sent += 1
        return sent
    shared = sent = 0
    for _ in range(10):
        if count == "atomic":
            for _s in range(SERVERS):
                if shared < LIMIT:
                    shared += 1
                    sent += 1
        else:  # all 13 read before any of them adds one
            read = shared
            if read < LIMIT:
                shared += SERVERS
                sent += SERVERS
    return sent


def run(count, login_down, menu_down):
    uses_redis = count != "local"
    burst = texts_sent(count)
    bill = SCRIPT * OUTAGE * 20 // 100 if uses_redis and login_down == "open" else 0
    menus = MENUS * OUTAGE if uses_redis and menu_down == "closed" else 0
    logins = LOGINS if uses_redis and login_down == "closed" else 0
    if not uses_redis:
        note = "Without Redis, an outage changes nothing. But each gateway allows 3 of its own, and the limit grows with every server you add."
    elif count == "read_write":
        note = "At worst, all 13 gateways read the count before any of them adds to it. Each one sees room and sends."
    elif menus:
        note = "Nobody could look at a menu for five minutes at dinner, to stop a scraper."
    elif bill:
        note = "For five minutes the script had no limit at all, and every text costs money."
    else:
        note = "New logins wait for five minutes. Customers who are already logged in can still order."
    return {
        "results": [
            {"id": "burst", "label": "Texts to one phone. The limit is 3", "value": burst, "text": str(burst)},
            {"id": "outage_bill", "label": "Cost of the script while Redis is down", "value": bill, "text": f"₹{bill:,}"},
            {"id": "menus_refused", "label": "Menu pages refused while Redis is down", "value": menus, "text": f"{menus:,}"},
            {"id": "logins_refused", "label": "Customers who can't log in while Redis is down", "value": logins, "text": f"{logins:,}"},
        ],
        "note": note,
    }
