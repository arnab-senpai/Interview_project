class Store:
    def __init__(self, limit):
        self.limit = limit    # so many riders fit into memory
        self.memory = {}
        self.files = []       # newest first

    def put(self, rider, place):
        pass

    def get(self, rider):
        pass

    def tidy(self):
        pass
