def add_booking(blocks, new):
    start, end = new
    before, after = [], []
    for s, e in blocks:
        if e < start:
            before.append([s, e])
        elif s > end:
            after.append([s, e])
        else:
            start, end = min(start, s), max(end, e)
    return before + [[start, end]] + after
