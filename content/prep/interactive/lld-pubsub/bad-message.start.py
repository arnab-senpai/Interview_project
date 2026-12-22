class Reader:
    def __init__(self, topic, handler):
        self.topic = topic
        self.handler = handler
        self.position = len(topic.log)
        self.tries = 0      # how often the current message has failed
        self.dead = []      # messages that were put aside

    def step(self):
        """Tries one message. Returns False if there's nothing new."""
        text = self.topic.read(self.position)
        if text is None:
            return False
        self.position += 1
        self.handler(text)
        return True

    def rewind(self, number):
        pass
