RATES = {"bike": 20, "car": 50}


class Checkout:
    def __init__(self, is_weekend=False):
        self.is_weekend = is_weekend

    def charge(self, vehicle, hours):
        if hours <= 0:
            raise ValueError("hours must be positive")
        fee = RATES[vehicle] * hours
        if self.is_weekend:
            fee = fee + fee // 2
        return fee
