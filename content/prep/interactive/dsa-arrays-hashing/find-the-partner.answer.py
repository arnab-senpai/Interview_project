def voucher_pair(prices, target):
    where = {}   # price -> its position
    for i, p in enumerate(prices):
        need = target - p
        if need in where:
            return where[need], i
        where[p] = i
    return None
