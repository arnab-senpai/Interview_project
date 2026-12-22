def strong_areas(root):
    def count(area, most):
        if area is None:
            return 0
        me = 1 if area.val >= most else 0
        most = max(most, area.val)
        return me + count(area.left, most) + count(area.right, most)

    return count(root, float("-inf"))
