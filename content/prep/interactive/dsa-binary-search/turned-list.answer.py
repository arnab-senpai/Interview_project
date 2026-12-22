def earliest(times):
    lo, hi = 0, len(times)
    while lo < hi:
        mid = (lo + hi) // 2
        if times[mid] <= times[-1]:
            hi = mid
        else:
            lo = mid + 1
    return times[lo]
