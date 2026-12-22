def totals_before(orders):
    before = [0]   # nothing comes before hour 0
    for i, x in enumerate(orders):
        before.append(before[-1] + x)
    return before


def orders_between(before, first, last):
    return before[last + 1] - before[first]
