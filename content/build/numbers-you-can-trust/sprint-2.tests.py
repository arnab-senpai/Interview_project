def _new(wait=3):
    report = Report(with_tips)
    report.WAIT = wait
    return report

def _sale(at, amount=100, arrived=None):
    return Sale(0, at, at + 0.01 if arrived is None else arrived, amount, 0)

def test_the_watermark_is_behind():
    """The newest sale is from 10:00, and WAIT is 3 hours. The watermark is at 7:00"""
    report = _new()
    report.add(_sale(10.0))
    assert report.watermark() == 7.0, f"the watermark should be 7.0, and it's {report.watermark()}"

def test_a_day_waits_for_sales_on_their_way():
    """At 1 am, day 1 isn't final yet. After 3 am, it is"""
    report = _new()
    report.add(_sale(20.0))
    report.add(_sale(25.0))
    assert not report.is_final(1), "the newest sale is from 1 am, and day 1 is already final"
    report.add(_sale(27.5))
    assert report.is_final(1), "the newest sale is from 3:30 am, and day 1 still isn't final"

def test_an_older_sale_doesnt_turn_back_the_time():
    """A sale from yesterday arrives. The watermark stays where it was"""
    report = _new()
    report.add(_sale(30.0))
    report.add(_sale(20.0, arrived=30.1))
    assert report.watermark() == 27.0, f"the watermark should still be 27.0, and it's {report.watermark()}"

def test_a_final_number_stays():
    """Day 1 is final with 100. Then a sale of 50 arrives for day 1"""
    report = _new()
    report.add(_sale(20.0))
    report.add(_sale(28.0))
    report.add(_sale(21.0, 50, arrived=30.0))
    assert report.show(1) == 100, f"finance has already used 100 for day 1, and now the report says {report.show(1)}"

def test_a_late_sale_is_listed():
    """Two sales come too late for day 1. Nothing is lost: they're in `late`"""
    report = _new()
    report.add(_sale(20.0))
    report.add(_sale(28.0))
    report.add(_sale(21.0, 50, arrived=30.0))
    report.add(_sale(22.0, 70, arrived=31.0))
    assert report.late == {1: 120}, f"late should be {{1: 120}}, and it's {report.late}"

def test_on_time_is_not_late():
    """A sale comes an hour after midnight for yesterday. The day is still open, so it counts as usual"""
    report = _new()
    report.add(_sale(20.0))
    report.add(_sale(25.0))
    report.add(_sale(23.0, 50, arrived=25.1))
    assert (report.show(1), report.late) == (150, {}), f"day 1 should have 150 and nothing late, and it has {report.show(1)} and {report.late}"
    assert not report.is_final(1), "day 1 is final too early"
