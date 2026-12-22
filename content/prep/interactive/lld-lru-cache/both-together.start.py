class LRUCache:
    def __init__(self, size):
        self.size = size
        self.map = {}                    # key -> node
        self.front = Node("front")       # the newest comes right after it
        self.back = Node("back")         # the oldest is right before it
        self.front.next = self.back
        self.back.prev = self.front

    def get(self, key):
        return None

    def put(self, key, value):
        node = Node(key, value)
        put_first(self.front, node)
