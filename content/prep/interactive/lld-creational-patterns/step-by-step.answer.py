class BookingBuilder:
    def __init__(self):
        self._plate = None
        self._floor = 0
        self._extras = []

    def plate(self, plate):
        self._plate = plate
        return self

    def floor(self, floor):
        self._floor = floor
        return self

    def extra(self, name):
        self._extras.append(name)
        return self

    def build(self):
        if self._plate is None:
            raise ValueError("a booking needs a plate")
        if "charging" in self._extras and self._floor > 1:
            raise ValueError("charging is only on floors 0 and 1")
        return Booking(self._plate, self._floor, tuple(self._extras))
