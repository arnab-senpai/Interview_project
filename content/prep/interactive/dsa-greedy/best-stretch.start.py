def best_stretch(days):
    now = 0
    best = 0
    for i, d in enumerate(days):
        now += d
        best = max(best, now)
    return best
