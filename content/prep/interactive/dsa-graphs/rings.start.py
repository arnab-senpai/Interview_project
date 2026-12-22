from collections import deque


def distances(city):
    r = next(k for k, row in enumerate(city) if "R" in row)
    c = city[r].index("R")
    far = {(r, c): 0}
    waiting = deque([(r, c)])
    while waiting:
        break
    return far
