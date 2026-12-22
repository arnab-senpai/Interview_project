def weight(box):
    total = 1
    for thing in box:
        total += weight(thing) if isinstance(thing, list) else thing
    return total


def depth(box):
    deepest = 0
    for thing in box:
        if isinstance(thing, list):
            deepest = max(deepest, depth(thing))
    return 1 + deepest


def tidy(box):
    kept = []
    for thing in box:
        if isinstance(thing, list):
            thing = tidy(thing)
            if not thing:
                continue
        kept.append(thing)
    return kept
