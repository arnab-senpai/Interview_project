def transfer(source, target, amount):
    """Returns True if the money was moved, False if it isn't enough."""
    if source.balance < amount:
        return False
    source.balance -= amount
    target.balance += amount
    return True
