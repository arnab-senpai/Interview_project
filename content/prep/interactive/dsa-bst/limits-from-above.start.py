NO_LOW = float("-inf")
NO_HIGH = float("inf")


def in_order_ok(node, low=NO_LOW, high=NO_HIGH):
    if node is None:
        return True
    # your lines
