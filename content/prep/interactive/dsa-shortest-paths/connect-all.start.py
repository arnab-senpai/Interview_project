def cheapest_net(n, cables):
    parent = list(range(n))
    chosen = []
    total = 0
    for a, b, price in cables:
        chosen.append([a, b])
        total += price
    return total
