def largest_square(city):
    rows, cols = len(city), len(city[0])
    best = [[0] * (cols + 1) for _ in range(rows + 1)]
    side = 0
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            if city[r - 1][c - 1] == "1":
                up, left = best[r - 1][c], best[r][c - 1]
                best[r][c] = 1 + min(up, left, best[r - 1][c - 1])
                side = max(side, best[r][c])
    return side * side
