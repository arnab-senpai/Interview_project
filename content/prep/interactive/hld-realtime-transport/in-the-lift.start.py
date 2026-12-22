class OrderStream:
    def __init__(self):
        self.log = []      # (id, text), oldest first
        self.phones = []   # who is connected right now

    def publish(self, text):
        pass  # number it, keep it, send it

    def connect(self, phone, last_id):
        pass  # first what it missed, then live

    def disconnect(self, phone):
        if phone in self.phones:
            self.phones.remove(phone)
