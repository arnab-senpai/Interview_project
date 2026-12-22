def people(accounts):
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for details in accounts:
        for d in details:
            parent.setdefault(d, d)
            parent[find(d)] = find(details[0])

    together = {}
    for d in parent:
        together.setdefault(find(d), []).append(d)
    return sorted(sorted(group) for group in together.values())
