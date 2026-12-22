from collections import Counter


def count_stretches(amounts, target):
    seen = Counter({0: 1})   # total -> how often it came up
    total = count = 0
    for i, x in enumerate(amounts):
        total += x
        count += seen[total - target]
        seen[total] += 1
    return count
