class Jobs:
    def __init__(self, lease):
        self.lease = lease      # seconds
        self.jobs = []          # the number is the place in the list
        self.keys = {}          # key -> number

    def submit(self, key, what):
        """Returns the number of the job, at once."""
        if key not in self.keys:
            self.keys[key] = len(self.jobs)
            self.jobs.append(Job(what))
        return self.keys[key]

    def take(self, worker, now):
        """Returns the number of a free job, or None."""
        for number, job in enumerate(self.jobs):
            free = job.worker is None or job.until <= now
            if free and not job.done:
                job.worker = worker
                job.until = now + self.lease
                return number
        return None

    def report(self, worker, number, percent, now):
        """Returns False if the job belongs to somebody else."""
        job = self.jobs[number]
        if job.worker != worker or job.done:
            return False
        job.percent = percent
        job.until = now + self.lease
        job.done = percent == 100
        return True
