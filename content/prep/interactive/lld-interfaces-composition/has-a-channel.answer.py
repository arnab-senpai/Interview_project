from abc import ABC, abstractmethod


class Channel(ABC):
    @abstractmethod
    def send(self, to, text):
        """Send the text and return what was sent."""


class EmailChannel(Channel):
    def send(self, to, text):
        return f"email to {to}: {text}"


class SmsChannel(Channel):
    def send(self, to, text):
        return f"sms to {to}: {text[:160]}"


class Notifier:
    def __init__(self, channel):
        self.channel = channel

    def notify(self, to, text):
        return self.channel.send(to, text)
