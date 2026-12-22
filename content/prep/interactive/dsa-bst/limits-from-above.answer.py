NO_LOW = float("-inf")
NO_HIGH = float("inf")


def in_order_ok(node, low=NO_LOW, high=NO_HIGH):
    if node is None:
        return True
    if not low < node.val < high:
        return False
    left = in_order_ok(node.left, low, node.val)
    right = in_order_ok(node.right, node.val, high)
    return left and right
