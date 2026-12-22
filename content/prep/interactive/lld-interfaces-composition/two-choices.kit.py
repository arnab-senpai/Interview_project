class EmailChannel:
    def send(self, to, text):
        return f"email to {to}: {text}"


class SmsChannel:
    def send(self, to, text):
        return f"sms to {to}: {text[:160]}"
