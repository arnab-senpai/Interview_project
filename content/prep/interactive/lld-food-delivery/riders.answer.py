class Riders:
    def __init__(self, places):
        self.places = dict(places)      # name -> where the rider is
        self.busy = {}                  # name -> order
        self.waiting = []               # (order, place)

    def assign(self, order, place):
        """Returns the name of the rider, or None."""
        free = [name for name in self.places if name not in self.busy]
        if not free:
            self.waiting.append((order, place))
            return None
        best = min(free, key=lambda n: distance(self.places[n], place))
        self.busy[best] = order
        return best

    def done(self, name, place):
        """The rider has delivered. Returns the next order, or None."""
        del self.busy[name]
        self.places[name] = place
        if not self.waiting:
            return None
        order, _ = self.waiting.pop(0)
        self.busy[name] = order
        return order
