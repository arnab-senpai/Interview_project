from heapq import heappop, heappush


def neighbours(roads):
    near = {}
    for a, b, minutes in roads:
        near.setdefault(a, []).append((b, minutes))
        near.setdefault(b, []).append((a, minutes))
    return near


def fastest(roads, start):
    near = neighbours(roads)
    time = {}
    heap = [(0, start)]
    while heap:
        break
    return time
