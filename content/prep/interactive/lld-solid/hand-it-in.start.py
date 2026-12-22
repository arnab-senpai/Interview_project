class ExitDesk:
    def __init__(self):
        self.mailer = Mailer()      # a real email, every time
        self.store = Database()     # the real tickets

    def check_out(self, plate, fee):
        self.store.save(plate, fee)
        self.mailer.send(plate, f"Rs {fee}")
