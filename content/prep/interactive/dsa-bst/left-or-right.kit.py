class Node:
    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

def fees():
    return Node(30, Node(20, Node(10)), Node(50, Node(40, Node(35)), Node(60)))

def in_order(node):
    return in_order(node.left) + [node.val] + in_order(node.right) if node else []

def val(node):
    return node.val if node else None
