class LRUCache:
    def __init__(self, size):
        self.size = size
        self.map = {}                    # key -> node
        self.front = Node("front")       # the newest comes right after it
        self.back = Node("back")         # the oldest is right before it
        self.front.next = self.back
        self.back.prev = self.front

    def get(self, key):
        if key not in self.map:
            return -1
        node = self.map[key]
        take_out(node)
        put_first(self.front, node)
        return node.value

    def put(self, key, value):
        if key in self.map:
            self.map[key].value = value
            self.get(key)
            return
        node = Node(key, value)
        put_first(self.front, node)
        self.map[key] = node
        if len(self.map) > self.size:
            last = self.back.prev
            take_out(last)
            del self.map[last.key]
