def test_pass_holder_is_a_customer():
    """A pass holder has nothing to pay"""
    got = PassHolder(150).to_pay()
    assert got == 0, f"It returned {got}, expected 0"
    assert issubclass(PassHolder, Customer), "PassHolder should still be a Customer"

def test_the_report():
    """The report counts everybody"""
    got = Report().total([Customer(150), PassHolder(0), Customer(50)])
    assert got == 200, f"It returned {got}, expected 200"

def test_kiosk_only_prints():
    """The kiosk is a Printer and has no drawer"""
    kiosk = EntryKiosk()
    assert isinstance(kiosk, Printer) and kiosk.print_ticket() == "ticket", "The kiosk should be a Printer that prints"
    assert not hasattr(kiosk, "open_drawer"), "The kiosk still has a method open_drawer"

def test_booth_does_both():
    """The booth is a Printer and a CashDrawer"""
    booth = ExitBooth()
    assert isinstance(booth, Printer) and isinstance(booth, CashDrawer), "The booth should inherit from both"
    got = booth.print_ticket(), booth.open_drawer()
    assert got == ("ticket", "drawer open"), f"It returned {got}"
