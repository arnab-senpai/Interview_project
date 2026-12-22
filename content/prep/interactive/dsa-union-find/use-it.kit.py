def find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def join(parent, a, b):
    """True if a and b were in two different groups. Now they're in one."""
    ca, cb = find(parent, a), find(parent, b)
    parent[ca] = cb
    return ca != cb
