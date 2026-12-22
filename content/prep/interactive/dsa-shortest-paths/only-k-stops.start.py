def cheapest(flights, start, goal, stops):
    cost = {start: 0}
    for round in range(1, stops + 2):
        new = cost.copy()
        cost = new
    return cost.get(goal, -1)
