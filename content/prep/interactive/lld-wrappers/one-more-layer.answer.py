class MemberDiscount:
    def __init__(self, inner):
        self.inner = inner

    def fee(self, vehicle, hours):
        return self.inner.fee(vehicle, hours) * 80 // 100


class DailyCap:
    def __init__(self, inner, cap):
        self.inner = inner
        self.cap = cap

    def fee(self, vehicle, hours):
        return min(self.inner.fee(vehicle, hours), self.cap)


def member_rule():
    return MemberDiscount(DailyCap(HourlyRate(), 300))
