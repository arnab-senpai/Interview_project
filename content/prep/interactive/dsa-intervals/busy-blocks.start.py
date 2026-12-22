def busy(slots):
    blocks = []
    for start, end in slots:
        blocks.append([start, end])
    return blocks
