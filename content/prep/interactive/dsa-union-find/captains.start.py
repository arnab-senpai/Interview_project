def find(parent, x):
    return parent[x]          # that's only one step


def join(parent, a, b):
    ca, cb = find(parent, a), find(parent, b)
    parent[a] = b
    return True
