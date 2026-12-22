class Messenger:
    LANES = 4

    def __init__(self, shop, stream, kitchen):
        self.shop, self.stream, self.kitchen = shop, stream, kitchen

    def lane_of(self, event):
        """In which lane of the stream does this event go?"""
        return event.number % self.LANES

    def save(self, order, state):
        """A customer places or cancels an order."""
        tx = self.shop.begin()
        tx.set_order(order, state)
        tx.add_event(order, state)
        tx.commit()

    def relay(self):
        """Runs again and again, and empties the outbox."""
        for event in self.shop.unsent():
            try:
                self.stream.publish(event, self.lane_of(event))
            except Failed:
                continue
            self.shop.mark_sent(event)

    def consume(self, lane):
        """The kitchen takes the next event from one lane."""
        position = self.kitchen.position(lane)
        event = self.stream.read(lane, position)
        if event is None:
            return False
        # 1. Make one transaction out of these two.
        # 2. Do an event only if the kitchen hasn't seen its number.
        tx = self.kitchen.begin()
        tx.set_position(lane, position + 1)
        tx.commit()
        tx = self.kitchen.begin()
        tx.apply(event)
        tx.commit()
        return True
