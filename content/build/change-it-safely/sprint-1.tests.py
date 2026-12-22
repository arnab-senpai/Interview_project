def _both():
    table = Table()
    return table, Orders(table), OldOrders(table)

def test_it_reads_an_old_row():
    """An order from last week, saved as 340 rupees, reads as 34000 paise"""
    table, new, old = _both()
    old.save(1, "Meera", 340)
    assert new.read(1) == 34000, f"read gave {new.read(1)}"

def test_it_reads_a_new_row():
    """An order of 45250 paise reads as 45250 paise"""
    table, new, old = _both()
    new.save(1, "Sana", 45250)
    assert new.read(1) == 45250, f"read gave {new.read(1)}"

def test_version_1_reads_a_new_row():
    """Version 1 can read an order that version 2 saved"""
    table, new, old = _both()
    new.save(1, "Sana", 45250)
    row = table.get(1)
    assert "amount" in row, f"the row has no amount: {row}"
    assert old.read(1) == 452, f"version 1 reads {old.read(1)!r}, and it needs 452, in whole rupees"

def test_version_1_sees_a_change():
    """After version 2 changes an order, version 1 reads the new amount, and the customer is still there"""
    table, new, old = _both()
    old.save(1, "Meera", 340)
    new.change(1, 50050)
    assert old.read(1) == 500, f"version 1 reads {old.read(1)!r}"
    assert table.get(1).get("customer") == "Meera", f"the row is now {table.get(1)}"

def test_a_change_by_version_1_counts():
    """Version 2 saves an order, version 1 changes it, and version 2 reads the changed amount"""
    table, new, old = _both()
    new.save(1, "Sana", 45250)
    old.change(1, 500)
    assert new.read(1) == 50000, f"the row is {table.get(1)}, and read gave {new.read(1)}"

def test_paise_are_not_lost():
    """When the two fields agree, the exact paise are used"""
    table, new, old = _both()
    new.save(1, "Sana", 45299)
    assert new.read(1) == 45299, f"read gave {new.read(1)}"
