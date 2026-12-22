class ExitDesk:
    def __init__(self, reader, tickets, rule, gateway, barrier):
        self.reader = reader
        self.tickets = tickets
        self.rule = rule
        self.gateway = gateway
        self.barrier = barrier

    def leave(self, photo, vehicle):
        plate = self.reader.read(photo)
        fee = self.rule.fee(vehicle, self.tickets.hours(plate))
        if not self.gateway.pay(fee, plate):
            return f"{plate}: payment failed"
        self.tickets.close(plate)
        self.barrier.lift()
        return f"{plate} paid {fee}"
