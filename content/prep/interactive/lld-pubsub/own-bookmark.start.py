class Topic:
    def __init__(self):
        self.log = []

    def publish(self, text):
        """Returns the number of the message."""
        self.log.append(text)

    def read(self, number):
        """The message with this number, or None."""
        if self.log:
            return self.log.pop(0)


class Reader:
    def __init__(self, topic, handler):
        self.topic = topic
        self.handler = handler      # a function that gets the text
        self.position = 0

    def step(self):
        """Handles one message. Returns False if there's nothing new."""
        return False
