def _same(got, want):
    assert got == want, f"It returned {got!r}, expected {want!r}"

def test_fees():
    """A bike for 2 hours, a car for 3"""
    _same((Fees().fee("bike", 2), Fees().fee("car", 3)), (40, 150))

def test_receipts():
    """The text on the receipt"""
    _same(Receipts().text("KA-01", 150), "KA-01 paid Rs 150")

def test_check_out():
    """The desk returns the receipt, as before"""
    _same(ExitDesk(Fees(), Receipts()).check_out("KA-01", "car", 3), "KA-01 paid Rs 150")

def test_other_parts():
    """The desk works with parts it has never seen"""
    class Free:
        def fee(self, vehicle, hours):
            return 0
    class Short:
        def text(self, plate, fee):
            return f"{plate}:{fee}"
    _same(ExitDesk(Free(), Short()).check_out("KA-01", "car", 3), "KA-01:0")
