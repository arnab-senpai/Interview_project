def total(area):
    if area is None:
        return 0
    return area.val + total(area.left) + total(area.right)


def levels(area):
    if area is None:
        return 0
    return 1 + max(levels(area.left), levels(area.right))
