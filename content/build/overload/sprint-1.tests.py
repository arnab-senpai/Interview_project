def _waits(app, tries, count=300):
    return [app.wait_before(tries) for _ in range(count)]

def test_waits_grow():
    """After the third failure, the app waits longer on average than after the first"""
    app = Traffic()
    first, third = sum(_waits(app, 1)) / 300, sum(_waits(app, 3)) / 300
    assert third > 2 * first, f"after 1 failure, the average wait is {first:.2f} s, and after 3 failures, it's {third:.2f} s"
    assert max(_waits(app, 2)) <= app.FIRST * 4 + 1e-9, "after 2 failures, the longest wait should be FIRST times 4"

def test_waits_are_random():
    """300 customers failed at the same moment. They come back at different times, from zero up to the limit"""
    waits = _waits(Traffic(), 3)
    assert len(set(waits)) > 200, f"there are only {len(set(waits))} different waits among 300"
    assert min(waits) < 0.1 and max(waits) > 0.7, f"after 3 failures, waits should go from 0 to 0.8 s, and they go from {min(waits):.2f} to {max(waits):.2f}"

def test_never_longer_than_longest():
    """After twenty failures, nobody waits longer than LONGEST"""
    app = Traffic()
    waits = _waits(app, 20)
    assert 0.5 * app.LONGEST < max(waits) <= app.LONGEST, f"LONGEST is {app.LONGEST} s, and the longest wait is {max(waits):.1f} s"

def test_the_budget_runs_out():
    """Everything fails, and no new requests come. After 10 retries, the tokens are used up"""
    app = Traffic()
    allowed = sum(app.may_retry(1) for _ in range(50))
    assert allowed == 10, f"there were 10 tokens, and {allowed} retries were allowed"

def test_new_requests_fill_it_up():
    """An empty budget, and then 25 new requests. That's enough for 2 retries"""
    app = Traffic()
    app.tokens = 0
    for _ in range(25):
        app.new_request()
    allowed = sum(app.may_retry(1) for _ in range(50))
    assert allowed == 2, f"25 new requests earn 2.5 tokens, and {allowed} retries were allowed"

def test_never_more_than_ten():
    """After a quiet hour, the budget is still 10"""
    app = Traffic()
    for _ in range(5000):
        app.new_request()
    allowed = sum(app.may_retry(1) for _ in range(50))
    assert allowed == 10, f"at most 10 tokens should be kept, and {allowed} retries were allowed"

def test_six_tries_are_still_the_limit():
    """There are tokens left, but this customer has already tried six times"""
    app = Traffic()
    assert not app.may_retry(6), "after 6 failures, a seventh try was allowed"
    assert sum(app.may_retry(1) for _ in range(50)) == 10, "a retry that isn't allowed shouldn't cost a token"
