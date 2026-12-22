class Topic:
    def __init__(self, keep):
        self.keep = keep
        self.first = 0      # the number of the oldest message in the list
        self.log = []

    def end(self):
        """The number that the next message will get."""
        return self.first + len(self.log)

    def publish(self, text):
        number = self.end()
        self.log.append(text)
        if len(self.log) > self.keep:
            self.log.pop(0)
            self.first += 1
        return number

    def read(self, number):
        if self.first <= number < self.end():
            return self.log[number - self.first]
        return None


class Reader:
    def __init__(self, topic, handler):
        self.topic = topic
        self.handler = handler
        self.position = topic.end()
        self.missed = 0

    def step(self):
        if self.position < self.topic.first:
            self.missed += self.topic.first - self.position
            self.position = self.topic.first
        text = self.topic.read(self.position)
        if text is None:
            return False
        self.handler(text)
        self.position += 1
        return True
