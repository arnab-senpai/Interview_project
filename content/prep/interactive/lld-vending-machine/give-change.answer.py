def make_change(box, amount):
    values = sorted(box, reverse=True)   # largest first
    left = amount
    out = []
    for i, v in enumerate(values):
        while left >= v and out.count(v) < box[v]:
            out.append(v)
            left -= v
    if left > 0:
        return None
    for v in out:
        box[v] -= 1
    return out
