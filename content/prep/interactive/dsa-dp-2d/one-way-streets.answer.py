INF = float("inf")


def least_delay(delay):
    rows, cols = len(delay), len(delay[0])
    best = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            if delay[r][c] is None:
                best[r][c] = INF
                continue
            up = best[r - 1][c] if r > 0 else INF
            left = best[r][c - 1] if c > 0 else INF
            before = 0 if r == c == 0 else min(up, left)
            best[r][c] = delay[r][c] + before
    return best[-1][-1] if best[-1][-1] < INF else -1
