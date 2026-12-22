NAMES = ["Meera", "Ravi", "Dev", "Sana", "Arun", "Kiran", "Priya", "Isha", "Farah", "Omar"]

def _store(count=4):
    machines = [Machine("ABCDEFG"[i]) for i in range(count)]
    return machines, Orders(machines)

def test_customers_use_all_parts():
    """With 2,000 customers, all 64 parts are used, and each customer always gets the same one"""
    machines, store = _store()
    got = [store.part_of(f"customer {n}") for n in range(2000)]
    assert set(got) == set(range(64)), f"{len(set(got))} of 64 parts are used"
    assert got == [store.part_of(f"customer {n}") for n in range(2000)], "a customer got two different parts"

def test_a_new_machine_changes_no_part():
    """A customer's part doesn't depend on how many machines there are"""
    four, nine = _store(4)[1], _store(7)[1]
    for name in NAMES:
        a, b = four.part_of(name), nine.part_of(name)
        assert a == b, f"{name} is in part {a} with 4 machines, and in part {b} with 7"

def _with_orders():
    machines, store = _store()
    for n in range(6):
        store.home[9].add(("Meera", n, 250), 9)
    return machines, store, store.home[9], Machine("E")

def test_move_brings_the_orders():
    """After move, the new machine has all orders of the part, in the same order"""
    machines, store, old, new = _with_orders()
    store.move(9, new)
    got = new.find("Meera", 9)
    assert got == [("Meera", n, 250) for n in range(6)], f"6 orders were moved, and the new machine has {got}"

def test_move_changes_the_board():
    """After move, the board names the new machine for this part, and nothing else has changed"""
    machines, store, old, new = _with_orders()
    before = list(store.home)
    store.move(9, new)
    assert store.home[9] is new, f"the board still says machine {store.home[9].name} for part 9"
    others = [p for p in range(64) if p != 9 and store.home[p] is not before[p]]
    assert not others, f"only part 9 was moved, and the board also changed for {others}"

def test_move_clears_the_old_place():
    """After move, the old machine has no orders of this part any more"""
    machines, store, old, new = _with_orders()
    store.move(9, new)
    assert old.size() == 0, f"the old machine still stores {old.size()} orders"

def test_the_new_machine_gets_its_share():
    """The fifth machine gets 12 of the 64 parts, and no machine keeps more than 13"""
    machines, store = _store()
    new = Machine("E")
    store.add_machine(new)
    counts = {m.name: store.home.count(m) for m in [*machines, new]}
    assert counts["E"] == 12, f"machine E has {counts['E']} parts"
    assert max(counts.values()) <= 13, f"the parts are split like this: {counts}"

def test_nobody_misses_an_order():
    """300 orders are saved, and a fifth machine arrives. Every customer still sees all orders"""
    machines, store = _store()
    for n in range(300):
        store.save((f"customer {n % 100}", n, 250))
    store.add_machine(Machine("E"))
    for c in range(100):
        got = [o[1] for o in store.find(f"customer {c}")]
        assert got == [c, c + 100, c + 200], f"customer {c} has placed 3 orders, and sees {len(got)}"
    assert store.total() == 300, f"300 orders were saved, and total returned {store.total()}"
