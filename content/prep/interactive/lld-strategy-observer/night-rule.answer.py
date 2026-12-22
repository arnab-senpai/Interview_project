RATES = {"bike": 20, "car": 50}


class HourlyRate:
    def fee(self, vehicle, hours):
        return RATES[vehicle] * hours


class WeekendRate:
    def fee(self, vehicle, hours):
        base = RATES[vehicle] * hours
        return base + base // 2


class Checkout:
    def __init__(self, rule):
        self.rule = rule

    def charge(self, vehicle, hours):
        if hours <= 0:
            raise ValueError("hours must be positive")
        return self.rule.fee(vehicle, hours)


class FlatNightRate:
    def __init__(self, flat):
        self.flat = flat

    def fee(self, vehicle, hours):
        return self.flat
