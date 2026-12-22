STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def served(city, r, c):
    """True if this block is on the map and has a 1."""
    return 0 <= r < len(city) and 0 <= c < len(city[0]) and city[r][c] == "1"
