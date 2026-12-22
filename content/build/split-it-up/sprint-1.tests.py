NAMES = ["Meera", "Ravi", "Dev", "Sana", "Arun", "Kiran", "Priya", "Isha", "Farah", "Omar"]

def _store(count=4):
    machines = [Machine("ABCDEFG"[i]) for i in range(count)]
    return machines, Orders(machines)

def test_the_same_customer_gets_the_same_machine():
    """Asking twice for one customer gives the same machine, and it's one of the four"""
    machines, store = _store()
    for name in NAMES:
        got = store.machine_for(name)
        assert got in machines, f"machine_for({name!r}) returned {got!r}, which isn't one of the machines"
        assert store.machine_for(name) is got, f"{name} got two different machines"

def test_customers_are_spread():
    """With 400 customers, each of the four machines gets at least 70 of them"""
    machines, store = _store()
    got = [store.machine_for(f"customer {n}") for n in range(400)]
    counts = {m.name: got.count(m) for m in machines}
    assert min(counts.values()) >= 70, f"the customers were split like this: {counts}"

def test_an_order_is_on_the_customers_machine():
    """After save, the order is on the machine that machine_for names, and on no other"""
    machines, store = _store()
    for n, name in enumerate(NAMES):
        store.save((name, n, 250))
    for n, name in enumerate(NAMES):
        has = [m.name for m in machines if (name, n, 250) in m.find(name)]
        want = [store.machine_for(name).name]
        assert has == want, f"the order of {name} is on {has}, and machine_for says {want}"
    used = [m.name for m in machines if m.size()]
    assert len(used) > 1, f"10 customers have ordered, and all orders are on machine {used[0]}"

def test_a_customer_finds_all_orders():
    """find gives all orders of this customer, and nobody else's"""
    machines, store = _store()
    for n, name in enumerate(NAMES * 3):
        store.save((name, n, 250))
    for i, name in enumerate(NAMES):
        want = [(name, n, 250) for n in (i, i + 10, i + 20)]
        assert store.find(name) == want, f"{name} should see {want}, and sees {store.find(name)}"

def test_total_counts_all_machines():
    """total counts the orders of all machines together"""
    machines, store = _store()
    for n, machine in enumerate(machines):
        for k in range(n + 1):
            machine.add((f"customer {n}", k, 100))
    assert store.total() == 10, f"the machines have 1, 2, 3 and 4 orders, and total returned {store.total()}"
