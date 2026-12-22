def longest_climb(orders):
    best = []        # best[i]: the longest climb that ends with day i
    for i, n in enumerate(orders):
        before = [best[k] for k in range(i) if orders[k] < n]
        best.append(1 + max(before, default=0))
    return max(best, default=0)
