def find(parent, x):
    while parent[x] != x:
        x = parent[x]
    return x


def join(parent, size, a, b):
    ca, cb = find(parent, a), find(parent, b)
    if ca == cb:
        return False
    parent[ca] = cb
    return True
