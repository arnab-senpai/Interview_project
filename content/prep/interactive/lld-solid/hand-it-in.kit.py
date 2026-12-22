class Mailer:
    """Sends real email."""
    def send(self, to, text):
        raise ConnectionError("no mail server in a test")


class Database:
    """The real ticket database."""
    def save(self, plate, fee):
        raise ConnectionError("no database in a test")


class MemoryStore:
    """Fits where a Database fits, and keeps tickets in a list."""
    def __init__(self):
        self.saved = []

    def save(self, plate, fee):
        self.saved.append((plate, fee))
