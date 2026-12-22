class Fees:
    def fee(self, vehicle, hours):
        if vehicle == "bike":
            return 20 * hours
        elif vehicle == "car":
            return 50 * hours
