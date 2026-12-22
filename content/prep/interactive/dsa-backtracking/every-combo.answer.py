def combos(addons):
    out = []
    path = []

    def go(start):
        out.append(path.copy())
        for i in range(start, len(addons)):
            path.append(addons[i])
            go(i + 1)
            path.pop()

    go(0)
    return out


def cheap_combos(prices, budget):
    out = []
    path = []

    def go(start, left):
        out.append(path.copy())
        for i in range(start, len(prices)):
            if prices[i] > left:
                break
            path.append(prices[i])
            go(i + 1, left - prices[i])
            path.pop()

    go(0, budget)
    return out
