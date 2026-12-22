def test_a_minute_gives_one_back():
    """An empty bucket has one token after a minute"""
    b = TokenBucket(rate=1 / 60, capacity=3)
    b.tokens = 0
    b._refill(60)
    assert abs(b.tokens - 1) < 1e-9, f"It has {b.tokens} tokens, expected 1"

def test_never_over_the_top():
    """After a quiet hour the bucket is full, not overflowing"""
    b = TokenBucket(rate=1 / 60, capacity=3)
    b._refill(3600)
    assert b.tokens == 3, f"It has {b.tokens} tokens, and it can only hold 3"

def test_seconds_count_once():
    """Two looks, 30 seconds apart: one token in all"""
    b = TokenBucket(rate=1 / 60, capacity=3)
    b.tokens = 0
    b._refill(30)
    b._refill(60)
    assert abs(b.tokens - 1) < 1e-9, f"It has {b.tokens} tokens, expected 1. Is self.last updated?"

def test_three_then_no():
    """Three at once pass, and the fourth is refused"""
    b = TokenBucket(rate=1 / 60, capacity=3)
    got = [b.allow(0), b.allow(1), b.allow(2), b.allow(10)]
    assert got == [True, True, True, False], f"It answered {got}"

def test_a_refused_request_costs_nothing():
    """Asking again and again doesn't push the next token away"""
    b = TokenBucket(rate=1 / 60, capacity=1)
    b.allow(0)
    for second in range(1, 60):
        assert b.allow(second) is False
    assert b.allow(61) is True

def test_one_a_minute_after_that():
    """Ten minutes of a script that asks every second: 3, then about 1 a minute"""
    b = TokenBucket(rate=1 / 60, capacity=3)
    passed = sum(b.allow(second) for second in range(600))
    assert passed == 12, f"{passed} passed, expected 12"
