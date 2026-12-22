def best_bag(orders, room):
    columns = list(range(room + 1))
    best = [[0] * (room + 1) for _ in range(len(orders) + 1)]
    for r in range(1, len(orders) + 1):
        kilos, rupees = orders[r - 1]
        for c in columns:
            best[r][c] = best[r - 1][c]
            if kilos <= c:
                take = best[r - 1][c - kilos] + rupees
                best[r][c] = max(best[r][c], take)
    return best[-1][-1]


def best_bag_row(orders, room):
    best = [0] * (room + 1)
    for kilos, rupees in orders:
        for c in range(room, kilos - 1, -1):
            best[c] = max(best[c], best[c - kilos] + rupees)
    return best[room]
