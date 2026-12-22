def best_stretch(days):
    now = best = days[0]
    for i, d in enumerate(days[1:], start=1):
        now = max(d, now + d)
        best = max(best, now)
    return best
