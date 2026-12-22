class Email:
    def send(self, to):
        return f"email to {to}"


class Sms:
    def send(self, to):
        return f"sms to {to}"


class WhatsApp:
    def send(self, to):
        return f"whatsapp to {to}"


class ChannelFactory:
    def __init__(self):
        self._classes = {}   # name -> class

    def register(self, name, cls):
        self._classes[name] = cls

    def make(self, name):
        if name not in self._classes:
            raise ValueError(f"unknown channel {name}")
        return self._classes[name]()


def standard_factory():
    factory = ChannelFactory()
    factory.register("email", Email)
    factory.register("sms", Sms)
    factory.register("whatsapp", WhatsApp)
    return factory
