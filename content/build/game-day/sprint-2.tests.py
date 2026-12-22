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

def test_an_order_works_without_tips():
    """The tips are broken. The order works, and the customer sees no error"""
    app = Dinner(_Street(tips=(0.1, False, False)))
    try:
        app.place(_order())
    except Failed as error:
        assert False, f"the order failed because of the {error}"
    assert app.parts.has["kitchen"] == {1}, "the kitchen should know the order"

def test_an_order_needs_a_payment():
    """The payment is broken. This has to stay an error"""
    app = Dinner(_Street(payment=(0.1, False, False)))
    try:
        app.place(_order())
        assert False, "nobody has paid, and place should raise Failed"
    except Failed:
        pass

def test_ten_in_a_row_start_a_rest():
    """After 9 failures there's no rest, and after 10, it lasts for 5 seconds"""
    app = Dinner(_Street(tips=(0, False, False)))
    app.parts.now = 100.0
    for _ in range(9):
        _fails(app, "tips")
    assert app.rests.get("tips", 0) <= 100, "after 9 failures, it's too early for a rest"
    _fails(app, "tips")
    assert app.rests.get("tips") == 105, f"after 10 failures at second 100, the tips should rest until 105, and self.rests is {app.rests}"

def test_a_success_starts_from_zero():
    """9 failures, a success, and 9 failures again. That's no rest"""
    app = Dinner(_Street(tips=(0, False, False)))
    for _ in range(9):
        _fails(app, "tips")
    app.parts.does = {}
    assert not _fails(app, "tips"), "this call should work"
    app.parts.does = {"tips": (0, False, False)}
    for _ in range(9):
        _fails(app, "tips")
    assert app.failures.get("tips") == 9, f"the success should set the counter back to 0, so it's 9 now, and it's {app.failures.get('tips')}"
    assert not app.rests.get("tips"), "it was never 10 in a row, so there's no rest"

def _tired():
    """The tips rest until second 105, and it's second 100."""
    app = Dinner(_Street())
    app.parts.now = 100.0
    app.failures, app.rests = {"tips": 10}, {"tips": 105.0}
    return app

def test_a_resting_part_isnt_asked():
    """The tips are resting. ask says no at once, and the tips don't hear about it"""
    app = _tired()
    assert _fails(app, "tips"), "ask should raise Failed while the part is resting"
    assert app.parts.asked == [], "the tips were asked, although they are resting"
    assert app.parts.now == 100, "nobody should have to wait"

def test_the_others_go_on():
    """The tips are resting, and the menu isn't"""
    app = _tired()
    assert not _fails(app, "menu"), "the menu is fine, and it should be asked"

def test_after_the_rest_it_is_asked_again():
    """At second 105, the tips are asked. They work, so all is well"""
    app = _tired()
    app.parts.now = 105.0
    assert not _fails(app, "tips"), "the rest is over, and the tips work again"
    assert app.failures["tips"] == 0, "after a success, the counter should be 0"

def test_one_more_failure_and_it_rests_again():
    """At second 105, the tips are asked and fail. They rest again, at once"""
    app = _tired()
    app.parts.now, app.parts.does = 105.0, {"tips": (0, False, False)}
    _fails(app, "tips")
    assert app.parts.asked == ["tips"], "after the rest, one call should go through"
    assert app.rests["tips"] == 110, f"they should rest until 110, and self.rests is {app.rests}"
    _fails(app, "tips")
    assert app.parts.asked == ["tips"], "the second call shouldn't go through"
