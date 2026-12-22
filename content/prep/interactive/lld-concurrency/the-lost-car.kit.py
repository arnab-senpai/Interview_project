class Lock:
    """Works like threading.Lock. Whoever finds it closed waits, and goes on when it opens."""
    def __init__(self):
        self.closed = False
        self.waiting = []

    def __enter__(self):
        if self.closed:
            raise RuntimeError("you hold this lock already, so you would wait for ever")
        self.closed = True

    def __exit__(self, *error):
        self.closed = False
        while self.waiting and not self.closed:
            self.waiting.pop(0)()


class Number:
    """One number that all gates can see."""
    lock = None
    other_gate = None      # what another gate does right after the next read

    def __init__(self, value=0):
        self.value = value

    def read(self):
        value = self.value
        if self.other_gate:
            other, self.other_gate = self.other_gate, None
            if self.lock is not None and self.lock.closed:
                self.lock.waiting.append(other)
            else:
                other()
        return value

    def write(self, value):
        self.value = value


def one_more_car(counter, number):
    """While the next car is being counted, another gate counts one, too."""
    number.lock = getattr(counter, "lock", None)
    number.other_gate = counter.car_entered
