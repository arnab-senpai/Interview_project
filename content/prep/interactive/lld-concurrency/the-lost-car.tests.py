def _value(number, want):
    assert number.value == want, f"The number is {number.value}, expected {want}"

def test_one_gate():
    """Three cars, one after the other"""
    number = Number()
    counter = Counter(number)
    for _ in range(3):
        counter.car_entered()
    _value(number, 3)

def test_two_gates():
    """There are 41 cars, and two more come at the same moment"""
    number = Number(41)
    counter = Counter(number)
    one_more_car(counter, number)
    counter.car_entered()
    _value(number, 43)

def test_the_lock_opens_again():
    """Afterwards the lock is open, so the next gate doesn't wait for ever"""
    number = Number()
    counter = Counter(number)
    was = []
    read = number.read
    number.read = lambda: was.append(counter.lock.closed) or read()
    counter.car_entered()
    assert was == [True], "The number was read while the lock was open"
    assert not counter.lock.closed, "The lock is still closed. Use with self.lock"

def test_every_gate_counts_alone():
    """North counts two cars and south one. Neither touches the other's number"""
    tallies = Tallies(["north", "south"])
    for gate in ("north", "south", "north"):
        tallies.car_entered(gate)
    got = {gate: n.value for gate, n in tallies.numbers.items()}
    assert got == {"north": 2, "south": 1}, f"The numbers are {got}, expected 2 and 1"

def test_the_sum():
    """The total of all gates, also before the first car"""
    tallies = Tallies(["north", "south", "east"])
    assert tallies.total() == 0, f"Without cars the total is {tallies.total()}, expected 0"
    for gate in ("north", "south", "north", "east"):
        tallies.car_entered(gate)
    assert tallies.total() == 4, f"The total is {tallies.total()}, expected 4"
