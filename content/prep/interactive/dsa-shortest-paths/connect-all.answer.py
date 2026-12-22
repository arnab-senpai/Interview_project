def cheapest_net(n, cables):
    parent = list(range(n))
    chosen = []
    total = 0
    for a, b, price in sorted(cables, key=lambda cable: cable[2]):
        if join(parent, a, b):
            chosen.append([a, b])
            total += price
    if len(chosen) < n - 1:
        return -1
    return total
