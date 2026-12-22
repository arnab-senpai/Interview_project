def fewest_minutes(per_minute, target):
    best = float("inf")
    total = left = 0
    for right, n in enumerate(per_minute):
        total += n
        while total >= target:
            best = min(best, right - left + 1)
            total -= per_minute[left]
            left += 1
    return 0 if best == float("inf") else best
