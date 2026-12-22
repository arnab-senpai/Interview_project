RATES = {"bike": 20, "car": 50}


class Fees:
    def fee(self, vehicle, hours):
        return RATES[vehicle] * hours


class Receipts:
    def text(self, plate, fee):
        return f"{plate} paid Rs {fee}"


class ExitDesk:
    def __init__(self, fees, receipts):
        self.fees = fees
        self.receipts = receipts

    def check_out(self, plate, vehicle, hours):
        fee = self.fees.fee(vehicle, hours)
        return self.receipts.text(plate, fee)
