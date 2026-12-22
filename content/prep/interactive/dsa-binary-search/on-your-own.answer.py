def trips(weights, capacity):
    count, load = 1, 0
    for w in weights:
        if load + w > capacity:
            count, load = count + 1, 0
        load += w
    return count


def min_capacity(weights, days):
    lo, hi = max(weights), sum(weights)
    while lo < hi:
        mid = (lo + hi) // 2
        if trips(weights, mid) <= days:
            hi = mid
        else:
            lo = mid + 1
    return lo
