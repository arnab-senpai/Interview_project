def _riders():
    return Riders({"ravi": (0, 0), "meena": (5, 0), "anil": (0, 9)})

def _gets(riders, order, place, want):
    got = riders.assign(order, place)
    assert got == want, f"{order} at {place} goes to {got}, expected {want}"

def _next(riders, name, place, want):
    got = riders.done(name, place)
    assert got == want, f"{name} is done, and done() returned {got}, expected {want}"

def test_nearest():
    """The restaurant is at (4, 1). Meena is nearest"""
    riders = _riders()
    _gets(riders, "dosa", (4, 1), "meena")
    assert riders.busy == {"meena": "dosa"}, f"busy is {riders.busy}, expected {{'meena': 'dosa'}}"

def test_one_order_each():
    """Three orders from the same place go to three different riders"""
    riders = _riders()
    _gets(riders, "dosa", (4, 1), "meena")
    _gets(riders, "idli", (4, 1), "ravi")
    _gets(riders, "pizza", (4, 1), "anil")

def test_nobody_free():
    """One rider, two orders. The second gets nobody"""
    riders = Riders({"ravi": (0, 0)})
    _gets(riders, "dosa", (1, 1), "ravi")
    _gets(riders, "idli", (1, 1), None)

def test_free_again():
    """Meena has delivered at (0, 1) and stands there now. So she's nearest to (0, 2)"""
    riders = _riders()
    _gets(riders, "dosa", (5, 1), "meena")
    _next(riders, "meena", (0, 1), None)
    _gets(riders, "idli", (0, 2), "meena")

def test_the_longest_waiting():
    """Two orders are waiting. The first rider who's done gets the older one"""
    riders = Riders({"ravi": (0, 0), "meena": (5, 0)})
    for order in ("a", "b", "c", "d"):
        riders.assign(order, (1, 1))
    _next(riders, "meena", (9, 9), "c")
    _next(riders, "meena", (9, 9), "d")
    _next(riders, "ravi", (9, 9), None)
    _gets(riders, "e", (1, 1), "ravi")

def test_nothing_waiting():
    """Whoever waited and has a rider now isn't waiting any more"""
    riders = Riders({"ravi": (0, 0)})
    riders.assign("a", (1, 1))
    riders.assign("b", (1, 1))
    _next(riders, "ravi", (1, 1), "b")
    assert riders.waiting == [], f"waiting is {riders.waiting}, expected []"
    _next(riders, "ravi", (1, 1), None)
    assert riders.busy == {}, f"busy is {riders.busy}, expected {{}}"
