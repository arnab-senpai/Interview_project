def longest_streak(days):
    have = set(days)
    best = 0
    for d in have:
        if d - 1 in have:
            continue  # not the start of a run
        length = 1
        while d + length in have:
            length += 1
        best = max(best, length)
    return best
