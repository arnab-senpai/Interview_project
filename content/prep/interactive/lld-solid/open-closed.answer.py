class Hourly:
    def __init__(self, rate):
        self.rate = rate

    def fee(self, hours):
        return self.rate * hours


class FirstHourFree:
    def __init__(self, rate):
        self.rate = rate

    def fee(self, hours):
        return self.rate * max(0, hours - 1)


class Fees:
    def __init__(self, rates):
        self.rates = rates

    def fee(self, vehicle, hours):
        if vehicle not in self.rates:
            raise ValueError(f"no rate for {vehicle}")
        return self.rates[vehicle].fee(hours)
