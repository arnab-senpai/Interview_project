class Busy(Machine):
    """A machine where a customer does something in the middle of a move."""
    after_read = None
    def __init__(self, name):
        super().__init__(name)
        self.reads, self.log = [], []
    def read(self, part, start=0, count=1_000_000):
        got = super().read(part, start, count)
        self.reads.append(len(got))
        if self.after_read:
            self.after_read(got)
        return got
    def add_all(self, orders, part):
        super().add_all(orders, part)
        self.log.append(len(orders))

def _store(orders=0):
    machines = [Busy(n) for n in "ABCD"]
    store = Orders(machines)
    name = "Meera"
    part = store.part_of(name)
    for n in range(orders):
        store.home[part].add((name, n, 250), part)
    return store, part, store.home[part], Busy("E")

def _numbers(store):
    return [o[1] for o in store.find("Meera")]

def test_batches_are_small():
    """120 orders are copied in batches of at most 50"""
    store, part, old, new = _store(120)
    store.copy_from(0, part, new)
    assert new.size() == 120, f"there are 120 orders, and the new machine has {new.size()}"
    assert max(new.log) <= 50, f"the batches had {new.log} orders"

def test_copy_starts_where_you_say():
    """copy_from(100, ...) copies only the orders after the first 100, and returns 120"""
    store, part, old, new = _store(120)
    end = store.copy_from(100, part, new)
    assert new.size() == 20, f"20 orders were left to copy, and the new machine has {new.size()}"
    assert end == 120, f"there are 120 orders in all, and copy_from returned {end!r}"

def test_an_order_during_the_copy_is_moved():
    """A customer orders while the first batch is on its way. After the move, the order is there"""
    store, part, old, new = _store(60)
    def order(got):
        old.after_read = None
        old.add(("Meera", 60, 250), part)
    old.after_read = order
    store.move(part, new)
    assert _numbers(store) == list(range(61)), f"Meera has placed 61 orders, and sees {len(_numbers(store))}"

def test_an_order_after_the_last_look_is_moved():
    """An order comes in when everything seems to be copied. After the move, it is there or it was refused"""
    store, part, old, new = _store(60)
    said = []
    def order(got):
        if not got and not said:
            try:
                old.add(("Meera", 60, 250), part)
                said.append(True)
            except Closed:
                said.append(False)
    old.after_read = order
    store.move(part, new)
    want = 61 if said == [True] else 60
    assert len(_numbers(store)) == want, f"Meera was promised {want} orders, and sees {len(_numbers(store))}"

def test_the_door_is_open_during_the_long_copy():
    """While most orders are copied, the old machine still takes new ones"""
    store, part, old, new = _store(120)
    said = []
    def order(got):
        if not said:
            said.append(store.save(("Meera", 120, 250)))
    old.after_read = order
    store.move(part, new)
    assert said == [True], "an order came in during the first batch, and it was refused"

def test_a_closed_part_says_no():
    """While the part is closed, save returns False. It doesn't crash, and it doesn't say yes"""
    store, part, old, new = _store(3)
    old.close(part)
    told = store.save(("Meera", 3, 250))
    assert told is False, f"the order wasn't stored, and save returned {told!r}"

def test_it_says_yes_again_after_the_move():
    """After the move, new orders are taken by the new machine"""
    store, part, old, new = _store(3)
    store.move(part, new)
    told = store.save(("Meera", 3, 250))
    assert told is True, f"save returned {told!r}"
    assert new.size() == 4, f"the new machine should have 4 orders, and has {new.size()}"
