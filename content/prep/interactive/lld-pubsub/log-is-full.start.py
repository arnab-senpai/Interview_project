class Topic:
    def __init__(self, keep):
        self.keep = keep
        self.first = 0      # the number of the oldest message in the list
        self.log = []

    def end(self):
        """The number that the next message will get."""
        return len(self.log)

    def publish(self, text):
        number = self.end()
        self.log.append(text)
        return number

    def read(self, number):
        return self.log[number] if number < self.end() else None


class Reader:
    def __init__(self, topic, handler):
        self.topic = topic
        self.handler = handler
        self.position = topic.end()
        self.missed = 0

    def step(self):
        text = self.topic.read(self.position)
        if text is None:
            return False
        self.handler(text)
        self.position += 1
        return True
