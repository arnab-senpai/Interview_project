def spend(prices, voucher):
    out = []
    path = []

    def go(start, left):
        if left == 0:
            out.append(path.copy())
            return
        for i in range(start, len(prices)):
            if prices[i] > left:
                break
            path.append(prices[i])
            go(i, left - prices[i])
            path.pop()

    go(0, voucher)
    return out


def spend_once(prices, voucher):
    prices = sorted(prices)
    out = []
    path = []

    def go(start, left):
        if left == 0:
            out.append(path.copy())
            return
        for i in range(start, len(prices)):
            if i > start and prices[i] == prices[i - 1]:
                continue
            if prices[i] > left:
                break
            path.append(prices[i])
            go(i + 1, left - prices[i])
            path.pop()

    go(0, voucher)
    return out
