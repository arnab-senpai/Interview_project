def settle(balance):
    """Returns a list of payments (from, to, amount)."""
    payments = []
    lender = max(balance, key=balance.get)
    for debtor in balance:
        if balance[debtor] < 0:
            amount = -balance[debtor]
            balance[debtor] += amount
            balance[lender] -= amount
            payments.append((debtor, lender, amount))
    return payments
