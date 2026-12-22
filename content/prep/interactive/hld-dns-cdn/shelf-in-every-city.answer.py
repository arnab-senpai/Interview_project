class EdgeCache:
    def __init__(self, origin):
        self.origin = origin
        self.copies = {}   # path -> (body, too old from this second on)

    def get(self, path, now):
        if path in self.copies:
            body, too_old = self.copies[path]
            if now < too_old:
                return body
        body, max_age = self.origin.fetch(path)
        self.copies[path] = (body, now + max_age)
        return body
