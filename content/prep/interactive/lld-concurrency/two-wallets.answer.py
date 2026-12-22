def transfer(source, target, amount):
    """Returns True if the money was moved, False if it isn't enough."""
    if source is target:
        return source.balance >= amount
    first, second = sorted((source, target), key=lambda w: w.number)
    with first.lock:
        with second.lock:
            if source.balance < amount:
                return False
            source.balance -= amount
            target.balance += amount
            return True
