def big_first(vouchers, amount):
    count = 0
    for v in sorted(vouchers, reverse=True):
        count += amount // v
        amount = amount % v
    return count


def first_loss(vouchers, limit):
    for amount in range(1, limit + 1):
        if big_first(vouchers, amount) > fewest(vouchers, amount):
            return amount
    return None
