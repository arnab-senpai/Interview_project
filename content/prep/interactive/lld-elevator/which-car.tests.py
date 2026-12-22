def _way(car, floor, up, want):
    got = way(car, floor, up)
    doing = f"empty on {car.floor}" if car.last is None else f"driving from {car.floor} to {car.last}"
    assert got == want, f"A car {doing}, a call on {floor} to go {'up' if up else 'down'}: it returned {got}, expected {want}"

def _comes(building, floor, up, want):
    got = building.press(floor, up)
    assert got is not None, f"press({floor}, {up}) returned None, expected lift {want}"
    assert got.name == want, f"press({floor}, {up}) sent lift {got.name}, expected {want}"

def test_empty_car():
    """An empty lift goes straight there"""
    _way(Car("A", 2), 7, False, 5)
    _way(Car("A", 2), 2, True, 0)

def test_on_its_way():
    """It comes past in the right direction"""
    _way(Car("A", 5, last=9), 7, True, 2)
    _way(Car("A", 8, last=1), 3, False, 5)
    _way(Car("A", 5, last=9), 5, True, 0)

def test_wrong_way():
    """It has passed already, or it goes in the other direction. So it finishes its trip first"""
    _way(Car("A", 5, last=9), 4, False, 9)
    _way(Car("A", 5, last=9), 7, False, 6)
    _way(Car("A", 5, last=9), 3, True, 10)
    _way(Car("A", 6, last=2), 8, False, 10)

def test_sends_the_better_one():
    """A is nearer but drives away, so B comes. When both are equal, the first comes"""
    _comes(Building([Car("A", 5, last=9), Car("B", 0)], way), 4, False, "B")
    _comes(Building([Car("A", 5, last=9), Car("B", 0)], way), 7, True, "A")
    _comes(Building([Car("A", 2), Car("B", 6)], way), 4, True, "A")

def test_pressed_twice():
    """Somebody presses again. By now the other lift would be nearer, but nobody else is sent"""
    a, b = Car("A", 0), Car("B", 9)
    building = Building([a, b], way)
    _comes(building, 3, True, "A")
    b.floor = 3
    _comes(building, 3, True, "A")
    _comes(building, 3, False, "B")

def test_light_goes_out():
    """The lift was there. The next person who presses gets the lift that's best now"""
    a, b = Car("A", 0), Car("B", 9)
    building = Building([a, b], way)
    _comes(building, 3, True, "A")
    building.arrived(3, True)
    b.floor = 3
    _comes(building, 3, True, "B")

def test_another_rule():
    """A hotel brings its own rule: always the lift that comes last in the alphabet"""
    building = Building([Car("A", 4), Car("B", 0)], lambda car, floor, up: -ord(car.name))
    _comes(building, 4, True, "B")
