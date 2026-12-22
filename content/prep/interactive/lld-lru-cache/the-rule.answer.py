def paid_reads(photos, size):
    desk = []        # the oldest is at the front
    paid = 0
    for i, photo in enumerate(photos):
        if photo in desk:
            desk.remove(photo)
        else:
            paid += 1
        desk.append(photo)
        if len(desk) > size:
            desk.pop(0)
    return paid
