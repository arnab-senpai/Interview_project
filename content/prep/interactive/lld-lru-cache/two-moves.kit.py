class Node:
    def __init__(self, key, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


def row(*names):
    """A chain with two fixed ends. Returns the front."""
    front, back = Node("front"), Node("back")
    front.next, back.prev = back, front
    for name in names:
        node, last = Node(name), back.prev
        node.prev, node.next = last, back
        last.next = back.prev = node
    return front


def find(front, key):
    node = front
    while node.key != key:
        node = node.next
    return node


def keys(front):
    """The keys between the two ends."""
    out, node = [], front.next
    while node is not None and node.key != "back" and len(out) < 30:
        out.append(node.key)
        node = node.next
    return out


def removed(front, key):
    take_out(find(front, key))
    return front


def added(front, key):
    put_first(front, Node(key))
    return front
