A, B, C, D = (1, "Meera"), (2, "Ravi"), (3, "Dev"), (4, "Sana")

def _three(a=(), b=(), c=()):
    machines = [Machine(n) for n in "ABC"]
    for m, orders in zip(machines, (a, b, c)):
        m.append(orders)
    return machines, Orders(machines[0], [Link(machines[1]), Link(machines[2])])

def test_a_second_machine_has_it():
    """When save returns, the order is on a second machine too"""
    (a, b, c), store = _three([A], [A], [A])
    store.save(B)
    assert B in b.read(), f"the second machine has {b.read()}"

def test_it_stops_at_two():
    """Two machines are enough, so the far one isn't kept waiting for"""
    (a, b, c), store = _three()
    store.save(A)
    assert A in b.read(), "the order isn't on a second machine yet"
    assert c.length() == 0, "it also waited for the third machine, although two had the order"

def test_it_tries_the_next_one():
    """If the nearest machine is down, the order goes to the other one"""
    (a, b, c), store = _three()
    b.up = False
    told = store.save(A)
    assert c.read() == [A], f"the third machine has {c.read()}"
    assert told is True, f"two machines have the order, so save should return True, not {told!r}"

def test_it_says_no():
    """If neither of the others answers, save returns False"""
    (a, b, c), store = _three()
    b.up = c.up = False
    told = store.save(A)
    assert told is False, f"only one machine has the order, and save returned {told!r}"

def test_it_does_not_lead_alone():
    """If neither of the others answers, lead returns False"""
    (a, b, c), store = _three([A])
    b.up = c.up = False
    may = store.lead()
    assert may is False, f"it can't know what the others have, and lead returned {may!r}"

def test_it_leads_with_two():
    """If one of the others answers, lead takes its orders and returns True"""
    (a, b, c), store = _three([A], [A, B, C])
    c.up = False
    may = store.lead()
    assert may is True, f"two of three machines are enough, and lead returned {may!r}"
    assert a.read() == [A, B, C], f"the new leader has {a.read()}"
