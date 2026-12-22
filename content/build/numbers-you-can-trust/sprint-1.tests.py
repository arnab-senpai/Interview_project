def _new():
    return Report(with_tips)

def test_a_sale_counts_for_its_own_day():
    """Paid at 11:30 pm, arrived at 0:15 am. It belongs to the day on which it was paid"""
    report = _new()
    report.add(Sale(1, 23.5, 24.25, 300, 0))
    assert report.show(1) == 300, f"day 1 should have 300, and the report says {report.show(1)}"
    assert report.show(2) == 0, f"day 2 should have nothing, and the report says {report.show(2)}"

def test_days_late():
    """A phone was off for two days. Its sale still belongs to the old day"""
    report = _new()
    report.add(Sale(1, 20.0, 20.1, 300, 0))
    report.add(Sale(2, 21.0, 70.0, 200, 0))
    assert report.show(1) == 500, f"day 1 should have 500, and the report says {report.show(1)}"

def test_a_clock_that_is_ahead():
    """One sale is late, and one comes from a phone whose clock is two days ahead. Both belong to day 1"""
    report = _new()
    report.add(Sale(1, 21.0, 24.5, 200, 0))
    report.add(Sale(2, 62.0, 14.1, 400, 0))
    assert report.show(1) == 600, f"day 1 should have 600, and the report says {report.show(1)}"
    assert report.show(3) == 0, f"day 3 hasn't come yet, and the report says {report.show(3)}"

def test_a_wrong_clock_closes_no_day():
    """After a sale from the future, today isn't final"""
    report = _new()
    report.add(Sale(1, 10.0, 10.1, 100, 0))
    report.add(Sale(2, 62.0, 14.1, 400, 0))
    assert report.time_of(Sale(3, 9.0, 11.0, 100, 0)) == 9.0, "a sale that was paid at 9:00 should have the time 9.0"
    assert not report.is_final(1), "it's 2 pm on day 1, and the report says that day 1 is final"
