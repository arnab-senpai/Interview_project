from collections import deque


def prep_order(needs):
    waits = {}       # item -> how many things it's still waiting for
    unlocks = {}     # item -> the items that wait for it
    for item, first in needs.items():
        for x in [item, *first]:
            waits.setdefault(x, 0)
            unlocks.setdefault(x, [])
        for x in first:
            unlocks[x].append(item)
            waits[item] += 1

    ready = deque(item for item in waits if waits[item] == 0)
    order = []
    while ready:
        item = ready.popleft()
        order.append(item)
        for other in unlocks[item]:
            waits[other] -= 1
            if waits[other] == 0:
                ready.append(other)
    if len(order) < len(waits):
        return []
    return order
