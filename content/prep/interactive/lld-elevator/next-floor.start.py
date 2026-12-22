def ride(floor, up, stops):
    """Returns the floors at which the lift stopped, in order."""
    visited = []
    for stop in stops:
        floor = stop
        visited.append(floor)
    return visited
