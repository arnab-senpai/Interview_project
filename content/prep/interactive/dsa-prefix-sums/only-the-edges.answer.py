def discounts(days, offers):
    change = [0] * (days + 1)   # what is different from the day before
    for first, last, rupees in offers:
        change[first] += rupees
        change[last + 1] -= rupees

    result = []
    total = 0
    for d in range(days):
        total += change[d]
        result.append(total)
    return result
