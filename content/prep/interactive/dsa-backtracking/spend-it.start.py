def spend(prices, voucher):
    out = []
    path = []

    def go(start, left):
        for i in range(start, len(prices)):
            path.append(prices[i])
            path.pop()

    go(0, voucher)
    return out
