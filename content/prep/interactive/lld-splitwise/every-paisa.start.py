def split_equal(amount, people):
    """Returns {name: paise}."""
    shares = {}
    for name in people:
        shares[name] = round(amount / len(people))
    return shares


def split_percent(amount, percents):
    """percents is {name: percent}. Returns {name: paise}."""
    pass
