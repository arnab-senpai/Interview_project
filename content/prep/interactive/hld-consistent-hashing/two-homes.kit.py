from bisect import bisect_left


def first_after(points, place):
    """The index of the first point clockwise from `place`."""
    return bisect_left(points, [place]) % len(points)
