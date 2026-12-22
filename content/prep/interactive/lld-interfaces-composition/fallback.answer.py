class Notifier:
    def __init__(self, channel):
        self.channel = channel

    def notify(self, to, text):
        return self.channel.send(to, text)


class Fallback:
    def __init__(self, first, second):
        self.first = first
        self.second = second

    def send(self, to, text):
        try:
            return self.first.send(to, text)
        except Exception:
            return self.second.send(to, text)
