class Store:
    def __init__(self, limit):
        self.limit = limit    # so many riders fit into memory
        self.memory = {}
        self.files = []       # newest first

    def put(self, rider, place):
        self.memory[rider] = place
        if len(self.memory) >= self.limit:
            self.files.insert(0, File(self.memory))
            self.memory = {}

    def get(self, rider):
        if rider in self.memory:
            return self.memory[rider]
        for file in self.files:
            place = file.find(rider)
            if place is not None:
                return place
        return None

    def tidy(self):
        rows = {}
        for file in reversed(self.files):
            rows.update(file.rows)
        self.files = [File(rows)]
