class QuickPayAdapter:
    def __init__(self, sdk):
        self.sdk = sdk

    def pay(self, rupees, ref):
        return self.sdk.pay(rupees, ref)   # they have no such method
