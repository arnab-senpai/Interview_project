def _charged(bank, want):
    assert bank.charged == want, f"The bank took {bank.charged}, expected {want}"

def test_two_taps_one_charge():
    """Two taps with one key: one charge, and the same answer"""
    bank = Bank()
    payments = Payments(bank)
    first, second = payments.pay("k7", 420), payments.pay("k7", 420)
    _charged(bank, [420])
    assert first == second == "receipt 1: Rs 420", f"It returned {first!r} and {second!r}, expected the same receipt"

def test_two_keys_two_charges():
    """Two different payments of the same amount"""
    bank = Bank()
    payments = Payments(bank)
    payments.pay("k7", 420)
    payments.pay("k7", 420)
    got = payments.pay("k8", 420)
    _charged(bank, [420, 420])
    assert got == "receipt 2: Rs 420", f"It returned {got!r}"

def test_second_tap_while_running():
    """The second tap comes while the first is still at the bank"""
    answers = []
    class SlowBank(Bank):
        def charge(self, amount):
            if len(self.charged) < 3 and not answers:
                answers.append("asked")
                answers.append(payments.pay("k7", amount))
            return super().charge(amount)
    bank = SlowBank()
    payments = Payments(bank)
    first = payments.pay("k7", 420)
    _charged(bank, [420])
    assert answers[1] == "try again in a moment", f"The second tap got {answers[1]!r}"
    assert payments.pay("k7", 420) == first, "Afterwards, the key should give the first answer"

def test_other_amount():
    """The key k7 comes back with another amount"""
    bank = Bank()
    payments = Payments(bank)
    payments.pay("k7", 420)
    try:
        got = payments.pay("k7", 999)
    except ValueError:
        _charged(bank, [420])
        return
    raise AssertionError(f"It returned {got!r}, but it should raise a ValueError")
