def _takes(bucket, times):
    return [bucket.try_take(t) for t in times]

def test_ten_at_once():
    """12 requests at the same moment: ten get in"""
    got = _takes(Bucket(10, 5, 0), [0] * 12)
    assert got == [True] * 10 + [False] * 2, f"{sum(map(bool, got))} of 12 got in, expected the first 10"

def test_then_five_a_second():
    """The bucket is empty. After 0.5 seconds there are 2 and a half tokens, so two get in. The half isn't lost"""
    bucket = Bucket(10, 5, 0)
    _takes(bucket, [0] * 10)
    got = _takes(bucket, [0.5] * 3)
    assert got == [True, True, False], f"After 0.5 seconds: {got}, expected [True, True, False]"
    got = _takes(bucket, [0.625] * 2)
    assert got == [True, False], f"After 0.625 seconds: {got}, expected [True, False]"

def test_never_more_than_full():
    """After a quiet hour there are 10 tokens again, and not 18,000"""
    bucket = Bucket(10, 5, 0)
    _takes(bucket, [0] * 10)
    n = sum(map(bool, _takes(bucket, [3600] * 50)))
    assert n == 10, f"{n} of 50 got in, expected 10"

def test_a_late_thread():
    """A thread looked at the clock at second 4 and gets its turn after second 5. That takes nothing away"""
    bucket = Bucket(10, 1, 0)
    _takes(bucket, [0] * 9)          # one token left
    assert bucket.try_take(5) is True, "At second 5 there should be tokens"
    tokens = bucket.tokens
    bucket.try_take(4)
    assert bucket.tokens == tokens - 1, f"There were {tokens} tokens, one was taken, and now there are {bucket.tokens}"
    assert bucket.last == 5, f"last went back to {bucket.last}, expected 5. Then the same second would count twice"

def test_come_back_later():
    """Empty, with 5 a second: 0.2 seconds. After half of it: 0.1. With a token: 0"""
    bucket = Bucket(10, 5, 0)
    got = bucket.wait_for(0)
    assert got == 0, f"With a full bucket it returned {got}, expected 0"
    _takes(bucket, [0] * 10)
    got = [round(bucket.wait_for(t), 6) for t in (0, 0.1, 0.2, 60)]
    assert got == [0.2, 0.1, 0, 0], f"It returned {got}, expected [0.2, 0.1, 0, 0]"

def test_asking_changes_nothing():
    """wait_for takes no token and doesn't move the time"""
    bucket = Bucket(10, 5, 0)
    _takes(bucket, [0] * 10)
    before = (bucket.tokens, bucket.last)
    got = bucket.wait_for(1)
    assert got == 0, f"It returned {got}, expected 0"
    assert (bucket.tokens, bucket.last) == before, "wait_for changed the bucket"
