class NormalFare:
    def price(self, km):
        return 30 + 12 * km


class RainFare:
    def price(self, km):
        return 2 * NormalFare().price(km)


class TripDesk:
    def __init__(self, fare):
        self.fare = fare
        self._listeners = []

    def subscribe(self, listener):
        self._listeners.append(listener)

    def finish(self, km):
        rupees = self.fare.price(km)
        for listener in self._listeners:
            try:
                listener.on_trip(km, rupees)
            except Exception:
                pass  # in real code: log it
        return rupees
