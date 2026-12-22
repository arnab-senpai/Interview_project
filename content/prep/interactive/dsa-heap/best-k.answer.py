def top(orders, k):
    best = []
    for pair in orders:
        heappush(best, pair)
        if len(best) > k:
            heappop(best)
    return sorted(best, reverse=True)
