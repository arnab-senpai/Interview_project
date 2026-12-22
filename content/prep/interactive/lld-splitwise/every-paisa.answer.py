def split_equal(amount, people):
    """Returns {name: paise}."""
    base, extra = divmod(amount, len(people))
    shares = {}
    for i, name in enumerate(people):
        shares[name] = base + 1 if i < extra else base
    return shares


def split_percent(amount, percents):
    """percents is {name: percent}. Returns {name: paise}."""
    if sum(percents.values()) != 100:
        raise ValueError("the percents must make 100")
    shares = {}
    for name, percent in percents.items():
        shares[name] = amount * percent // 100
    left = amount - sum(shares.values())
    for name in list(percents)[:left]:
        shares[name] += 1
    return shares
