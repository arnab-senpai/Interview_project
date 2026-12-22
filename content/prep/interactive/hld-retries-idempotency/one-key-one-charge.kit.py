class Bank:
    """PayCo. Every call to charge takes real money."""
    def __init__(self):
        self.charged = []

    def charge(self, amount):
        self.charged.append(amount)
        return f"receipt {len(self.charged)}: Rs {amount}"
