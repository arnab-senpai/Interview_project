from collections import Counter

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def week(text):
    mask = 0
    for day in text.split():
        mask |= 1 << DAYS.index(day)
    return mask


def never_meet(riders):
    weeks = Counter(week(r) for r in riders)
    pairs = weeks[0] * (weeks[0] - 1) // 2
    for a in weeks:
        for b in weeks:
            if a < b and a & b == 0:
                pairs += weeks[a] * weeks[b]
    return pairs
