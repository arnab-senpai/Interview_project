class Traffic:
    TRIES = 6  # how often the app asks, at most
    FIRST, LONGEST = 0.1, 5  # seconds to wait before trying again
    SHARE = 0.1  # retries we allow for each new request
    LIMITS = {"checkout": 20, "menu": 5}  # how many may wait in the line

    def __init__(self):
        self.tokens = 10  # each retry costs one
        self.menus = {}  # restaurant -> the last menu we got

    # --- in the app, which asks ---

    def wait_before(self, tries):
        """It has failed `tries` times. How many seconds until the next?"""
        return between(0, min(self.LONGEST, self.FIRST * 2 ** tries))

    def new_request(self):
        """A customer does something new. This earns a part of a retry."""
        self.tokens = min(10, self.tokens + self.SHARE)

    def may_retry(self, tries):
        """It has failed `tries` times. Is another one allowed?"""
        if tries >= self.TRIES or self.tokens < 1:
            return False
        self.tokens -= 1
        return True

    def remember(self, request, answer):
        """The service has answered."""
        if request.kind == "menu":
            self.menus[request.about] = answer

    def without_service(self, request):
        """All tries have failed. What can we show? None: an error."""
        if request.kind == "menu":
            return self.menus.get(request.about)
        return None

    # --- in the order service, which answers ---

    def let_in(self, request, line):
        """May it wait? If not, we say "too busy" at once."""
        return len(line) < self.LIMITS[request.kind]

    def next_request(self, line, now):
        """A worker is free. Which request does it do next?"""
        while line:
            request = line.popleft()
            if request.deadline > now:
                return request
        return None
