def _asks(limiter, name, times):
    return [limiter.allow(name, t) for t in times]

def test_each_client_has_a_bucket():
    """Asha has used up her tokens. Ravi hasn't"""
    limiter = Limiter(2, 1)
    got = _asks(limiter, "asha", [0, 0, 0]) + _asks(limiter, "ravi", [0, 0, 0])
    assert got == [True, True, False] * 2, f"It returned {got}, expected two tokens for each of them"

def test_the_same_bucket_again():
    """After a second Asha has one new token, and not a new bucket"""
    limiter = Limiter(3, 1)
    _asks(limiter, "asha", [0, 0, 0])
    got = _asks(limiter, "asha", [1, 1])
    assert got == [True, False], f"It returned {got}, expected [True, False]"

def test_under_its_own_lock():
    """The token is taken while the bucket's lock is closed"""
    limiter = Limiter(3, 1)
    limiter.allow("asha", 0)
    bucket, seen = limiter.clients.buckets["asha"], []
    take = bucket.try_take
    bucket.try_take = lambda now: seen.append((bucket.lock.closed, limiter.lock.closed)) or take(now)
    limiter.allow("asha", 0)
    assert seen and seen[0][0], "The token was taken while the bucket's lock was open"
    assert not bucket.lock.closed, "The bucket's lock is still closed. Use with"

def test_two_first_requests():
    """A new client asks twice at the same moment, and there's only one token"""
    for after in (1, 2):
        limiter, answers = Limiter(1, 1), []
        another_request(limiter, "asha", 0, answers, after)
        answers.append(limiter.allow("asha", 0))
        limiter.clients._other = None
        while len(answers) < 2:
            answers.append(limiter.allow("asha", 0))
        assert sorted(answers) == [False, True], f"{sum(map(bool, answers))} of the two got in, expected 1. Look again after you've got the lock"

def test_known_clients_do_not_wait():
    """A client who has a bucket never needs the limiter's lock"""
    limiter = Limiter(3, 1)
    limiter.allow("asha", 0)
    assert limiter.lock.used, "The new bucket was added without the limiter's lock"
    before = limiter.lock.used
    limiter.allow("asha", 0)
    assert limiter.lock.used == before, "Every request takes the limiter's lock, so all clients wait for each other"

def test_forget_full_buckets():
    """After 5 seconds Asha's bucket is full again and can go. Ravi's isn't, so it stays"""
    limiter = Limiter(5, 1)
    limiter.allow("asha", 0)
    _asks(limiter, "ravi", [4] * 5)
    limiter.forget_idle(5)
    got = limiter.clients.names()
    assert got == ["ravi"], f"These buckets are left: {got}, expected only Ravi's"

def test_nobody_wins_anything():
    """Whoever is forgotten and comes back has as many tokens as before"""
    limiter = Limiter(2, 1)
    _asks(limiter, "asha", [0, 0])
    limiter.forget_idle(1)
    got = _asks(limiter, "asha", [1, 1])
    assert got == [True, False], f"It returned {got}, expected [True, False]"
    limiter.forget_idle(60)
    assert limiter.clients.names() == [], "After a minute the bucket should be gone"
    assert not limiter.lock.closed, "The limiter's lock is still closed"
