def _leader(number, name="A"):
    w = Worker(name, [])
    w.leading, w.until = number, 100
    return w

def test_the_book_sees_your_number():
    """A leads with number 3 and pays a rider. The payment has the number 3"""
    book = Book(["rider 1", "rider 2"])
    _leader(3).pay(book, "rider 1")
    assert book.payments == [("rider 1", "A", 3)], f"the book has {book.payments}"

def test_a_late_payment_is_not_made():
    """The book has seen number 4. A leader with number 3 can't pay any more"""
    book = Book(["rider 1", "rider 2"])
    book.open(4)
    try:
        _leader(3).pay(book, "rider 1")
    except Refused:
        pass
    assert book.payments == [], f"the old leader has paid: {book.payments}"

def test_start_shows_the_number_first():
    """A new leader opens the book. It gets the riders who aren't paid, and from then on, the old leader is refused"""
    book = Book(["rider 1", "rider 2", "rider 3"])
    book.pay("rider 1", "B", 1)
    todo = _leader(2).start(book)
    assert todo == ["rider 2", "rider 3"], f"start returned {todo!r}"
    try:
        book.pay("rider 2", "B", 1)
        late = "paid"
    except Refused:
        late = "refused"
    assert late == "refused", "A had opened the book with number 2, and the old leader could still pay rider 2"

def test_it_stops_when_it_is_refused():
    """The book refuses a payment. The worker doesn't crash, and it isn't the leader any more"""
    book = Book(["rider 1"])
    book.open(4)
    a = _leader(3)
    try:
        a.pay(book, "rider 1")
    except Refused:
        assert False, "the book refused, and pay passed the error on"
    assert a.leading is None, f"the book has seen a newer leader, and A still leads with {a.leading!r}"

def test_it_goes_on_when_all_is_well():
    """The book accepts the payment. The worker is still the leader"""
    a = _leader(3)
    a.pay(Book(["rider 1"]), "rider 1")
    assert a.leading == 3, f"nothing went wrong, and A's number is now {a.leading!r}"
