class QuickPayAdapter:
    def __init__(self, sdk):
        self.sdk = sdk

    def pay(self, rupees, ref):
        try:
            answer = self.sdk.create_txn(rupees * 100, ref)
        except QuickPayError as error:
            raise PaymentFailed(str(error)) from error
        return answer["state"] == "CAPTURED"
