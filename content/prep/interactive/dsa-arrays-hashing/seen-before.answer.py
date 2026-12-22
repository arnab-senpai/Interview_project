def first_repeat(ids):
    seen = set()
    for i, x in enumerate(ids):
        if x in seen:
            return x
        seen.add(x)
    return None
