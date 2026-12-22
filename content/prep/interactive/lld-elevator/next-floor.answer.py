def ride(floor, up, stops):
    """Returns the floors at which the lift stopped, in order."""
    stops = set(stops)
    visited = []
    while stops:
        if up:
            ahead = [stop for stop in stops if stop > floor]
        else:
            ahead = [stop for stop in stops if stop < floor]
        if floor in stops:
            stops.remove(floor)
            visited.append(floor)
        elif ahead:
            floor += 1 if up else -1
        else:
            up = not up
    return visited
