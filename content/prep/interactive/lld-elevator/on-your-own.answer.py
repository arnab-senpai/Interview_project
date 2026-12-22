class Train:
    def __init__(self, seats):
        self.seats = seats
        self.at = 0
        self.up = True
        self.riding = []      # (person, end)
        self.waiting = []     # (person, start, end)
        self.arrived = []

    def wait(self, person, start, end):
        if start == end:
            raise ValueError("already there")
        self.waiting.append((person, start, end))

    def tick(self):
        out = [r for r in self.riding if r[1] == self.at]
        free = self.seats - len(self.riding) + len(out)
        getting_in = [w for w in self.waiting if self.may_board(w)][:free]
        if out or getting_in:
            self.open_doors(out, getting_in)
        elif self.ahead():
            self.at += 1 if self.up else -1
        elif self.riding or self.waiting:
            self.up = not self.up

    def may_board(self, waiting):
        _, start, end = waiting
        return start == self.at and (end > start) == self.up

    def open_doors(self, out, getting_in):
        self.riding = [r for r in self.riding if r not in out]
        self.arrived += [person for person, _ in out]
        for w in getting_in:
            self.waiting.remove(w)
            self.riding.append((w[0], w[2]))

    def ahead(self):
        places = [end for _, end in self.riding]
        places += [start for _, start, _ in self.waiting]
        if self.up:
            return any(place > self.at for place in places)
        return any(place < self.at for place in places)
