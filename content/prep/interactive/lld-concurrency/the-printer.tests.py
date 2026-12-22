class _Watched(list):
    """A list that remembers whether the lock was closed at each change."""
    queue = None
    def append(self, x):
        self.seen.append(self.queue.lock.closed)
        super().append(x)
    def pop(self, k=-1):
        self.seen.append(self.queue.lock.closed)
        return super().pop(k)

def test_first_in_first_out():
    """The oldest receipt comes out first, and then None"""
    q = ReceiptQueue(3)
    put = [q.offer(r) for r in ("a", "b")]
    assert put == [True, True], f"offer returned {put}, expected [True, True]"
    got = [q.take() for _ in range(3)]
    assert got == ["a", "b", None], f"take returned {got}, expected ['a', 'b', None]"

def test_full():
    """Room for two: the third is refused. After a take there's room again"""
    q = ReceiptQueue(2)
    put = [q.offer(r) for r in ("a", "b", "c")]
    assert put == [True, True, False], f"offer returned {put}, expected [True, True, False]"
    q.take()
    put = q.offer("d")
    assert put is True, f"After a take, offer returned {put}, expected True"
    got = [q.take(), q.take()]
    assert got == ["b", "d"], f"take returned {got}, expected ['b', 'd']"

def test_looking_and_changing_together():
    """Both methods look and change while the lock is closed, and open it again"""
    q = ReceiptQueue(1)
    q.receipts = _Watched()
    q.receipts.queue, q.receipts.seen = q, []
    q.offer("a")
    q.offer("b")
    assert not q.lock.closed, "After a refused receipt, the lock is still closed. Use with self.lock"
    q.take()
    q.take()
    assert not q.lock.closed, "After an empty take, the lock is still closed. Use with self.lock"
    assert q.receipts.seen and all(q.receipts.seen), "The list was changed while the lock was open"

def test_nothing_is_lost():
    """The paper is jammed. Two receipts fit, and the others go by SMS"""
    q, sms = ReceiptQueue(2), Sms()
    gate = Gate(q, sms)
    for r in ("a", "b", "c", "d"):
        gate.car_left(r)
    got = [q.take(), q.take(), q.take()]
    assert got == ["a", "b", None], f"The printer gets {got}, expected a and b"
    assert sms.sent == ["c", "d"], f"By SMS went {sms.sent}, expected ['c', 'd']"

def test_sms_without_the_lock():
    """The SMS is slow. While it's being sent, nobody has to wait for the lock"""
    q, sms = ReceiptQueue(0), Sms()
    seen, send = [], sms.send
    sms.send = lambda r: seen.append(q.lock.closed) or send(r)
    Gate(q, sms).car_left("a")
    assert seen == [False], "The SMS was sent while the lock was closed" if seen else "No SMS was sent, although the queue was full"
