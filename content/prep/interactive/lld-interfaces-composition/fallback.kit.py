class EmailChannel:
    def send(self, to, text):
        return f"email to {to}: {text}"


class SmsChannel:
    def send(self, to, text):
        return f"sms to {to}: {text[:160]}"


class PushChannel:
    def send(self, to, text):
        return f"push to {to}: {text}"


class BrokenPush:
    """The push service on a bad day."""
    def send(self, to, text):
        raise ConnectionError("push is down")
