class Riders:
    def __init__(self, places):
        self.places = dict(places)      # name -> where the rider is
        self.busy = {}                  # name -> order
        self.waiting = []               # (order, place)

    def assign(self, order, place):
        """Returns the name of the rider, or None."""
        pass

    def done(self, name, place):
        """The rider has delivered. Returns the next order, or None."""
        pass
