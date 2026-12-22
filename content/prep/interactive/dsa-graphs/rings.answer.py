from collections import deque


def distances(city):
    far = {}
    waiting = deque()
    for r in range(len(city)):
        for c in range(len(city[0])):
            if city[r][c] == "R":
                far[(r, c)] = 0
                waiting.append((r, c))
    while waiting:
        r, c = waiting.popleft()
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            on_map = 0 <= nr < len(city) and 0 <= nc < len(city[0])
            if on_map and city[nr][nc] != "#" and (nr, nc) not in far:
                far[(nr, nc)] = far[(r, c)] + 1
                waiting.append((nr, nc))
    return far
