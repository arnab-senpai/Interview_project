class Phone:
    def __init__(self):
        self.seen = []

    def receive(self, id, text):
        self.seen.append((id, text))
