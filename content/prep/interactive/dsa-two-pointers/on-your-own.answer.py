def biggest_banner(poles):
    lo, hi = 0, len(poles) - 1
    best = 0
    while lo < hi:
        best = max(best, (hi - lo) * min(poles[lo], poles[hi]))
        if poles[lo] < poles[hi]:
            lo += 1
        else:
            hi -= 1
    return best
