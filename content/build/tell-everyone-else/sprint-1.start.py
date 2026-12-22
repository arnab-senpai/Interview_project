class Messenger:
    LANES = 4

    def __init__(self, shop, stream, kitchen):
        self.shop, self.stream, self.kitchen = shop, stream, kitchen

    def lane_of(self, event):
        """In which lane of the stream does this event go?"""
        return event.number % self.LANES

    def save(self, order, state):
        """A customer places or cancels an order."""
        # 1. Put the event into the outbox, in the same transaction.
        tx = self.shop.begin()
        tx.set_order(order, state)
        tx.commit()
        event = Event(self.shop.new_number(), order, state)
        self.stream.publish(event, self.lane_of(event))

    def relay(self):
        """Runs again and again, and empties the outbox."""
        # 2. Publish every unsent event, and only then mark it as sent.

    def consume(self, lane):
        """The kitchen takes the next event from one lane."""
        position = self.kitchen.position(lane)
        event = self.stream.read(lane, position)
        if event is None:
            return False
        tx = self.kitchen.begin()
        tx.set_position(lane, position + 1)
        tx.commit()
        tx = self.kitchen.begin()
        tx.apply(event)
        tx.commit()
        return True
