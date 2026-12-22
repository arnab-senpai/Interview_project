class CloudReader:
    """Slow to build, and every read costs money."""
    def __init__(self):
        self.paid = 0

    def read(self, photo):
        self.paid += 1
        return "KA-" + photo[1:]
