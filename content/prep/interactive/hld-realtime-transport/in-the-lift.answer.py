class OrderStream:
    def __init__(self):
        self.log = []      # (id, text), oldest first
        self.phones = []   # who is connected right now

    def publish(self, text):
        id = len(self.log) + 1
        self.log.append((id, text))
        for phone in self.phones:
            phone.receive(id, text)

    def connect(self, phone, last_id):
        for id, text in self.log:
            if id > last_id:
                phone.receive(id, text)
        self.phones.append(phone)

    def disconnect(self, phone):
        if phone in self.phones:
            self.phones.remove(phone)
