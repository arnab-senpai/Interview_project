def longest_balanced(days):
    first = {0: 0}   # total -> days before it first came up
    total = best = 0
    for done, d in enumerate(days, start=1):
        total += 1 if d == "T" else -1
        if total in first:
            best = max(best, done - first[total])
        else:
            first[total] = done
    return best
