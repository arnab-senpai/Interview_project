class Spot:
    def __init__(self, name, size):
        self.name = name
        self.size = size
        self._plate = None   # private: only park and leave change it

    @property
    def plate(self):         # anyone may read it
        return self._plate

    def park(self, plate):
        if self._plate is not None:
            raise ValueError(f"{self.name} already holds {self._plate}")
        self._plate = plate

    def leave(self):
        if self._plate is None:
            raise ValueError(f"{self.name} is already empty")
        plate = self._plate
        self._plate = None
        return plate
