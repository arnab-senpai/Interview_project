def _r(kind, about="restaurant 1", number=1):
    return Request(number, kind, about, 99.0)

def _line(count):
    return deque(_r("menu", number=n) for n in range(count))

def test_menus_are_refused_first():
    """10 requests are waiting. A menu is refused, and a checkout may still wait"""
    app = Traffic()
    assert app.let_in(_r("checkout", "order 1"), _line(10)), "a checkout was refused, with only 10 in the line"
    assert not app.let_in(_r("menu"), _line(10)), "a menu was let in, with 10 in the line. No place is kept for checkouts"

def test_menus_are_not_always_refused():
    """The line is empty. A menu is as welcome as a checkout"""
    app = Traffic()
    assert app.let_in(_r("menu"), _line(0)), "the line is empty, and a menu was refused"
    assert not app.let_in(_r("checkout", "order 1"), _line(20)), "20 are waiting, and another checkout was let in"
    assert app.LIMITS["menu"] < app.LIMITS["checkout"], "menus should have a lower limit than checkouts"

def test_the_kept_menu():
    """The service has answered once. Later it doesn't, and the customer sees the menu from before"""
    app = Traffic()
    app.remember(_r("menu", "restaurant 7"), "dosa, idli")
    got = app.without_service(_r("menu", "restaurant 7"))
    assert got == "dosa, idli", f"the kept menu is 'dosa, idli', and the customer sees {got!r}"

def test_the_newest_menu():
    """The menu has changed. The old one is forgotten"""
    app = Traffic()
    app.remember(_r("menu", "restaurant 7"), "dosa, idli")
    app.remember(_r("menu", "restaurant 7"), "dosa, vada")
    got = app.without_service(_r("menu", "restaurant 7"))
    assert got == "dosa, vada", f"the newest menu is 'dosa, vada', and the customer sees {got!r}"

def test_a_menu_we_never_had():
    """For a restaurant that nobody has opened yet, there's nothing to show. That's an error, not a crash"""
    app = Traffic()
    app.remember(_r("menu", "restaurant 7"), "dosa, idli")
    assert app.without_service(_r("menu", "restaurant 7")) is not None, "the menu of restaurant 7 should be there"
    assert app.without_service(_r("menu", "restaurant 8")) is None, "the customer sees the menu of another restaurant"

def test_never_pretend_that_a_checkout_worked():
    """Order 5 was paid once. If the service doesn't answer later, the customer has to see an error"""
    app = Traffic()
    app.remember(_r("menu", "restaurant 7"), "dosa, idli")
    app.remember(_r("checkout", "order 5"), "paid")
    assert app.without_service(_r("menu", "restaurant 7")) == "dosa, idli", "the kept menu should be shown"
    got = app.without_service(_r("checkout", "order 5"))
    assert got is None, f"no order was placed, and the customer sees {got!r}"
