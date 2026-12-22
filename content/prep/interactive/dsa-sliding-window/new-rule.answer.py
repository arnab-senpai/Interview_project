from collections import Counter


def longest_no_repeat(banners):
    in_view = Counter()   # restaurant -> banners in the window
    left = best = 0
    for right, b in enumerate(banners):
        in_view[b] += 1
        while in_view[b] > 1:
            in_view[banners[left]] -= 1
            left += 1
        best = max(best, right - left + 1)
    return best
