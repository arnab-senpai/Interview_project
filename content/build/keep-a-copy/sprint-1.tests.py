A, B, C, D = (1, "Meera"), (2, "Ravi"), (3, "Dev"), (4, "Sana")

def _three(a=(), b=(), c=()):
    machines = [Machine(n) for n in "ABC"]
    for m, orders in zip(machines, (a, b, c)):
        m.append(orders)
    return machines, Orders(machines[0], [Link(machines[1]), Link(machines[2])])

def test_send_gives_what_is_missing():
    """The leader has 4 orders and the other machine 1. After send, it has all 4, in order"""
    (a, b, c), store = _three([A, B, C, D], [A])
    store.send(store.others[0])
    assert b.read() == [A, B, C, D], f"it now has {b.read()}"

def test_send_twice_changes_nothing():
    """Sending again doesn't add an order twice"""
    (a, b, c), store = _three([A, B])
    store.send(store.others[0])
    store.send(store.others[0])
    assert b.read() == [A, B], f"it now has {b.read()}"

def test_copy_reaches_both():
    """After copy, both other machines have every order"""
    (a, b, c), store = _three([A, B, C], [A], [])
    store.copy()
    assert b.read() == c.read() == [A, B, C], f"they have {b.read()} and {c.read()}"

def test_copy_goes_on_when_one_is_down():
    """The first machine doesn't answer, and the second still gets its copy"""
    (a, b, c), store = _three([A, B])
    b.up = False
    store.copy()
    assert c.read() == [A, B], f"the second machine has {c.read()}"

def test_lead_takes_the_longest_list():
    """A machine with 1 order takes over, and another one has 3. It ends up with those 3"""
    (a, b, c), store = _three([A], [A, B], [A, B, C])
    store.lead()
    assert a.read() == [A, B, C], f"the new leader has {a.read()}"

def test_lead_keeps_its_own_longer_list():
    """If nobody has more, or nobody answers, it keeps what it has"""
    (a, b, c), store = _three([A, B, C], [A, B], [A])
    c.up = False
    store.lead()
    assert a.read() == [A, B, C], f"the new leader has {a.read()}"
