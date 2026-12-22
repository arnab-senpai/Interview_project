def longest_way(root):
    best = 0

    def down(area):
        nonlocal best
        if area is None:
            return 0
        left = down(area.left)
        right = down(area.right)
        best = max(best, left + right)
        return 1 + max(left, right)

    down(root)
    return best
