def cheapest(flights, start, goal, stops):
    cost = {start: 0}
    for round in range(1, stops + 2):
        new = cost.copy()
        for a, b, price in flights:
            if a in cost:
                total = cost[a] + price
                if b not in new or total < new[b]:
                    new[b] = total
        cost = new
    return cost.get(goal, -1)
