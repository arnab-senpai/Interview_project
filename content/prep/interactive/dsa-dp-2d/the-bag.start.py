def best_bag(orders, room):
    columns = list(range(room + 1))
    best = [[0] * (room + 1) for _ in range(len(orders) + 1)]
    for r in range(1, len(orders) + 1):
        kilos, rupees = orders[r - 1]
        for c in columns:
            pass
    return best[-1][-1]
