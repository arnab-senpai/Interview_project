from abc import ABC, abstractmethod


class Channel(ABC):
    @abstractmethod
    def send(self, to, text):
        """Send the text and return what was sent."""


class Notifier:
    def notify(self, to, text):
        return f"email to {to}: {text}"   # only email, for ever
