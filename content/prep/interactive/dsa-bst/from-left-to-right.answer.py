def all_fees(node, out):
    if node is None:
        return
    all_fees(node.left, out)
    out.append(node.val)
    all_fees(node.right, out)


def smallest_gap(root):
    out = []
    all_fees(root, out)
    return min(b - a for a, b in zip(out, out[1:]))
