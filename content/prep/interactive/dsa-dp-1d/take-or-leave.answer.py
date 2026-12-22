def best_bonus(bonus):
    best = [0]
    for i in range(1, len(bonus) + 1):
        leave = best[i - 1]
        take = bonus[i - 1] + (best[i - 2] if i >= 2 else 0)
        best.append(max(leave, take))
    return best[-1]


def best_circle(bonus):
    if len(bonus) == 1:
        return bonus[0]
    return max(best_bonus(bonus[1:]), best_bonus(bonus[:-1]))
