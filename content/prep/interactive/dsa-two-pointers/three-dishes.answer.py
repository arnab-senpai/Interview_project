def combos(prices, target):
    p = sorted(prices)
    out = []
    for i in range(len(p) - 2):   # p[i] is the first dish
        if i > 0 and p[i] == p[i - 1]:
            continue
        lo, hi = i + 1, len(p) - 1
        while lo < hi:
            total = p[i] + p[lo] + p[hi]
            if total < target:
                lo += 1
            elif total > target:
                hi -= 1
            else:
                out.append([p[i], p[lo], p[hi]])
                lo += 1
                hi -= 1
                while lo < hi and p[lo] == p[lo - 1]:
                    lo += 1
    return out
