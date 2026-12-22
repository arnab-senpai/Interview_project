def fewest(values, total):
    best = [0]
    for t in range(1, total + 1):
        few = float("inf")
        for value in values:
            if value <= t:
                few = min(few, best[t - value] + 1)
        best.append(few)
    return best[total] if best[total] < float("inf") else -1


def which_ones(values, total):
    best = [0]
    last = [None]
    for t in range(1, total + 1):
        few, piece = float("inf"), None
        for value in values:
            if value <= t and best[t - value] + 1 < few:
                few, piece = best[t - value] + 1, value
        best.append(few)
        last.append(piece)
    if best[total] == float("inf"):
        return []
    picked = []
    while total > 0:
        picked.append(last[total])
        total -= last[total]
    return picked
