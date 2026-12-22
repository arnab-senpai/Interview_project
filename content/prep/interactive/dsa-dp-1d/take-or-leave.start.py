def best_bonus(bonus):
    best = [0]
    for i in range(1, len(bonus) + 1):
        leave = best[i - 1]
        best.append(leave)
    return best[-1]
