class Chat:
    def __init__(self, keep):
        self.keep = keep
        self.first = 0          # the number of messages[0]
        self.messages = []      # (who, text), or None if it was deleted
        self.position = {}      # person -> number of the next message

    def join(self, person):
        self.position.setdefault(person, self.end())

    def post(self, person, text):
        self.need_member(person)
        number = self.end()
        self.messages.append((person, text))
        if len(self.messages) > self.keep:
            self.messages.pop(0)
            self.first += 1
        return number

    def unread(self, person):
        return len(self.waiting(person))

    def read(self, person, most):
        batch = self.waiting(person)[:max(most, 0)]
        if batch:
            self.position[person] = batch[-1] + 1
        return [self.messages[number - self.first] for number in batch]

    def delete(self, person, number):
        self.need_member(person)
        if not self.first <= number < self.end():
            raise ValueError("this message isn't stored")
        message = self.messages[number - self.first]
        if message is None or message[0] != person:
            raise ValueError("this isn't your message")
        self.messages[number - self.first] = None

    def end(self):
        return self.first + len(self.messages)

    def waiting(self, person):
        """The numbers of the messages that this person hasn't seen."""
        self.need_member(person)
        start = max(self.position[person], self.first)
        numbers = []
        for number in range(start, self.end()):
            message = self.messages[number - self.first]
            if message is not None and message[0] != person:
                numbers.append(number)
        return numbers

    def need_member(self, person):
        if person not in self.position:
            raise ValueError(f"{person} isn't in the chat")
