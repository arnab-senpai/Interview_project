class Bucket:
    def __init__(self, size, per_second, now):
        self.size = size
        self.per_second = per_second
        self.tokens = size      # a new client starts with a full bucket
        self.last = now         # when we last worked out the tokens

    def try_take(self, now):
        """Returns True and takes a token, or returns False."""
        pass

    def wait_for(self, now):
        """How many seconds until there's a token? Changes nothing."""
        pass
