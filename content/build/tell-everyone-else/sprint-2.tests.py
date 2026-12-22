class Crash(BaseException):
    pass

def _new(*events):
    """A stream with these events in lane 0."""
    stream, kitchen = Stream(), Kitchen()
    stream.lanes[0] = list(events)
    return Messenger(Shop(), stream, kitchen), kitchen

ONE, TWO = Event(1, "order 1", "placed"), Event(2, "order 2", "placed")

def test_bookmark_and_work_in_one_transaction():
    """There is no moment in which the bookmark has moved and the order isn't cooked, or the other way round"""
    app, kitchen = _new(ONE)
    commits = []
    class Watch(KitchenTx):
        def commit(self):
            super().commit()
            commits.append((kitchen.position(0), len(kitchen.cooked)))
    kitchen.begin = lambda: Watch(kitchen)
    app.consume(0)
    assert commits == [(1, 1)], f"after each commit, the position and the number of cooked orders were {commits}"

def test_a_crash_before_the_commit_changes_nothing():
    """The kitchen crashes before the last commit. The next reader does the event, once"""
    app, kitchen = _new(ONE)
    class Broken(KitchenTx):
        def commit(self):
            raise Crash
    normal = kitchen.begin
    kitchen.begin = lambda: Broken(kitchen)
    try:
        app.consume(0)
    except Crash:
        pass
    kitchen.begin = normal
    app.consume(0)
    app.consume(0)
    assert kitchen.cooked == {"order 1": 1}, f"order 1 should be cooked once, and the kitchen has {kitchen.cooked}"

def test_the_same_event_twice():
    """Event 1 is in the lane twice. It is cooked once, and the event behind it gets its turn"""
    app, kitchen = _new(ONE, ONE, TWO)
    for _ in range(3):
        app.consume(0)
    assert kitchen.cooked == {"order 1": 1, "order 2": 1}, f"both orders should be cooked once, and the kitchen has {kitchen.cooked}"
    assert kitchen.position(0) == 3, f"three events were read, and the position is {kitchen.position(0)}"

def test_the_number_is_remembered_with_the_work():
    """After an event, its number is on the list. A crash can't separate the two"""
    app, kitchen = _new(ONE)
    commits = []
    class Watch(KitchenTx):
        def commit(self):
            super().commit()
            commits.append((len(kitchen.cooked), len(kitchen.done)))
    kitchen.begin = lambda: Watch(kitchen)
    app.consume(0)
    assert commits and all(a == b for a, b in commits) and kitchen.seen(1), f"after each commit, cooked orders and remembered numbers were {commits}"
