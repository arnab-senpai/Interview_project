def _three():
    """Three workers that can reach each other. up[name] = False cuts one off."""
    workers, up = [Worker(n, []) for n in "ABC"], {"A": True, "B": True, "C": True}
    for w in workers:
        w.others = [Link(o, lambda a=w.name, b=o.name: up[a] and up[b]) for o in workers if o is not w]
    return workers, up

def test_a_promise_is_kept():
    """At 10, A votes for B. At 14, C asks with a higher number, and gets a no. At 15, it gets a yes"""
    a = Worker("A", [])
    assert a.vote(1, "B", 10) is True, "nobody had A's vote, and B got a no"
    early = a.vote(2, "C", 14)
    assert early is False, f"A's promise to B lasts until 15, and at 14 C got {early!r}"
    late = a.vote(2, "C", 15)
    assert late is True, f"the promise ended at 15, and C got {late!r}"

def test_the_leader_may_ask_again():
    """B asks again with the same number, and the promise starts anew"""
    a = Worker("A", [])
    a.vote(1, "B", 10)
    again = a.vote(1, "B", 13)
    assert again is True, f"B asked again with its number, and got {again!r}"
    got = a.vote(2, "C", 16)
    assert got is False, f"B asked again at 13, so the promise lasts until 18. At 16, C got {got!r}"

def test_the_old_rules_still_count():
    """After the promise is over, old numbers and numbers that are taken still get a no"""
    a = Worker("A", [])
    a.vote(3, "B", 10)
    same, old = a.vote(3, "C", 30), a.vote(2, "C", 30)
    assert same is False, f"A has voted for B with number 3, and C got {same!r} for 3"
    assert old is False, f"A has seen number 3, and C got {old!r} for 2"
    mine = a.vote(2, "B", 30)
    assert mine is False, f"B has a newer number itself, and got {mine!r} for 2"

def test_the_lease_begins_with_the_vote():
    """A is elected at 10. Its lease lasts until 15"""
    workers, up = _three()
    workers[0].stand(10)
    assert workers[0].leading == 1, f"A should lead with number 1, and has {workers[0].leading!r}"
    assert workers[0].until == 15, f"A was elected at 10, and may lead until {workers[0].until}"

def test_renew_gives_more_time():
    """A renews at 13, with one other worker. The lease lasts until 18, and the number stays"""
    workers, up = _three()
    a = workers[0]
    a.stand(10)
    up["C"] = False
    a.renew(13)
    assert a.until == 18, f"A and B agreed at 13, and A may lead until {a.until}"
    assert a.leading == 1, f"renewing keeps the number, and it is {a.leading!r}"

def test_no_majority_no_more_time():
    """A is cut off and can't renew. The lease ends at 15, as before"""
    workers, up = _three()
    a = workers[0]
    a.stand(10)
    up["A"] = False
    a.renew(13)
    assert a.until == 15, f"A had only its own vote, and may lead until {a.until}"

def test_it_stops_when_the_lease_is_over():
    """A's lease lasts until 15. It's in charge at 14, and not at 15"""
    a = Worker("A", [])
    a.leading, a.until = 1, 15
    before, after = a.in_charge(14), a.in_charge(15)
    assert before, f"at 14, the lease is running, and in_charge returned {before!r}"
    assert not after, f"at 15, the lease is over, and in_charge returned {after!r}"
    a.leading = None
    assert not a.in_charge(14), "without a number, it was never elected, and in_charge said yes"
