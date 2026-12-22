def _car(floor, up, inside, outside):
    car = Car(floor)
    car.up = up
    car.inside = set(inside)
    car.outside = set(outside)
    return car

def _drive(car):
    for _ in range(80):
        if not car.inside and not car.outside:
            return
        car.tick()
    raise AssertionError(f"After 80 ticks, somebody is still waiting: inside {car.inside}, outside {car.outside}")

def _stopped(car, want):
    _drive(car)
    assert car.visited == want, f"The door opened at {car.visited}, expected {want}"

def test_drives_past():
    """From 3 up to 9. Floor 6 wants to go down, so it's served on the way back"""
    _stopped(_car(3, True, [9], [(6, False)]), [9, 6])

def test_same_direction():
    """Floor 6 wants to go up, too. And on the way down, floor 4 wants to go down"""
    _stopped(_car(3, True, [9], [(6, True)]), [6, 9])
    _stopped(_car(8, False, [1], [(4, False), (5, True)]), [4, 1, 5])

def test_turnaround_floor():
    """Nobody wants anything above 6. It turns there, and takes the person who wants to go down"""
    _stopped(_car(3, True, [], [(6, False)]), [6])
    _stopped(_car(3, False, [], [(0, True), (2, True)]), [0, 2])

def test_other_light_stays_on():
    """On floor 6, one wants to go up and one down. On the way up, only the first light goes out"""
    car = _car(6, True, [9], [(6, True), (6, False)])
    car.tick()
    assert car.visited == [6], f"After one tick, the door opened at {car.visited}, expected [6]"
    assert car.outside == {(6, False)}, f"These lights are on: {car.outside}, expected {{(6, False)}}"
    _stopped(car, [6, 9, 6])
