INF = float("inf")


def least_delay(delay):
    rows, cols = len(delay), len(delay[0])
    best = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            best[r][c] = delay[r][c]
    return best[-1][-1]
