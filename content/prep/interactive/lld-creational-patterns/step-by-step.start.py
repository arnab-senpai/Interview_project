class BookingBuilder:
    def __init__(self):
        self._plate = None
        self._floor = 0
        self._extras = []

    def plate(self, plate):
        pass  # remember it, and return the builder

    def floor(self, floor):
        pass

    def extra(self, name):
        pass

    def build(self):
        pass  # check everything, then make a Booking
