def find(parent, x):
    captain = x
    while parent[captain] != captain:
        captain = parent[captain]
    while parent[x] != captain:
        parent[x], x = captain, parent[x]
    return captain


def join(parent, size, a, b):
    ca, cb = find(parent, a), find(parent, b)
    if ca == cb:
        return False
    if size[ca] > size[cb]:
        ca, cb = cb, ca
    parent[ca] = cb
    size[cb] += size[ca]
    return True
