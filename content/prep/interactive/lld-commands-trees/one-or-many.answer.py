class Spot:
    def __init__(self, name, status="free"):
        self.name = name
        self.status = status

    def free_count(self):
        return 1 if self.status == "free" else 0

    def spots(self):
        yield self


class Area:
    def __init__(self, name, children):
        self.name = name
        self.children = children

    def free_count(self):
        return sum(child.free_count() for child in self.children)

    def spots(self):
        for child in self.children:
            yield from child.spots()
