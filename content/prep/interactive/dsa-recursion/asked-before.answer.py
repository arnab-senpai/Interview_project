def ways(n, known):
    """In how many ways can you climb n steps, one or two at a time?"""
    if n < 2:
        return 1
    if known[n] is None:
        known[n] = ways(n - 1, known) + ways(n - 2, known)
    return known[n]
