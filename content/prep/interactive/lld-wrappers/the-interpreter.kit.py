class QuickPayError(Exception):
    pass


class QuickPay:
    """Their library. You can't change it."""
    def __init__(self, state="CAPTURED"):
        self.state = state
        self.txns = {}

    def create_txn(self, paise, key):
        if paise <= 0:
            raise QuickPayError("QP-400 invalid amount")
        self.txns[key] = paise
        return {"state": self.state}


class PaymentFailed(Exception):
    """Your own error. Callers know this one."""
