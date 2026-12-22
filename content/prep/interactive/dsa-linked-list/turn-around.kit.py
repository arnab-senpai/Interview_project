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
