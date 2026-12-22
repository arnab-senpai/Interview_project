class Immediate:
    def deliver(self, channel, to, text):
        pass  # send it now


class Batched:
    def __init__(self):
        self.outbox = []

    def deliver(self, channel, to, text):
        pass  # keep it for later

    def flush(self, channel):
        pass  # send everything


class Notifier:
    def __init__(self, channel, delivery):
        self.channel = channel
        self.delivery = delivery

    def notify(self, to, text):
        pass  # bring the two parts together
