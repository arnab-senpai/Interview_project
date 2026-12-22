def edits(typed, dish):
    best = [[0] * (len(dish) + 1) for _ in range(len(typed) + 1)]
    for r in range(len(typed) + 1):
        best[r][0] = r          # delete everything
    for c in range(len(dish) + 1):
        best[0][c] = c          # insert everything
    for r in range(1, len(typed) + 1):
        for c in range(1, len(dish) + 1):
            if typed[r - 1] == dish[c - 1]:
                best[r][c] = best[r - 1][c - 1]
            else:
                up, left = best[r - 1][c], best[r][c - 1]
                best[r][c] = 1 + min(best[r - 1][c - 1], up, left)
    return best[-1][-1]


def closest(typed, menu):
    return min(menu, key=lambda dish: edits(typed, dish))
