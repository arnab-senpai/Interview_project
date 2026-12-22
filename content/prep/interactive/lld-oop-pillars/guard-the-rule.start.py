class Spot:
    def __init__(self, name, size):
        self.name = name
        self.size = size
        self._plate = None   # private: only park and leave change it

    @property
    def plate(self):         # anyone may read it
        return self._plate

    def park(self, plate):
        pass  # check the rule, then keep the plate

    def leave(self):
        pass  # empty the spot, return the plate
