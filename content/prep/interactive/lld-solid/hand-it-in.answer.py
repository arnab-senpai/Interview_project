class ExitDesk:
    def __init__(self, mailer, store):
        self.mailer = mailer
        self.store = store

    def check_out(self, plate, fee):
        self.store.save(plate, fee)
        self.mailer.send(plate, f"Rs {fee}")


class FakeMailer:
    def __init__(self):
        self.sent = []

    def send(self, to, text):
        self.sent.append((to, text))
