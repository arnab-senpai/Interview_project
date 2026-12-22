class Node:
    def __init__(self, key, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


def take_out(node):
    node.prev.next = node.next
    node.next.prev = node.prev


def put_first(front, node):
    node.prev = front
    node.next = front.next
    front.next.prev = node
    front.next = node


def keys(cache):
    """The keys in the chain, the newest first."""
    out, node = [], cache.front.next
    while node is not None and node is not cache.back and len(out) < 30:
        out.append(node.key)
        node = node.next
    return out


def play(cache, *calls):
    """Runs calls such as "put A" and "get A", and returns the keys, the newest first."""
    for call in calls:
        what, key = call.split()
        cache.put(key, key.lower()) if what == "put" else cache.get(key)
    return keys(cache)
