class Lot:
    def __init__(self, spots):
        self.free = spots
        self._listeners = []

    def subscribe(self, listener):
        self._listeners.append(listener)

    def park(self):
        self.free -= 1
        self._announce()

    def leave(self):
        self.free += 1
        self._announce()

    def _announce(self):
        for listener in self._listeners:
            try:
                listener.on_change(self.free)
            except Exception:
                pass  # in real code: log it
