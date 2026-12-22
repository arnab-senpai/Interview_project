def hours_at(piles, k):
    hours = 0
    for pile in piles:
        hours += (pile + k - 1) // k
    return hours


def min_speed(piles, h):
    lo, hi = 1, max(piles)   # the slowest and the fastest speed
    while lo < hi:
        mid = (lo + hi) // 2
        if hours_at(piles, mid) <= h:
            hi = mid
        else:
            lo = mid + 1
    return lo
