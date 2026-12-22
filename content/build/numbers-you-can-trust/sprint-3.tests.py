def _filled(count=5, batch=2):
    """Some sales on day 1 with a tip of 10 each, and one on day 3. The log has all of them."""
    report, log = Report(with_tips), Log()
    report.BATCH = batch
    for n in range(count):
        _arrive(report, log, Sale(n, 10.0 + n, 10.1 + n, 100, 10))
    _arrive(report, log, Sale(count, 50.0, 50.1, 100, 0))
    return report, log

def _arrive(report, log, sale):
    log.sales.append(sale)
    report.add(sale)

def _until_done(report, log):
    for _ in range(50):
        if report.next is None:
            return
        report.rebuild_step(log)
    raise AssertionError("after 50 steps, the new report still hasn't taken over")

def test_a_second_report_begins():
    """After start_rebuild, there is an empty second report with the new rule"""
    report, log = _filled()
    report.start_rebuild(without_tips)
    assert isinstance(report.next, Report), f"self.next should be a Report, and it's {report.next}"
    assert report.next is not report and report.next.totals == {}, "the second report should be a new one, and empty"
    assert report.next.rule is without_tips, "the second report should have the new rule"
    assert report.done == 0, f"it has counted nothing yet, and done is {report.done}"

def test_the_old_report_still_works():
    """While the second report is being made, finance sees the old numbers"""
    report, log = _filled()
    report.start_rebuild(without_tips)
    assert report.next is not None, "there's no second report"
    assert report.show(1) == 500 and report.is_final(1), f"day 1 should still be final with 500, and it says {report.show(1)}"

def test_one_batch_at_a_time():
    """One step counts BATCH sales, and doesn't touch the old numbers"""
    report, log = _filled(batch=2)
    report.next = Report(without_tips)
    report.rebuild_step(log)
    assert report.done == 2, f"BATCH is 2, and after one step, done is {report.done}"
    assert report.next is not None and report.next.show(1) == 180, "after one step, the second report should have 180 for day 1"
    assert report.show(1) == 500, f"finance should still see 500, and it sees {report.show(1)}"

def test_it_catches_up_and_takes_over():
    """In the end, all sales are counted once, with the new rule"""
    report, log = _filled(batch=2)
    report.next = Report(without_tips)
    _until_done(report, log)
    assert report.show(1) == 450, f"by the new rule, day 1 has 450, and the report says {report.show(1)}"
    assert report.show(3) == 100, f"day 3 should have 100, and the report says {report.show(3)}"

def test_sales_that_come_meanwhile():
    """New sales arrive while the second report is being made. They are in it as well"""
    report, log = _filled(batch=2)
    report.next = Report(without_tips)
    for n in range(3):
        report.rebuild_step(log)
        _arrive(report, log, Sale(90 + n, 51.0, 51.1, 100, 20))
    _until_done(report, log)
    assert report.show(3) == 340, f"by the new rule, day 3 has 340, and the report says {report.show(3)}"

def test_changes_are_written_down():
    """Day 1 was final with 500, and now it's 450. That's in `changes`"""
    report, log = _filled()
    report.next = Report(without_tips)
    for sale in log.sales:
        report.next.add(sale)
    report.switch()
    assert report.changes == [(1, 500, 450)], f"changes should be [(1, 500, 450)], and it's {report.changes}"

def test_only_real_changes():
    """A final day with the same total isn't a change, and neither is a day that isn't final"""
    report, log = Report(with_tips), Log()
    for sale in (Sale(1, 10.0, 10.1, 100, 0), Sale(2, 30.0, 30.1, 100, 20), Sale(3, 60.0, 60.1, 100, 30)):
        _arrive(report, log, sale)
    report.next = Report(without_tips)
    for sale in log.sales:
        report.next.add(sale)
    report.switch()
    assert report.changes == [(2, 100, 80)], f"changes should be [(2, 100, 80)], and it's {report.changes}"
