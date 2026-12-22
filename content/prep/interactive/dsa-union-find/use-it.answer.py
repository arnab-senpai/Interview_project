def useless_cable(n, cables):
    parent = list(range(n))
    for a, b in cables:
        if not join(parent, a, b):
            return [a, b]
    return None


def cables_missing(n, cables):
    parent = list(range(n))
    groups = n
    for a, b in cables:
        if join(parent, a, b):
            groups -= 1
    return groups - 1
