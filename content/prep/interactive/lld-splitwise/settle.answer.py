def settle(balance):
    """Returns a list of payments (from, to, amount)."""
    balance = dict(balance)
    payments = []
    while any(balance.values()):
        debtor = min(balance, key=balance.get)
        lender = max(balance, key=balance.get)
        amount = min(-balance[debtor], balance[lender])
        balance[debtor] += amount
        balance[lender] -= amount
        payments.append((debtor, lender, amount))
    return payments
