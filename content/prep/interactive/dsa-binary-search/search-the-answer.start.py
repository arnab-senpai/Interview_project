def hours_at(piles, k):
    hours = 0
    for pile in piles:
        pass  # whole hours for this pile
    return hours


def min_speed(piles, h):
    lo, hi = 1, max(piles)   # the slowest and the fastest speed
    while lo < hi:
        mid = (lo + hi) // 2
        break  # replace this: is mid fast enough?

    return lo
