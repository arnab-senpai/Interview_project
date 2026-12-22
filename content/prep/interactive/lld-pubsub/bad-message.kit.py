class Topic:
    def __init__(self):
        self.log = []

    def publish(self, text):
        self.log.append(text)
        return len(self.log) - 1

    def read(self, number):
        return self.log[number] if number < len(self.log) else None
