def find(root, fee):
    node = root
    while node:
        if fee == node.val:
            return node
        node = node.left if fee < node.val else node.right
    return None


def insert(root, fee):
    if root is None:
        return Node(fee)
    node = root
    while True:
        if fee < node.val:
            if node.left is None:
                node.left = Node(fee)
                return root
            node = node.left
        else:
            if node.right is None:
                node.right = Node(fee)
                return root
            node = node.right
