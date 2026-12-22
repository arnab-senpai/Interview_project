A, B, C, D = (1, "Meera"), (2, "Ravi"), (3, "Dev"), (4, "Sana")

def _three(a=(), b=(), c=(), term=0):
    machines = [Machine(n) for n in "ABC"]
    for m, orders in zip(machines, (a, b, c)):
        m.append(orders, term)
    stores = [Orders(m, [Link(o) for o in machines if o is not m]) for m in machines]
    return machines, stores

def test_a_new_leader_takes_a_higher_number():
    """All machines know number 4. The next leader takes 5"""
    machines, stores = _three([A], [A], [A], term=4)
    assert stores[1].lead() is True, "lead should return True when all machines answer"
    assert stores[1].term == 5, f"its number is {stores[1].term}"

def test_every_machine_promises():
    """After lead, all machines that answered know the new number"""
    machines, stores = _three([A], [A], [A])
    machines[0].up = False
    stores[1].lead()
    got = [m.term for m in machines]
    assert got == [0, 1, 1], f"machine A was down, and the machines know the numbers {got}"

def test_an_old_leader_is_refused():
    """The others follow number 2. A leader with number 1 can't confirm an order"""
    machines, stores = _three([A], [A], [A])
    machines[1].promise(2)
    machines[2].promise(2)
    stores[0].term = 1
    told = stores[0].save(B)
    assert told is False, f"both other machines follow a newer leader, and save returned {told!r}"
    assert machines[1].read() == [A], f"machine B took an order from the old leader: {machines[1].read()}"

def test_it_is_refused_with_nothing_to_send():
    """An old leader with a shorter list is refused too"""
    machines, stores = _three([A], [A, B, C], [A, B, C])
    machines[1].promise(2)
    machines[2].promise(2)
    stores[0].term = 1
    told = stores[0].save(D)
    assert told is False, f"save returned {told!r}, and no other machine has the order"

def test_the_new_leader_is_not_refused():
    """The new leader can save, and the others know its number afterwards"""
    machines, stores = _three([A], [A], [A])
    stores[1].lead()
    assert stores[1].save(B) is True, "the new leader could not save an order"
    assert machines[1].read() == [A, B], f"the new leader has {machines[1].read()}"

def test_a_different_end_is_replaced():
    """A machine has an order at the end that the leader doesn't have. After send, both lists are the same"""
    machines, stores = _three([A, B, D], [A, B, C])
    stores[0].send(stores[0].others[0])
    assert machines[1].read() == [A, B, D], f"the leader has {[A, B, D]}, and the other machine {machines[1].read()}"

def test_a_longer_list_is_cut():
    """A machine has more orders than the leader. After send, both lists are the same"""
    machines, stores = _three([A, B], [A, C, D])
    stores[0].send(stores[0].others[0])
    assert machines[1].read() == [A, B], f"the leader has {[A, B]}, and the other machine {machines[1].read()}"
