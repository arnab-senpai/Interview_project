class Origin:
    """Thali's server in Mumbai."""
    def __init__(self, max_age):
        self.max_age = max_age
        self.fetches = 0

    def fetch(self, path):
        self.fetches += 1
        return f"photo {path}", self.max_age
