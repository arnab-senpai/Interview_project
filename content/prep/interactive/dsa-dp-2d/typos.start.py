def edits(typed, dish):
    best = [[0] * (len(dish) + 1) for _ in range(len(typed) + 1)]
    for r in range(len(typed) + 1):
        best[r][0] = r          # delete everything
    for c in range(len(dish) + 1):
        best[0][c] = c          # insert everything
    return best[-1][-1]
