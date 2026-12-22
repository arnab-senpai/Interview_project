from collections import Counter


def database_for(owners, customer):
    slot = number_of(customer) % len(owners)
    return owners[slot]


def add_database(owners, new):
    owners = list(owners)
    old = sorted(set(owners))
    share = len(owners) // (len(old) + 1)
    for _ in range(share):
        has = Counter(owners)
        fullest = max(old, key=lambda name: has[name])
        slot = owners.index(fullest)
        owners[slot] = new
    return owners


def make_order_id(number, slot):
    return number * 1024 + slot


def slot_of(order_id):
    return order_id % 1024
