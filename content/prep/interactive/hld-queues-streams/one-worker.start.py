class Worker:
    def __init__(self, log, phones):
        self.log = log
        self.phones = phones
        self.seen = set()     # ids of events that are done
        self.failed = 0       # how often the event at the bookmark failed
        self.aside = []       # ids of events that never worked

    def step(self):
        """Handle one event."""
        event = self.log.next()
        if event is None:
            return
        self.log.done()
        self.phones.send(event["phone"], event["text"])
