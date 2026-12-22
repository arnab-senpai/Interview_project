class Spot:
    def __init__(self, name, status="free"):
        self.name = name
        self.status = status


class Area:
    def __init__(self, name, children):
        self.name = name
        self.children = children

    def free_count(self):
        return len(self.children)
