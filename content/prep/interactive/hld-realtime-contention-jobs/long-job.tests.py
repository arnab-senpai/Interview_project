def _jobs(many):
    jobs = Jobs(60)
    for n in range(many):
        jobs.submit(f"key {n}", f"report {n}")
    return jobs

def _takes(jobs, worker, now, want):
    got = jobs.take(worker, now)
    assert got == want, f"At second {now}, {worker} takes job {got}, expected {want}"

def _reports(jobs, worker, number, percent, now, want):
    got = jobs.report(worker, number, percent, now)
    assert got is want, f"At second {now}, report of {worker} on job {number} returned {got}, expected {want}"

def test_number_at_once():
    """Two jobs get the numbers 0 and 1. Nobody has started yet"""
    jobs = Jobs(60)
    got = [jobs.submit("a", "report 2025"), jobs.submit("b", "report 2026")]
    assert got == [0, 1], f"The numbers are {got}, expected [0, 1]"
    assert jobs.jobs[1].what == "report 2026", f"Job 1 is about {jobs.jobs[1].what!r}, expected 'report 2026'"
    assert not jobs.jobs[0].done, "Job 0 is done already, although nobody has worked on it"

def test_same_key():
    """Somebody presses twice. It's the same number, and there's one job"""
    jobs = Jobs(60)
    got = [jobs.submit("a", "report 2025"), jobs.submit("a", "report 2025")]
    assert got == [0, 0], f"The numbers are {got}, expected [0, 0]"
    assert len(jobs.jobs) == 1, f"There are {len(jobs.jobs)} jobs, expected 1"

def test_each_gets_another():
    """Two workers get two different jobs, and the third gets nothing"""
    jobs = _jobs(2)
    _takes(jobs, "w1", 0, 0)
    _takes(jobs, "w2", 1, 1)
    _takes(jobs, "w3", 2, None)

def test_dead_worker():
    """w1 is never heard of again. After 60 seconds, w2 gets the job"""
    jobs = _jobs(1)
    _takes(jobs, "w1", 0, 0)
    _takes(jobs, "w2", 59, None)
    _takes(jobs, "w2", 60, 0)

def test_long_work():
    """w1 needs four minutes and reports every 50 seconds. Nobody takes the job away"""
    jobs = _jobs(1)
    _takes(jobs, "w1", 0, 0)
    for now, percent in [(50, 20), (100, 40), (150, 60), (200, 80)]:
        _reports(jobs, "w1", 0, percent, now, True)
        _takes(jobs, "w2", now + 49, None)
    got = jobs.jobs[0].percent
    assert got == 80, f"The job is at {got} percent, expected 80"

def test_woke_up_too_late():
    """w1 was away for too long, and w2 has the job now. The report of w1 changes nothing"""
    jobs = _jobs(1)
    _takes(jobs, "w1", 0, 0)
    _takes(jobs, "w2", 70, 0)
    _reports(jobs, "w2", 0, 10, 80, True)
    _reports(jobs, "w1", 0, 90, 81, False)
    got = jobs.jobs[0].percent
    assert got == 10, f"The job is at {got} percent, expected 10"

def test_done_is_done():
    """At 100 percent the job is done, and nobody gets it again"""
    jobs = _jobs(1)
    _takes(jobs, "w1", 0, 0)
    _reports(jobs, "w1", 0, 100, 30, True)
    assert jobs.jobs[0].done is True, f"done is {jobs.jobs[0].done}, expected True"
    _takes(jobs, "w2", 500, None)
    _reports(jobs, "w1", 0, 50, 501, False)
