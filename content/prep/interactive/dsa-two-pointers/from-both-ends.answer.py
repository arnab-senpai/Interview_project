def voucher_pair(menu, target):
    lo, hi = 0, len(menu) - 1
    while lo < hi:          # two different dishes
        total = menu[lo] + menu[hi]
        if total == target:
            return lo, hi
        if total < target:
            lo += 1
        else:
            hi -= 1
    return None
