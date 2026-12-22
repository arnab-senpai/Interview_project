def _three():
    """Three workers that can reach each other. up[name] = False cuts one off."""
    workers, up = [Worker(n, []) for n in "ABC"], {"A": True, "B": True, "C": True}
    for w in workers:
        w.others = [Link(o, lambda a=w.name, b=o.name: up[a] and up[b]) for o in workers if o is not w]
    return workers, up

def test_one_vote_for_each_number():
    """A votes for B with number 1. C asks with number 1 too, and gets a no"""
    a = Worker("A", [])
    first, second = a.vote(1, "B", 10), a.vote(1, "C", 10)
    assert (first, second) == (True, False), f"for the same number, B got {first!r} and C got {second!r}"
    third = a.vote(2, "C", 10)
    assert third is True, f"number 2 is new, and C got {third!r}"

def test_no_vote_for_an_old_number():
    """A has voted for number 5. Number 3 gets a no"""
    a = Worker("A", [])
    a.vote(5, "B", 10)
    got = a.vote(3, "C", 10)
    assert got is False, f"A has seen number 5, and its answer to number 3 was {got!r}"

def test_all_three_votes_are_counted():
    """Everybody can be reached. That's 3 votes, and all three remember the number"""
    workers, up = _three()
    votes = workers[0].ask(1, 10)
    assert votes == 3, f"all three should agree, and ask returned {votes}"
    numbers = [w.number for w in workers]
    assert numbers == [1, 1, 1], f"after the vote, the three workers have seen the numbers {numbers}"

def test_no_answer_is_no_vote():
    """C can't be reached. That's 2 votes, and no crash"""
    workers, up = _three()
    up["C"] = False
    votes = workers[0].ask(1, 10)
    assert votes == 2, f"A and B agree, and ask returned {votes}"

def test_your_own_vote_can_be_a_no():
    """A has already voted for B with number 1. If A asks with number 1 itself, it gets no votes"""
    workers, up = _three()
    for w in workers:
        w.vote(1, "B", 10)
    votes = workers[0].ask(1, 10)
    assert votes == 0, f"everybody has voted for B already, and ask returned {votes}"

def test_a_majority_makes_a_leader():
    """C is dead. A stands, gets 2 votes, and leads with the next number"""
    workers, up = _three()
    a, b, c = workers
    up["C"] = False
    for w in workers:
        w.vote(4, "C", 10)
    a.stand(20)
    assert a.leading == 5, f"the last number was 4. A should lead with 5, and a.leading is {a.leading!r}"

def test_nobody_leads_alone():
    """A is cut off. It stands, and doesn't become the leader"""
    workers, up = _three()
    up["A"] = False
    workers[0].stand(10)
    assert workers[0].leading is None, f"A has only its own vote, and leads with {workers[0].leading!r}"
