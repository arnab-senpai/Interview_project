class Wallet:
    """`diary` writes down who was locked and changed, and in which order."""
    diary = None

    def __init__(self, number, balance):
        self.number = number
        self.lock = WalletLock(self)
        self.balance = balance

    def __setattr__(self, key, value):
        if key == "balance" and Wallet.diary is not None:
            Wallet.diary.append(("changed", self.number, self.lock.closed))
        super().__setattr__(key, value)


class WalletLock:
    """Works like threading.Lock."""
    def __init__(self, wallet):
        self.of = wallet.number
        self.closed = False

    def __enter__(self):
        if self.closed:
            raise RuntimeError(f"wallet {self.of} is locked already, by you, so you would wait for ever")
        self.closed = True
        if Wallet.diary is not None:
            Wallet.diary.append(("locked", self.of, True))

    def __exit__(self, *error):
        self.closed = False
