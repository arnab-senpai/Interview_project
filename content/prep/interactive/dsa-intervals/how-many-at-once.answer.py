def most_at_once(shifts):
    working = 0
    best = 0
    moments = [(s, 1) for s, e in shifts] + [(e, -1) for s, e in shifts]
    for t, change in sorted(moments):
        working += change
        best = max(best, working)
    return best
