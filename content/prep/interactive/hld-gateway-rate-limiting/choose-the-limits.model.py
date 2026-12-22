"""One made-up hour of login codes, run through real token buckets."""

PHONES, ASKS, ADDRESSES = 500, 100, 20  # the script: 500 numbers, 100 requests each, from 20 addresses
PAISE = 20
HOUR = 3600


class Bucket:
    def __init__(self, size, every):
        self.size, self.every, self.tokens, self.last = size, every, size, 0

    def ready(self, now):
        self.tokens = min(self.size, self.tokens + (now - self.last) / self.every)
        self.last = now
        return self.tokens >= 1


def customers():
    """(second, phone, address) for 1,000 people. The first 60 share one address."""
    asks = []
    for i in range(1000):
        times = 5 if i % 250 == 7 else 3 if i % 50 == 1 else 2 if i % 10 == 3 else 1
        first = (i * 47) % 3000
        address = "hostel" if i < 60 else f"home {i}"
        asks += [(first + 40 * n, i, address) for n in range(times)]
    return sorted(asks)


CUSTOMERS = customers()


def limiter(key, burst, refill):
    phones, addresses = {}, {}

    def allow(now, phone, address):
        checks = []
        if key in ("phone", "both"):
            checks.append(phones.setdefault(phone, Bucket(burst, refill)))
        if key == "address":
            checks.append(addresses.setdefault(address, Bucket(burst, refill)))
        if key == "both":
            checks.append(addresses.setdefault(address, Bucket(100, HOUR / 100)))
        if not all([c.ready(now) for c in checks]):
            return False
        for c in checks:
            c.tokens -= 1
        return True

    return allow


def run(key, burst, refill):
    # Every address of the script does the same thing, so one is enough: 25 numbers, 100 requests each.
    allow, sent = limiter(key, burst, refill), {}
    mine = PHONES // ADDRESSES
    for n in range(mine * ASKS):
        phone = n % mine
        if allow(n * HOUR / (mine * ASKS), phone, "script"):
            sent[phone] = sent.get(phone, 0) + 1
    texts = sum(sent.values()) * ADDRESSES

    allow, refused = limiter(key, burst, refill), set()
    for now, person, address in CUSTOMERS:
        if not allow(now, person, address):
            refused.add(person)
    hostel = sum(p < 60 for p in refused)

    bill, worst, share = round(texts * PAISE / 100), max(sent.values(), default=0), len(refused) / 10
    if share > 1 and hostel > len(refused) / 2:
        note = f"{hostel} of the 60 people in the hostel were refused. They share one address, so they share one bucket."
    elif share > 1:
        note = "Most of the people refused only asked a second time because the first text was slow."
    elif worst > 15 and key == "address":
        note = "One number can still get many texts, because nothing counts for each phone."
    elif worst > 15:
        note = "The refill decides this one. The attack lasts an hour, so what drips back matters more than the size."
    elif bill > 1000:
        note = "Each phone is safe, but 500 phones add up. Slow the script down as well."
    else:
        note = f"{len(refused)} of 1,000 real customers were refused at least once."
    return {
        "results": [
            {"id": "bill", "label": "What the attack costs in an hour", "value": bill, "text": f"₹{bill:,}"},
            {"id": "worst_phone", "label": "Most texts to one phone", "value": worst, "text": f"{worst}"},
            {"id": "refused", "label": "Real customers refused", "value": share, "text": f"{share:g}%"},
        ],
        "note": note,
    }
