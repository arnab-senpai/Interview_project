def first_at_or_after(times, t):
    lo, hi = 0, len(times)   # the answer is from lo to hi
    while lo < hi:
        mid = (lo + hi) // 2
        if times[mid] >= t:
            hi = mid
        else:
            lo = mid + 1
    return lo
