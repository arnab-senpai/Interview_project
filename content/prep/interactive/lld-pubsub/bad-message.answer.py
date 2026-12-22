class Reader:
    def __init__(self, topic, handler):
        self.topic = topic
        self.handler = handler
        self.position = len(topic.log)
        self.tries = 0      # how often the current message has failed
        self.dead = []      # messages that were put aside

    def step(self):
        """Tries one message. Returns False if there's nothing new."""
        at = self.position
        text = self.topic.read(at)
        if text is None:
            return False
        try:
            self.handler(text)
        except Exception:
            self.tries += 1
            if self.tries < 3:
                return True
            self.dead.append(text)
        self.tries = 0
        if self.position == at:     # nobody has moved it meanwhile
            self.position = at + 1
        return True

    def rewind(self, number):
        self.position = number
        self.tries = 0
