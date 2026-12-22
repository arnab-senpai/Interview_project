def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_how_long():
    """A book for 21 days, a DVD for 7"""
    asha = Member("Asha")
    got = asha.borrow(Book("Malgudi Days")), asha.borrow(Dvd("Lagaan"))
    assert got == (21, 7), f"It returned {got}, expected (21, 7)"
    assert asha.count == 2, f"The count is {asha.count}, expected 2"

def test_at_most_three():
    """A fourth item is refused, and the count stays at 3"""
    asha = Member("Asha")
    for k in range(3):
        asha.borrow(Book(f"Book {k}"))
    _refuses(lambda: asha.borrow(Dvd("Lagaan")), "For a fourth item")
    assert asha.count == 3, f"The count is {asha.count}, expected 3"

def test_giving_back():
    """An item comes back, and there is room again"""
    asha, dvd = Member("Asha"), Dvd("Lagaan")
    asha.borrow(dvd)
    asha.give_back(dvd)
    assert asha.count == 0, f"The count is {asha.count}, expected 0"
    _refuses(lambda: asha.give_back(dvd), "When the member doesn't have the item")

def test_each_member_has_their_own():
    """Two members don't share a list"""
    asha, ravi = Member("Asha"), Member("Ravi")
    asha.borrow(Book("Malgudi Days"))
    assert ravi.count == 0, f"Ravi's count is {ravi.count}, expected 0"

def test_a_new_kind():
    """Magazines, which your code has never heard of"""
    class Magazine:
        title = "Tinkle"
        def days(self):
            return 3
    got = Member("Asha").borrow(Magazine())
    assert got == 3, f"It returned {got}, expected 3"

def test_count_is_read_only():
    """Nobody can set the count from outside"""
    asha = Member("Asha")
    try:
        asha.count = 0
    except AttributeError:
        return
    raise AssertionError("asha.count = 0 should be an error. Make count a property")
