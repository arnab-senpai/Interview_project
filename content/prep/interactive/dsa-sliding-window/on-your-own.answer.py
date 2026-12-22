def longest_good_spell(late, k):
    late_days = left = best = 0
    for right, was_late in enumerate(late):
        late_days += was_late
        while late_days > k:
            late_days -= late[left]
            left += 1
        best = max(best, right - left + 1)
    return best
