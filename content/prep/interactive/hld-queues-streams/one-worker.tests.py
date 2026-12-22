def _event(n, phone="asha", text=None):
    return {"id": f"e{n}", "phone": phone, "text": text or f"step {n}"}

def _run(worker, steps):
    for _ in range(steps):
        try:
            worker.step()
        except (ConnectionError, ValueError):
            pass        # the worker died, and it's started again

def _sent(phones, want):
    assert phones.sent == want, f"These messages were sent: {phones.sent}, expected {want}"

def test_one_after_the_other():
    """Two events, two messages, and at the end nothing more happens"""
    phones = Phones()
    _run(Worker(Log(_event(1), _event(2)), phones), 4)
    _sent(phones, ["asha: step 1", "asha: step 2"])

def test_nothing_is_skipped():
    """The network fails once while sending. The message must still arrive"""
    phones, log = Phones(), Log(_event(1), _event(2))
    send, falls = phones.send, [1]
    def shaky(phone, text):
        if falls:
            falls.pop()
            raise ConnectionError("no network")
        send(phone, text)
    phones.send = shaky
    _run(Worker(log, phones), 4)
    _sent(phones, ["asha: step 1", "asha: step 2"])

def test_died_after_sending():
    """The message is out, and the power fails before the bookmark moves. It must not be sent again"""
    phones, log = Phones(), Log(_event(1), _event(2))
    log._power_cuts = 1
    _run(Worker(log, phones), 4)
    _sent(phones, ["asha: step 1", "asha: step 2"])

def test_written_twice():
    """The same event is in the log twice, because the sender wasn't sure either"""
    phones, log = Phones(), Log(_event(1), _event(1), _event(2))
    _run(Worker(log, phones), 4)
    _sent(phones, ["asha: step 1", "asha: step 2"])
    assert log.bookmark == 3, f"The bookmark is at {log.bookmark}, expected 3. It must move past the second copy, too"

def test_a_broken_event_stops_nobody():
    """One event can never work. After three tries the next one gets its turn"""
    phones, log = Phones(), Log(_event(1, "???"), _event(2))
    worker = Worker(log, phones)
    _run(worker, 2)
    assert log.bookmark == 0, "It gave up before the third try"
    _run(worker, 3)
    _sent(phones, ["asha: step 2"])
    assert worker.aside == ["e1"], f"Put aside: {worker.aside}, expected ['e1']"

def test_every_event_has_three_tries():
    """Two broken events: the second one is tried three times as well"""
    log = Log(_event(1, "???"), _event(2, "???"))
    worker = Worker(log, Phones())
    _run(worker, 5)
    assert worker.aside == ["e1"], f"After 5 tries, {worker.aside} are put aside, expected ['e1']. Start counting again for each event"
    _run(worker, 1)
    assert worker.aside == ["e1", "e2"], f"After 6 tries, {worker.aside} are put aside, expected both"
