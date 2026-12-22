class Node:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class RecentCache:
    def __init__(self, size, on_evict=None):
        self.size = size
        self.on_evict = on_evict
        self.map = {}
        self.front = Node(None, None)
        self.back = Node(None, None)
        self.front.next = self.back
        self.back.prev = self.front

    def _take_out(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _put_first(self, node):
        node.prev = self.front
        node.next = self.front.next
        self.front.next.prev = node
        self.front.next = node

    def get(self, key):
        if key not in self.map:
            return -1
        node = self.map[key]
        self._take_out(node)
        self._put_first(node)
        return node.value

    def put(self, key, value):
        if key in self.map:
            self.map[key].value = value
            self.get(key)
            return
        node = Node(key, value)
        self._put_first(node)
        self.map[key] = node
        if len(self.map) > self.size:
            last = self.back.prev
            self.forget(last.key)
            if self.on_evict:
                self.on_evict(last.key, last.value)

    def peek(self, key):
        return self.map[key].value if key in self.map else -1

    def forget(self, key):
        if key in self.map:
            self._take_out(self.map.pop(key))
