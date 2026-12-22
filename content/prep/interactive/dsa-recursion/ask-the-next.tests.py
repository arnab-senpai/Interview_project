def _queue(*heights):
    first = None
    for height in reversed(heights):
        first = Person(height, first)
    return first

def _same(got, want, call):
    assert got == want, f"{call}: it returned {got}, expected {want}"

def test_three_people():
    """Three people, and then forty"""
    _same(count(_queue(170, 182, 165)), 3, "Three people")
    _same(count(_queue(*[170] * 40)), 40, "Forty people")

def test_nobody():
    """The queue is empty"""
    _same(count(None), 0, "Nobody")

def test_tallest():
    """In the middle, at the front and at the back"""
    _same(tallest(_queue(170, 182, 165)), 182, "170, 182, 165")
    _same(tallest(_queue(190, 182, 165)), 190, "190, 182, 165")
    _same(tallest(_queue(150, 150, 199)), 199, "150, 150, 199")

def test_one_person():
    """One person alone. A baby of 48 cm is also the tallest if nobody else is there"""
    _same(tallest(_queue(48)), 48, "One person of 48")
