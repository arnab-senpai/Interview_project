class Email:
    def send(self, to):
        return f"email to {to}"


class Sms:
    def send(self, to):
        return f"sms to {to}"


class ChannelFactory:
    def __init__(self):
        self._classes = {}   # name -> class

    def register(self, name, cls):
        pass

    def make(self, name):
        pass


def standard_factory():
    factory = ChannelFactory()
    factory.register("email", Email)
    factory.register("sms", Sms)
    return factory
