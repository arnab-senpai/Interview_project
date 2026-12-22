from collections import Counter


def longest_run(pickups):
    in_bag = Counter()   # restaurant -> pickups in the window
    left = best = 0
    for right, r in enumerate(pickups):
        in_bag[r] += 1
        while len(in_bag) > 2:
            out = pickups[left]
            in_bag[out] -= 1
            if in_bag[out] == 0:
                del in_bag[out]
            left += 1
        best = max(best, right - left + 1)
    return best
