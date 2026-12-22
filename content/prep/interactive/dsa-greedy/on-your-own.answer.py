def start_hub(charge, cost):
    if sum(charge) < sum(cost):
        return -1
    start = battery = 0
    for i in range(len(charge)):
        battery += charge[i] - cost[i]
        if battery < 0:
            start = i + 1
            battery = 0
    return start
