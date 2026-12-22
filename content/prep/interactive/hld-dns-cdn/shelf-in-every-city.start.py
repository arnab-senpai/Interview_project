class EdgeCache:
    def __init__(self, origin):
        self.origin = origin
        self.copies = {}   # path -> (body, too old from this second on)

    def get(self, path, now):
        pass
