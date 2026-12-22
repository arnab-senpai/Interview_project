def all_fees(node, out):
    if node is None:
        return
    out.append(node.val)
    all_fees(node.left, out)
    all_fees(node.right, out)


def smallest_gap(root):
    pass
