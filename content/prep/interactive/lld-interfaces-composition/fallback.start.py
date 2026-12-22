class Notifier:
    def __init__(self, channel):
        self.channel = channel

    def notify(self, to, text):
        return self.channel.send(to, text)


# Write Fallback below.
