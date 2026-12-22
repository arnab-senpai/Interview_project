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
        minutes, hub = heappop(heap)
        if hub in time:
            continue
        time[hub] = minutes
        for other, more in near.get(hub, []):
            if other not in time:
                heappush(heap, (minutes + more, other))
    return time


def fastest_way(roads, start, goal):
    near = neighbours(roads)
    came_from = {}
    heap = [(0, start, None)]
    while heap:
        minutes, hub, before = heappop(heap)
        if hub in came_from:
            continue
        came_from[hub] = before
        for other, more in near.get(hub, []):
            if other not in came_from:
                heappush(heap, (minutes + more, other, hub))
    if goal not in came_from:
        return []
    way = []
    hub = goal
    while hub is not None:
        way.append(hub)
        hub = came_from[hub]
    return way[::-1]
