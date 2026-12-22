DAY = [("KA-1", 180, True), ("KA-2", 100, False), ("KA-3", 150, True)]

def _is(report, stays, want):
    got = report.build(stays)
    assert got == want, f"It returned {got!r}, expected {want!r}"

def test_text():
    """The owner's report, without the unpaid stay"""
    _is(TextReport(), DAY, "Revenue\nKA-1: 180\nKA-3: 150\nTotal: 330")

def test_csv():
    """The finance team's report"""
    _is(CsvReport(), DAY, "plate,fee\nKA-1,180\nKA-3,150\ntotal,330")
    _is(CsvReport(), [], "plate,fee\ntotal,0")

def test_same_total():
    """A third report needs only three pieces, and gets the same total"""
    class Markdown(Report):
        def head(self): return "# Revenue"
        def line(self, plate, fee): return f"- {plate} {fee}"
        def end(self, total): return f"**{total}**"
    _is(Markdown(), DAY, "# Revenue\n- KA-1 180\n- KA-3 150\n**330**")

def test_no_staff():
    """STAFF-07 isn't in either report"""
    day = DAY + [("STAFF-07", 40, True)]
    _is(TextReport(), day, "Revenue\nKA-1: 180\nKA-3: 150\nTotal: 330")
    _is(CsvReport(), day, "plate,fee\nKA-1,180\nKA-3,150\ntotal,330")
