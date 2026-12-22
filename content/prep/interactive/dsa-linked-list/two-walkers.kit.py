class Node:
    def __init__(self, val, next=None):
        self.val = val
        self.next = next

def chain(*values):
    head = None
    for v in reversed(values):
        head = Node(v, head)
    return head

def vals(head):
    out = []
    while head is not None and len(out) < 50:
        out.append(head.val)
        head = head.next
    return out

def looped(values, back_to):
    """A chain whose last node points back to the one at place back_to."""
    nodes = [Node(v) for v in values]
    for a, b in zip(nodes, nodes[1:]):
        a.next = b
    nodes[-1].next = nodes[back_to]
    return nodes[0]
