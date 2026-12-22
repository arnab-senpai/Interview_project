def groups(n, links):
    """Runs all links through join, and says how many groups are left."""
    parent = list(range(n))
    for a, b in links:
        join(parent, a, b)
    return sum(parent[x] == x for x in range(n))
