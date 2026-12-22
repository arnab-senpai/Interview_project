class Jobs:
    def __init__(self, lease):
        self.lease = lease      # seconds
        self.jobs = []          # the number is the place in the list
        self.keys = {}          # key -> number

    def submit(self, key, what):
        """Returns the number of the job, at once."""
        pass

    def take(self, worker, now):
        """Returns the number of a free job, or None."""
        pass

    def report(self, worker, number, percent, now):
        """Returns False if the job belongs to somebody else."""
        pass
