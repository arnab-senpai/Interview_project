class Spot:
    """Your spot from the last step."""
    def __init__(self, name, size):
        self.name = name
        self.size = size
        self.plate = None

    def park(self, plate):
        if self.plate is not None:
            raise ValueError(f"{self.name} already holds {self.plate}")
        self.plate = plate
