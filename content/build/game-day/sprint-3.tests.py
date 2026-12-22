class _Street(Parts):
    """Parts that do what a test says."""

    def __init__(self, **does):
        super().__init__()
        self.does, self.asked = does, []

    def behaves(self, part):
        self.asked.append(part)
        return self.does.get(part, (0.1, True, True))

def _order(number=1):
    return Order(number, "Meera", 300)

def _fails(app, part):
    try:
        app.ask(part, _order())
    except Failed:
        return True
    return False

class _Flaky(_Street):
    """The first `bad` payments fail, although the money is taken."""

    def __init__(self, bad):
        super().__init__()
        self.bad = bad

    def behaves(self, part):
        self.asked.append(part)
        if part == "payment" and self.asked.count("payment") <= self.bad:
            return 0.1, False, True
        return 0.1, True, True

def _place(app, number=1):
    try:
        app.place(_order(number))
    except Failed as error:
        return str(error)
    return "ok"

def test_a_second_try_helps():
    """The first payment fails, and the second one works. The customer sees no error"""
    app = Dinner(_Flaky(1))
    answer = _place(app)
    assert answer == "ok", f"the order should work after the second try, and it failed because of the {answer}"

def test_the_money_is_taken_once():
    """Three answers get lost, but the money was taken each time. With a key, it's once"""
    app = Dinner(_Flaky(3))
    _place(app)
    assert app.parts.asked.count("payment") == 4, f"it should take 4 tries, and it took {app.parts.asked.count('payment')}"
    assert app.parts.paid == {1: 1}, f"the money should be taken once, and it was taken {app.parts.paid.get(1)} times"

def test_two_orders_are_two_payments():
    """Meera orders the same thing twice. She pays for both"""
    app = Dinner(_Flaky(1))
    _place(app, 1), _place(app, 2)
    assert app.parts.paid == {1: 1, 2: 1}, f"each order should be paid once, and it's {app.parts.paid}"

def test_it_gives_up_after_a_while():
    """The payment never works. After 6 tries, the customer hears about it"""
    app = Dinner(_Street(payment=(0.1, False, False)))
    answer = _place(app)
    assert answer == "payment", "nobody has paid, and place should raise Failed"
    assert app.parts.asked.count("payment") == 6, f"it should try 6 times, and it tried {app.parts.asked.count('payment')} times"
    assert app.later == [], "without a payment, there's nothing to do later"

def test_after_the_payment_theres_no_error():
    """The kitchen is offline. Meera has paid, so she sees no error, and we have a slip"""
    app = Dinner(_Street(kitchen=(0, False, False)))
    answer = _place(app)
    assert answer == "ok", f"the customer has paid, and sees an error because of the {answer}"
    assert app.later == [("kitchen", _order())], f"self.later should have the kitchen and the order, and it's {app.later}"

def test_one_slip_for_each_part():
    """The database and the kitchen are down. That's two slips"""
    app = Dinner(_Street(orders=(0, False, False), kitchen=(0, False, False)))
    _place(app)
    assert [part for part, _ in app.later] == ["orders", "kitchen"], f"both parts should be in self.later, and it's {app.later}"

def test_what_works_needs_no_slip():
    """All parts are fine, so nothing is left for later"""
    app = Dinner(_Street())
    assert _place(app) == "ok" and app.later == [], f"nothing should be left, and self.later is {app.later}"

def test_it_gets_done_later():
    """The kitchen is back. After the next tick, it knows the order, and the slip is gone"""
    app = Dinner(_Street())
    app.later = [("kitchen", _order(1)), ("kitchen", _order(2)), ("kitchen", _order(3))]
    app.tick()
    assert app.parts.has["kitchen"] == {1, 2, 3}, f"the kitchen should know all three orders, and it knows {app.parts.has['kitchen'] or 'none'}"
    assert app.later == [], f"it's all done, and self.later is still {app.later}"

def test_what_fails_stays():
    """The kitchen is still offline. The slips stay, and there's no error"""
    app = Dinner(_Street(kitchen=(0, False, False)))
    app.later = [("kitchen", _order(1)), ("orders", _order(2))]
    try:
        app.tick()
    except Failed:
        assert False, "tick shouldn't raise an error if a part is still broken"
    assert app.parts.has["orders"] == {2}, "the database works, so order 2 should be there now, although the kitchen failed before it"
    assert app.later == [("kitchen", _order(1))], f"only the slip for the kitchen should be left, and self.later is {app.later}"
