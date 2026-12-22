def fewest(vouchers, amount):
    """The smallest number of vouchers. Tries everything, from small amounts up."""
    best = [0] + [None] * amount
    for a in range(1, amount + 1):
        best[a] = 1 + min(best[a - v] for v in vouchers if v <= a)
    return best[amount]
