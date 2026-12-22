RATES = {"bike": 20, "car": 50}


class ExitDesk:
    def check_out(self, plate, vehicle, hours):
        fee = RATES[vehicle] * hours          # finance changes this
        return f"{plate} paid Rs {fee}"       # design changes this
