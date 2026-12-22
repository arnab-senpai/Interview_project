class Immediate:
    def deliver(self, channel, to, text):
        return channel.send(to, text)


class Batched:
    def __init__(self):
        self.outbox = []

    def deliver(self, channel, to, text):
        self.outbox.append((to, text))
        return "queued"

    def flush(self, channel):
        sent = [channel.send(to, text) for to, text in self.outbox]
        self.outbox = []
        return sent


class Notifier:
    def __init__(self, channel, delivery):
        self.channel = channel
        self.delivery = delivery

    def notify(self, to, text):
        return self.delivery.deliver(self.channel, to, text)
