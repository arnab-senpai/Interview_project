class Traffic:
    TRIES = 6  # how often the app asks, at most

    # --- in the app, which asks ---

    def wait_before(self, tries):
        """It has failed `tries` times. How many seconds until the next?"""
        return 0

    def may_retry(self, tries):
        """It has failed `tries` times. Is another one allowed?"""
        return tries < self.TRIES

    # --- in the order service, which answers ---

    def let_in(self, request, line):
        """May it wait? If not, we say "too busy" at once."""
        return True

    def next_request(self, line, now):
        """A worker is free. Which request does it do next?"""
        return line.popleft() if line else None
