RATES = {"bike": 20, "car": 50}


class HourlyRate:
    def fee(self, vehicle, hours):
        return RATES[vehicle] * hours


class WeekendRate:
    def fee(self, vehicle, hours):
        base = RATES[vehicle] * hours
        return base + base // 2
