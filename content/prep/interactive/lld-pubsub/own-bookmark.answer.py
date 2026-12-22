class Topic:
    def __init__(self):
        self.log = []

    def publish(self, text):
        """Returns the number of the message."""
        self.log.append(text)
        return len(self.log) - 1

    def read(self, number):
        """The message with this number, or None."""
        return self.log[number] if number < len(self.log) else None


class Reader:
    def __init__(self, topic, handler):
        self.topic = topic
        self.handler = handler      # a function that gets the text
        self.position = len(topic.log)

    def step(self):
        """Handles one message. Returns False if there's nothing new."""
        text = self.topic.read(self.position)
        if text is None:
            return False
        self.handler(text)
        self.position += 1
        return True
