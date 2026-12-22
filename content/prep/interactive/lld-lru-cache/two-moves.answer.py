def take_out(node):
    node.prev.next = node.next
    node.next.prev = node.prev


def put_first(front, node):
    node.prev = front
    node.next = front.next
    front.next.prev = node
    front.next = node
